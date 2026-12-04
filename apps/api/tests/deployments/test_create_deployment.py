import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

import app.db.schema  # noqa: F401  (registers every table the foreign keys name)
from app.db.schema.companies import Companies
from app.db.schema.deployments import Deployments
from app.db.schema.documents import Documents
from app.deployments import service
from app.http.app import create_app
from app.http.settings import Settings
from tests.firebase import bearer, use_test_key

BODY = {"persona_name": "Aria", "persona_system_prompt": "You are Aria, a friendly support assistant."}


@pytest.fixture
async def api(monkeypatch, tmp_path):
    """The real app on a throwaway database file."""
    use_test_key(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", f"file:{(tmp_path / 'app.db').as_posix()}")
    application = create_app(settings=Settings(env="production"))
    await application.state.db.create_all()
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        client.database = application.state.db
        yield client
    await application.state.db.dispose()


async def rows(api, model):
    async with api.database.sessions() as session:
        return list((await session.scalars(select(model))).all())


async def test_a_deployment_is_created_with_the_persona_a_key_and_the_defaults(api):
    r = await api.post("/deployments", json=BODY, headers=bearer())
    assert r.status_code == 201
    body = r.json()
    assert body["persona_name"] == "Aria"
    assert body["persona_system_prompt"] == BODY["persona_system_prompt"]
    assert body["max_history_turns"] == 10 and body["rate_limit_per_minute"] == 10
    assert body["embed_key"].startswith("emb_") and len(body["embed_key"]) == 36
    assert body["created_at"]
    [stored] = await rows(api, Deployments)
    assert (stored.id, stored.embed_key) == (body["id"], body["embed_key"])
    assert stored.company_id == service.company_id_for("uid-1")


async def test_surrounding_space_is_trimmed(api):
    r = await api.post("/deployments", json={**BODY, "persona_name": "  Aria  "}, headers=bearer())
    assert r.json()["persona_name"] == "Aria"


async def test_the_company_is_created_once_and_keys_differ(api):
    first = await api.post("/deployments", json=BODY, headers=bearer(email="a@example.com"))
    second = await api.post("/deployments", json=BODY, headers=bearer(name="Renamed"))
    assert first.json()["embed_key"] != second.json()["embed_key"]
    [company] = await rows(api, Companies)
    assert company.name == "a@example.com"
    assert {d.company_id for d in await rows(api, Deployments)} == {company.id}


async def test_each_user_is_its_own_company_named_from_the_token(api):
    await api.post("/deployments", json=BODY, headers=bearer(name="Acme", email="a@example.com"))
    await api.post("/deployments", json=BODY, headers=bearer(sub="uid-2"))
    assert sorted(c.name for c in await rows(api, Companies)) == ["Acme", "uid-2"]


async def test_concurrent_first_requests_create_one_company(api):
    responses = await asyncio.gather(*(api.post("/deployments", json=BODY, headers=bearer()) for _ in range(5)))
    assert [r.status_code for r in responses] == [201] * 5
    assert len(await rows(api, Companies)) == 1
    assert len({d.embed_key for d in await rows(api, Deployments)}) == 5


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"persona_name": "Aria"},
        {"persona_system_prompt": "p"},
        {**BODY, "persona_name": "   "},
        {**BODY, "persona_system_prompt": ""},
        {**BODY, "persona_name": None},
        {**BODY, "embed_key": "emb_chosen"},
        {**BODY, "company_id": "someone-else"},
        {**BODY, "max_history_turns": 99},
        {**BODY, "personas": [BODY]},
        {**BODY, "knowledge_base_id": "another"},
    ],
)
async def test_invalid_input_is_rejected_and_nothing_is_stored(api, body):
    r = await api.post("/deployments", json=body, headers=bearer())
    assert r.status_code == 422 and r.json()["error"] == "validation-error"
    assert await rows(api, Deployments) == [] and await rows(api, Companies) == []


async def test_signing_in_is_required(api):
    assert (await api.post("/deployments", json=BODY)).status_code == 401
    assert (await api.post("/deployments", json=BODY, headers={"Authorization": "Bearer nope"})).status_code == 401
    assert await rows(api, Companies) == []


async def test_a_deleted_company_cannot_create_deployments(api):
    await api.post("/deployments", json=BODY, headers=bearer())
    async with api.database.sessions() as session:
        await session.execute(update(Companies).values(deleted_at="2026-01-01 00:00:00"))
        await session.commit()
    r = await api.post("/deployments", json=BODY, headers=bearer())
    assert r.status_code == 403 and r.json() == {"error": "company-deleted"}
    assert len(await rows(api, Deployments)) == 1


async def test_a_taken_embed_key_is_replaced(api, monkeypatch):
    keys = iter(["emb_taken", "emb_taken", "emb_free"])
    monkeypatch.setattr(service, "new_embed_key", lambda: next(keys))
    await api.post("/deployments", json=BODY, headers=bearer())
    r = await api.post("/deployments", json=BODY, headers=bearer())
    assert r.status_code == 201 and r.json()["embed_key"] == "emb_free"


async def test_running_out_of_keys_fails_without_storing_anything(api, monkeypatch):
    monkeypatch.setattr(service, "new_embed_key", lambda: "emb_taken")
    await api.post("/deployments", json=BODY, headers=bearer())
    with pytest.raises(RuntimeError):
        await api.post("/deployments", json=BODY, headers=bearer(sub="uid-2"))
    assert len(await rows(api, Companies)) == 1 and len(await rows(api, Deployments)) == 1


async def test_there_is_no_way_to_change_the_persona(api):
    created = (await api.post("/deployments", json=BODY, headers=bearer())).json()
    for method in ("put", "patch"):
        r = await getattr(api, method)(f"/deployments/{created['id']}", json=BODY, headers=bearer())
        assert r.status_code == 404


async def test_the_database_refuses_a_duplicate_embed_key(api):
    created = (await api.post("/deployments", json=BODY, headers=bearer())).json()
    async with api.database.sessions() as session:
        company_id = service.company_id_for("uid-1")
        session.add(Deployments(id="other", company_id=company_id, embed_key=created["embed_key"], **BODY))
        with pytest.raises(IntegrityError):
            await session.commit()
    assert len(await rows(api, Deployments)) == 1


async def test_an_existing_embed_key_cannot_be_claimed(api):
    created = (await api.post("/deployments", json=BODY, headers=bearer())).json()
    [before] = await rows(api, Deployments)
    claim = {"persona_name": "Mallory", "persona_system_prompt": "p", "embed_key": created["embed_key"]}
    r = await api.post("/deployments", json=claim, headers=bearer(sub="uid-2"))
    assert r.status_code == 422
    [after] = await rows(api, Deployments)
    assert (after.id, after.company_id, after.persona_name, after.embed_key) == (
        before.id, before.company_id, before.persona_name, before.embed_key)


async def test_each_deployment_has_its_own_knowledge_base_which_starts_empty(api):
    """A deployment's knowledge base is the documents that name it."""
    first = (await api.post("/deployments", json=BODY, headers=bearer())).json()
    second = (await api.post("/deployments", json=BODY, headers=bearer())).json()
    assert await rows(api, Documents) == []
    async with api.database.sessions() as session:
        session.add(Documents(id="doc-1", deployment_id=first["id"], filename="a.md", type="md", raw_text="a"))
        await session.commit()
        for deployment, expected in ((first, ["doc-1"]), (second, [])):
            query = select(Documents.id).where(Documents.deployment_id == deployment["id"])
            assert list((await session.scalars(query)).all()) == expected

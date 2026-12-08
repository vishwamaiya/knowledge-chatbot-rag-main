import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update

import app.db.schema  # noqa: F401  (registers every table the foreign keys name)
from app.db.schema.chunks import Chunks
from app.db.schema.companies import Companies
from app.db.schema.documents import Documents
from app.documents import embeddings, service
from app.http.app import create_app
from app.http.settings import Settings
from tests.firebase import bearer, use_test_key

PERSONA = {"persona_name": "Aria", "persona_system_prompt": "p"}


class FakeEmbedder:
    def __init__(self):
        self.calls = []
        self.fail = False

    async def __call__(self, texts):
        self.calls.append(texts)
        if self.fail:
            raise embeddings.EmbeddingError("down")
        return [embeddings.to_bytes([1.0, 0.5]) for _ in texts]


@pytest.fixture
def embedder(monkeypatch):
    fake = FakeEmbedder()
    monkeypatch.setattr(embeddings, "embed", fake)
    return fake


@pytest.fixture
async def api(monkeypatch, tmp_path, embedder):
    use_test_key(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", f"file:{(tmp_path / 'app.db').as_posix()}")
    application = create_app(settings=Settings(env="production"))
    await application.state.db.create_all()
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        client.database = application.state.db
        yield client
    await application.state.db.dispose()


async def deployment(api, **user):
    return (await api.post("/deployments", json=PERSONA, headers=bearer(**user))).json()["id"]


async def upload(api, dep, name="faq.md", content=b"Courses start in May.", **user):
    return await api.post(f"/deployments/{dep}/documents", files={"file": (name, content)}, headers=bearer(**user))


async def replace(api, dep, doc, name="faq.md", content=b"Courses start in June."):
    url = f"/deployments/{dep}/documents/{doc}"
    return await api.put(url, files={"file": (name, content)}, headers=bearer())


async def listed(api, dep):
    return (await api.get(f"/deployments/{dep}/documents", headers=bearer())).json()


async def rows(api, model):
    async with api.database.sessions() as session:
        return list((await session.scalars(select(model))).all())


async def chunks_of(api, doc):
    return [c for c in await rows(api, Chunks) if c.document_id == doc]


async def test_a_new_file_is_stored_chunked_and_embedded_for_its_deployment_only(api):
    dep, other = await deployment(api), await deployment(api)
    r = await upload(api, dep, content=b"\xef\xbb\xbfCourses start in May.")
    assert r.status_code == 201
    body = r.json()
    assert (body["filename"], body["type"], body["version"], body["indexed"]) == ("faq.md", "md", 1, True)
    [document] = await rows(api, Documents)
    assert document.raw_text == "Courses start in May." and document.uploaded_at
    [chunk] = await rows(api, Chunks)
    assert (chunk.deployment_id, chunk.document_id, chunk.document_version) == (dep, body["id"], 1)
    assert chunk.text == "Courses start in May." and chunk.embedding_vector == embeddings.to_bytes([1.0, 0.5])
    assert await listed(api, dep) == [body]
    assert await listed(api, other) == []


async def test_the_size_limit_is_10240_bytes(api):
    dep = await deployment(api)
    assert (await upload(api, dep, "ok.txt", b"a" * 10_240)).status_code == 201
    r = await upload(api, dep, "big.txt", b"a" * 10_241)
    assert r.status_code == 413
    assert r.json() == {"error": "file-too-large", "message": "The file is larger than the 10 KB limit."}
    assert len(await rows(api, Documents)) == 1 and len(await rows(api, Chunks)) > 1


@pytest.mark.parametrize(
    "name, content, status, code",
    [
        ("brochure.pdf", b"x", 415, "unsupported-type"),
        ("noextension", b"x", 415, "unsupported-type"),
        ("blank.txt", b"  \n ", 422, "no-text"),
        ("empty.md", b"", 422, "no-text"),
        ("binary.txt", b"a\x00b", 422, "no-text"),
        ("latin.txt", b"caf\xe9", 422, "not-utf8"),
    ],
)
async def test_a_rejected_new_file_leaves_nothing(api, embedder, name, content, status, code):
    dep = await deployment(api)
    r = await upload(api, dep, name, content)
    assert (r.status_code, r.json()["error"]) == (status, code)
    assert r.json()["message"]
    assert await rows(api, Documents) == [] and await rows(api, Chunks) == [] and embedder.calls == []


async def test_a_failed_embedding_of_a_new_file_leaves_nothing(api, embedder):
    dep = await deployment(api)
    embedder.fail = True
    r = await upload(api, dep)
    assert (r.status_code, r.json()["error"]) == (502, "embedding-failed")
    assert await rows(api, Documents) == [] and await rows(api, Chunks) == []


async def fill(api, dep, count):
    async with api.database.sessions() as session:
        for i in range(count):
            session.add(Documents(id=f"d{i}", deployment_id=dep, filename=f"{i}.txt", type="txt", raw_text="a"))
        await session.commit()


async def test_the_101st_document_is_rejected_but_a_re_upload_is_not(api):
    dep = await deployment(api)
    await fill(api, dep, 99)
    assert (await upload(api, dep, "hundredth.md")).status_code == 201
    r = await upload(api, dep, "one-more.md")
    assert (r.status_code, r.json()["error"]) == (409, "document-limit")
    assert len(await rows(api, Documents)) == 100
    assert (await upload(api, dep, "0.txt")).status_code == 200


async def test_uploads_arriving_together_cannot_pass_the_limit_or_duplicate_a_name(api, monkeypatch):
    dep = await deployment(api)
    await fill(api, dep, 99)
    arrived, everyone = [], asyncio.Event()

    async def together(texts):
        arrived.append(texts)
        if len(arrived) == 2:
            everyone.set()
        await everyone.wait()
        return [b"v" for _ in texts]

    monkeypatch.setattr(embeddings, "embed", together)
    results = await asyncio.gather(upload(api, dep, "a.md"), upload(api, dep, "b.md"))
    assert sorted(r.status_code for r in results) == [201, 409]
    assert len(await rows(api, Documents)) == 100 and len(await rows(api, Chunks)) == 1

    arrived.clear(), everyone.clear()
    other = await deployment(api)
    results = await asyncio.gather(upload(api, other, "a.md"), upload(api, other, "a.md"))
    assert sorted(r.status_code for r in results) == [201, 409]
    assert {r.json().get("error") for r in results} == {None, "document-changed"}


@pytest.mark.parametrize("route", ["same name", "replace"])
async def test_a_re_upload_replaces_only_that_documents_chunks(api, route):
    dep, other = await deployment(api), await deployment(api)
    doc = (await upload(api, dep)).json()["id"]
    sibling = (await upload(api, dep, "courses.txt")).json()["id"]
    twin = (await upload(api, other)).json()["id"]
    untouched = {c.id for c in await rows(api, Chunks) if c.document_id != doc}

    if route == "replace":
        r = await replace(api, dep, doc)
    else:
        r = await upload(api, dep, content=b"Courses start in June.")
    assert r.status_code == 200
    assert (r.json()["id"], r.json()["version"], r.json()["indexed"]) == (doc, 2, True)
    [chunk] = await chunks_of(api, doc)
    assert (chunk.text, chunk.document_version, chunk.deployment_id) == ("Courses start in June.", 2, dep)
    assert {c.id for c in await rows(api, Chunks) if c.document_id != doc} == untouched
    versions = {d.id: d.version for d in await rows(api, Documents)}
    assert versions == {doc: 2, sibling: 1, twin: 1}


async def test_replace_with_another_name_renames_the_document(api):
    dep = await deployment(api)
    doc = (await upload(api, dep)).json()["id"]
    r = await replace(api, dep, doc, "faq-2027.txt")
    assert (r.json()["filename"], r.json()["type"], r.json()["version"]) == ("faq-2027.txt", "txt", 2)
    assert len(await rows(api, Documents)) == 1


async def test_replace_with_a_taken_name_is_rejected_and_the_other_document_is_unchanged(api):
    dep = await deployment(api)
    doc = (await upload(api, dep)).json()["id"]
    other = (await upload(api, dep, "courses.txt")).json()["id"]
    r = await replace(api, dep, doc, "courses.txt")
    assert (r.status_code, r.json()["error"]) == (409, "name-taken")
    assert "faq.md is not used for answers" in r.json()["message"]
    assert await chunks_of(api, doc) == [] and len(await chunks_of(api, other)) == 1


@pytest.mark.parametrize(
    "name, content, fail, status",
    [("faq.pdf", b"x", False, 415), ("faq.md", b"a" * 10_241, False, 413), ("faq.md", b"New.", True, 502)],
)
async def test_a_rejected_or_failed_re_upload_removes_the_chunks_until_one_succeeds(
    api, embedder, name, content, fail, status
):
    dep = await deployment(api)
    doc = (await upload(api, dep)).json()["id"]
    embedder.fail = fail
    r = await replace(api, dep, doc, name, content)
    assert r.status_code == status
    assert r.json()["message"].endswith("faq.md is not used for answers until it is successfully re-uploaded.")
    assert await chunks_of(api, doc) == []
    [document] = await rows(api, Documents)
    assert (document.filename, document.version, document.raw_text) == ("faq.md", 1, "Courses start in May.")
    [entry] = await listed(api, dep)
    assert entry["indexed"] is False

    embedder.fail = False
    r = await replace(api, dep, doc)
    assert (r.json()["version"], r.json()["indexed"]) == (2, True)
    assert len(await chunks_of(api, doc)) == 1


async def test_a_re_upload_overtaken_by_another_changes_nothing(api, monkeypatch):
    dep = await deployment(api)
    doc = (await upload(api, dep)).json()["id"]

    async def overtaken(texts):
        async with api.database.sessions() as session:
            await session.execute(update(Documents).values(version=2))
            await session.execute(update(Chunks).values(document_version=2))
            await session.commit()
        return [b"v" for _ in texts]

    monkeypatch.setattr(embeddings, "embed", overtaken)
    r = await replace(api, dep, doc)
    assert (r.status_code, r.json()["error"]) == (409, "document-changed")
    [chunk] = await chunks_of(api, doc)
    assert chunk.text == "Courses start in May."


async def test_other_companies_and_unknown_ids_get_404(api):
    dep = await deployment(api)
    doc = (await upload(api, dep)).json()["id"]
    theirs = await deployment(api, sub="uid-2")
    assert (await api.get(f"/deployments/{dep}/documents", headers=bearer(sub="uid-2"))).status_code == 404
    assert (await upload(api, dep, sub="uid-2")).status_code == 404
    url = f"/deployments/{theirs}/documents/{doc}"
    r = await api.put(url, files={"file": ("faq.md", b"x")}, headers=bearer(sub="uid-2"))
    assert r.status_code == 404
    url = f"/deployments/{dep}/documents/{doc}"
    assert (await api.put(url, files={"file": ("faq.md", b"x")}, headers=bearer(sub="uid-2"))).status_code == 404
    assert (await upload(api, "missing")).status_code == 404
    assert len(await chunks_of(api, doc)) == 1


async def test_signing_in_and_a_live_company_are_required(api):
    dep = await deployment(api)
    assert (await api.get(f"/deployments/{dep}/documents")).status_code == 401
    assert (await api.get("/deployments")).status_code == 401
    async with api.database.sessions() as session:
        await session.execute(update(Companies).values(deleted_at="2026-01-01 00:00:00"))
        await session.commit()
    assert (await upload(api, dep)).status_code == 403
    assert (await api.get("/deployments", headers=bearer())).status_code == 403


async def test_a_company_lists_only_its_own_deployments_without_caching(api):
    assert (await api.get("/deployments", headers=bearer())).json() == []
    mine = await deployment(api)
    await deployment(api, sub="uid-2")
    r = await api.get("/deployments", headers=bearer())
    assert [d["id"] for d in r.json()] == [mine]
    assert r.json()[0]["persona_name"] == "Aria" and "embed_key" not in r.json()[0]
    assert r.headers["cache-control"] == "no-store"
    assert service.MAX_DOCUMENTS == 100

import httpx
import pytest
from sqlalchemy import select

import app.db.schema  # noqa: F401  (registers every table the foreign keys name)
from app.chat import completion, config
from app.db.schema.message_sources import MessageSources
from app.db.schema.messages import Messages
from app.documents import embeddings
from app.http.app import create_app
from app.http.settings import Settings
from tests.firebase import bearer, use_test_key

PERSONA = {"persona_name": "Aria", "persona_system_prompt": "Be brief."}
QUESTION = "When do courses start?"


class Fakes:
    """Texts about courses point one way and everything else at right angles, so relevance is predictable."""

    def __init__(self):
        self.prompts = []
        self.fail_embedding = False
        self.fail_completion = False
        self.reply = "They begin then."

    async def embed_with_usage(self, texts):
        if self.fail_embedding:
            raise embeddings.EmbeddingError("down")
        return [embeddings.to_bytes([1.0, 0.0] if "ourses" in t else [0.0, 1.0]) for t in texts], 1000

    async def embed(self, texts):
        return (await self.embed_with_usage(texts))[0]

    async def complete(self, system, user):
        if self.fail_completion:
            raise completion.CompletionError("down")
        self.prompts.append((system, user))
        return completion.Completion(self.reply, 1000, 100)


@pytest.fixture
def fakes(monkeypatch):
    fake = Fakes()
    monkeypatch.setattr(embeddings, "embed", fake.embed)
    monkeypatch.setattr(embeddings, "embed_with_usage", fake.embed_with_usage)
    monkeypatch.setattr(completion, "complete", fake.complete)
    return fake


@pytest.fixture
async def api(monkeypatch, tmp_path, fakes):
    use_test_key(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", f"file:{(tmp_path / 'app.db').as_posix()}")
    application = create_app(settings=Settings(env="production"))
    await application.state.db.create_all()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test") as client:
        client.database = application.state.db
        yield client
    await application.state.db.dispose()


async def deployment(api, **user):
    return (await api.post("/deployments", json=PERSONA, headers=bearer(**user))).json()


async def upload(api, dep, content, name="faq.md", **user):
    url = f"/deployments/{dep['id']}/documents"
    return await api.post(url, files={"file": (name, content)}, headers=bearer(**user))


async def start(api, dep):
    r = await api.post("/chat/sessions", json={"embed_key": dep["embed_key"]})
    assert r.status_code == 201
    return r.json()["session_id"]


async def ask(api, dep, session_id, text=QUESTION):
    body = {"embed_key": dep["embed_key"], "text": text}
    return await api.post(f"/chat/sessions/{session_id}/messages", json=body)


async def rows(api, model):
    async with api.database.sessions() as session:
        return list((await session.scalars(select(model))).all())


@pytest.mark.parametrize("route", ["same name", "replace"])
async def test_the_next_message_uses_the_re_uploaded_content(api, fakes, route):
    dep = await deployment(api)
    doc = (await upload(api, dep, b"Courses start in May.")).json()["id"]
    running = await start(api, dep)
    assert (await ask(api, dep, running)).json()["sources"] == ["faq.md"]
    assert "May" in fakes.prompts[-1][1]

    if route == "replace":
        url = f"/deployments/{dep['id']}/documents/{doc}"
        files = {"file": ("faq.md", b"Courses start in June.")}
        assert (await api.put(url, files=files, headers=bearer())).status_code == 200
    else:
        assert (await upload(api, dep, b"Courses start in June.")).status_code == 200

    for session_id in (running, await start(api, dep)):
        r = await ask(api, dep, session_id)
        assert r.json()["sources"] == ["faq.md"]
        assert "June" in fakes.prompts[-1][1] and "May" not in fakes.prompts[-1][1]


async def test_a_failed_re_upload_stops_the_document_being_used_until_one_succeeds(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    assert (await upload(api, dep, b"x" * 10_241)).status_code == 413
    r = await ask(api, dep, session_id)
    assert (r.json()["answer"], r.json()["sources"]) == (config.FALLBACK_ANSWER, [])
    assert fakes.prompts == []

    await upload(api, dep, b"Courses start in June.")
    assert (await ask(api, dep, session_id)).json()["sources"] == ["faq.md"]


async def test_only_this_deployments_chunks_are_retrieved(api, fakes):
    mine, theirs = await deployment(api), await deployment(api, sub="uid-2")
    await upload(api, theirs, b"Courses at the other company start in July.", "theirs.md", sub="uid-2")
    r = await ask(api, mine, await start(api, mine))
    assert (r.json()["answer"], r.json()["sources"]) == (config.FALLBACK_ANSWER, [])
    await upload(api, mine, b"Courses start in May.")
    assert (await ask(api, mine, await start(api, mine))).json()["sources"] == ["faq.md"]
    assert "July" not in fakes.prompts[-1][1]


async def test_messages_sources_and_cost_are_logged(api, fakes):
    dep = await deployment(api)
    doc = (await upload(api, dep, b"Courses start in May.")).json()["id"]
    r = await ask(api, dep, await start(api, dep))
    stored = {m.role: m for m in await rows(api, Messages)}
    assert stored["user"].text == QUESTION and stored["user"].cost is None
    assert stored["assistant"].id == r.json()["message_id"]
    assert stored["assistant"].cost == pytest.approx((1000 * 0.02 + 1000 * 2.5 + 100 * 10) / 1_000_000)
    assert [(s.message_id, s.document_id) for s in await rows(api, MessageSources)] == [(stored["assistant"].id, doc)]
    system = fakes.prompts[-1][0]
    assert "Aria" in system and "Be brief." in system


async def test_an_unrelated_question_or_a_model_that_does_not_know_cites_nothing(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    r = await ask(api, dep, session_id, "What is the weather?")
    assert (r.json()["answer"], r.json()["sources"]) == (config.FALLBACK_ANSWER, [])
    assert fakes.prompts == []
    fakes.reply = config.FALLBACK_ANSWER
    assert (await ask(api, dep, session_id)).json()["sources"] == []
    assert await rows(api, MessageSources) == []


@pytest.mark.parametrize("failing", ["fail_embedding", "fail_completion"])
async def test_an_openai_failure_gives_502_and_stores_nothing(api, fakes, failing):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    setattr(fakes, failing, True)
    r = await ask(api, dep, session_id)
    assert (r.status_code, r.json()) == (502, {"error": "answer-failed"})
    assert await rows(api, Messages) == []


async def test_bad_keys_sessions_and_text_are_refused(api):
    dep, other = await deployment(api), await deployment(api)
    session_id = await start(api, dep)
    assert (await api.post("/chat/sessions", json={"embed_key": "nope"})).status_code == 404
    assert (await ask(api, other, session_id)).status_code == 404
    assert (await ask(api, dep, "missing")).status_code == 404
    assert (await ask(api, dep, session_id, "   ")).status_code == 422
    assert (await ask(api, dep, session_id, "a" * 2001)).status_code == 422


async def test_the_completion_client_reads_the_answer_and_token_usage(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    body = {"choices": [{"message": {"content": " Hi "}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}
    ok = httpx.MockTransport(lambda request: httpx.Response(200, json=body))
    assert await completion.complete("s", "u", ok) == completion.Completion("Hi", 5, 2)
    for transport in (
        httpx.MockTransport(lambda request: httpx.Response(500)),
        httpx.MockTransport(lambda request: httpx.Response(200, json={"choices": []})),
    ):
        with pytest.raises(completion.CompletionError):
            await completion.complete("s", "u", transport)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(completion.CompletionError):
        await completion.complete("s", "u", ok)

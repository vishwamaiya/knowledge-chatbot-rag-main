import asyncio
import json

import httpx
import pytest
from sqlalchemy import func, select, update

import app.db.schema  # noqa: F401  (registers every table the foreign keys name)
from app.chat import completion, config, extraction, retrieval, rewrite
from app.db.schema.accepted_messages import AcceptedMessages
from app.db.schema.chat_sessions import ChatSessions
from app.db.schema.companies import Companies
from app.db.schema.deployments import Deployments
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
        self.used = [1]
        self.raw = None  # a reply sent as it is
        self.extracted = (None, None)  # (name, question) of a first message
        self.extractions = []
        self.fail_extraction = False
        self.rewritten = None  # the standalone question; None leaves the message as it is
        self.rewrites = []  # (message, history)
        self.histories = []  # history of each answer call
        self.fail_rewrite = False
        self.vectors = {}  # text -> embedding, for texts that need a particular score

    async def rewrite(self, message, history):
        if self.fail_rewrite:
            raise completion.CompletionError("down")
        self.rewrites.append((message, list(history)))
        return rewrite.Rewrite(self.rewritten or message, 200, 20)

    async def extract(self, message):
        if self.fail_extraction:
            raise completion.CompletionError("down")
        self.extractions.append(message)
        return extraction.Extraction(*self.extracted, 0, 0)

    async def embed_with_usage(self, texts):
        if self.fail_embedding:
            raise embeddings.EmbeddingError("down")
        vectors = [self.vectors.get(t, [1.0, 0.0] if "ourses" in t else [0.0, 1.0]) for t in texts]
        return [embeddings.to_bytes(v) for v in vectors], 1000

    async def embed(self, texts):
        return (await self.embed_with_usage(texts))[0]

    async def complete(self, system, user, json_mode=False, history=()):
        if self.fail_completion:
            raise completion.CompletionError("down")
        self.prompts.append((system, user))
        self.histories.append(list(history))
        reply = self.raw or json.dumps({"answer": self.reply, "used": self.used})
        return completion.Completion(reply, 1000, 100)


@pytest.fixture
def fakes(monkeypatch):
    fake = Fakes()
    monkeypatch.setattr(embeddings, "embed", fake.embed)
    monkeypatch.setattr(embeddings, "embed_with_usage", fake.embed_with_usage)
    monkeypatch.setattr(completion, "complete", fake.complete)
    monkeypatch.setattr(extraction, "extract", fake.extract)
    monkeypatch.setattr(rewrite, "rewrite", fake.rewrite)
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


@pytest.mark.parametrize("limit", [1, config.TOP_CHUNKS])
async def test_another_companys_better_match_is_never_retrieved(api, fakes, limit):
    """Fails if the deployment_id filter is removed from the retrieval query (REQ-029)."""
    ours, theirs = "Courses and fees are listed here.", "Courses at Company B start in July."
    fakes.vectors[ours] = [0.8, 0.6]  # relevant, but a weaker match than Company B's [1, 0]
    a, b = await deployment(api), await deployment(api, sub="uid-2")
    mine = (await upload(api, a, ours.encode(), "ours.md")).json()["id"]
    assert (await upload(api, b, theirs.encode(), "theirs.md", sub="uid-2")).status_code == 201

    async with api.database.sessions() as session:
        question = embeddings.to_bytes([1.0, 0.0])
        matches = await retrieval.best_chunks(session, a["id"], question, limit)
    assert [(match.document_id, match.text) for match in matches] == [(mine, ours)]

    r = await ask(api, a, await start(api, a))
    assert r.json()["sources"] == ["ours.md"]
    assert ours in fakes.prompts[-1][1] and "Company B" not in fakes.prompts[-1][1]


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
    assert all(m.cost is not None for m in await rows(api, Messages) if m.role == "assistant")


async def test_only_the_documents_of_used_extracts_are_named_once(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May. " * 100, "long.md")
    unused = (await upload(api, dep, b"Courses cost money.", "unused.md")).json()["id"]
    session_id = await start(api, dep)
    await ask(api, dep, session_id)
    prompt = fakes.prompts[-1][1]
    numbers = {name: [n for n in range(1, 5) if f"[{n}] {name}\n" in prompt] for name in ("long.md", "unused.md")}
    assert len(numbers["long.md"]) > 1 and len(numbers["unused.md"]) == 1

    async with api.database.sessions() as session:
        for row in await session.scalars(select(MessageSources)):
            await session.delete(row)
        await session.commit()
    fakes.used = [*numbers["long.md"], 0, -1, 99, "2", True, None]
    r = await ask(api, dep, session_id)
    assert r.json()["sources"] == ["long.md"]
    stored = [s.document_id for s in await rows(api, MessageSources)]
    assert len(stored) == 1 and unused not in stored


@pytest.mark.parametrize("raw", ["no idea", '{"used": [1]}', '{"answer": " ", "used": []}', "{broken}"])
async def test_an_unreadable_answer_gives_502_and_stores_nothing(api, fakes, raw):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    fakes.raw = raw
    assert (await ask(api, dep, await start(api, dep))).status_code == 502
    assert await rows(api, Messages) == []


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
    sent = []
    record = httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200, json=body))
    await completion.complete("s", "u", record, json_mode=True)
    assert json.loads(sent[0].content)["response_format"] == {"type": "json_object"}
    for transport in (
        httpx.MockTransport(lambda request: httpx.Response(500)),
        httpx.MockTransport(lambda request: httpx.Response(200, json={"choices": []})),
    ):
        with pytest.raises(completion.CompletionError):
            await completion.complete("s", "u", transport)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(completion.CompletionError):
        await completion.complete("s", "u", ok)


REAL_EXTRACT = extraction.extract
REAL_REWRITE = rewrite.rewrite


async def visitor_names(api):
    return [s.visitor_name for s in await rows(api, ChatSessions)]


async def test_a_session_starts_with_the_combined_prompt_and_never_shows_the_system_prompt(api):
    dep = await deployment(api)
    r = await api.post("/chat/sessions", json={"embed_key": dep["embed_key"]})
    body = r.json()
    assert body.pop("session_id")
    assert body == {
        "persona_name": "Aria",
        "opening_message": "I am Aria, please tell me your name, also please state your query.",
    }


@pytest.mark.parametrize(
    ("extracted", "name", "asked"),
    [
        (("Priya", QUESTION), "Priya", QUESTION),
        ((None, QUESTION), None, "I am new. " + QUESTION),
        ((None, None), None, "I am new. " + QUESTION),
    ],
)
async def test_the_first_reply_saves_a_given_name_and_answers(api, fakes, extracted, name, asked):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    fakes.extracted = extracted
    r = await ask(api, dep, await start(api, dep), "I am new. " + QUESTION)
    assert r.json()["sources"] == ["faq.md"]
    assert fakes.prompts[-1][1].endswith(f"Question: {asked}")
    assert await visitor_names(api) == [name]
    assert "I am new. " + QUESTION in [m.text for m in await rows(api, Messages)]


async def test_a_name_alone_is_greeted_and_later_messages_are_not_read_for_a_name(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    fakes.extracted = ("Priya", None)
    r = await ask(api, dep, session_id, "Priya")
    assert (r.json()["answer"], r.json()["sources"]) == ("Nice to meet you, Priya. What would you like to ask?", [])
    assert fakes.prompts == []
    assert (await ask(api, dep, session_id)).json()["sources"] == ["faq.md"]
    assert fakes.extractions == ["Priya"]
    assert await visitor_names(api) == ["Priya"]


async def test_a_failed_extraction_stores_nothing(api, fakes):
    dep = await deployment(api)
    session_id = await start(api, dep)
    fakes.fail_extraction = True
    assert (await ask(api, dep, session_id)).status_code == 502
    assert await rows(api, Messages) == []


@pytest.mark.parametrize("model", [Deployments, Companies])
async def test_a_deleted_deployment_or_company_gets_no_session(api, model):
    dep = await deployment(api)
    async with api.database.sessions() as session:
        for row in await session.scalars(select(model)):
            row.deleted_at = "2026-01-01 00:00:00"
        await session.commit()
    assert (await api.post("/chat/sessions", json={"embed_key": dep["embed_key"]})).status_code == 404
    assert await rows(api, ChatSessions) == []


async def test_extraction_reads_the_models_json(monkeypatch):
    replies = iter(['```json\n{"name": " Priya ", "question": null}\n```', '{"name": 5, "question": "  "}', "no idea"])

    async def complete(system, user):
        return completion.Completion(next(replies), 7, 3)

    monkeypatch.setattr(completion, "complete", complete)
    assert await REAL_EXTRACT("Priya") == extraction.Extraction("Priya", None, 7, 3)
    assert await REAL_EXTRACT("x") == extraction.Extraction(None, None, 7, 3)
    with pytest.raises(completion.CompletionError):
        await REAL_EXTRACT("x")


@pytest.mark.parametrize("configured", ["", "https://admin.example"])
async def test_any_origin_may_call_the_chat_routes_and_only_them(monkeypatch, tmp_path, configured):
    monkeypatch.setenv("DATABASE_URL", f"file:{(tmp_path / 'app.db').as_posix()}")
    application = create_app(settings=Settings(env="production", cors_origins=configured))
    headers = {"Origin": "https://company.example", "Access-Control-Request-Method": "POST"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test") as client:
        for path in ("/chat/sessions", "/chat/sessions/x/messages"):
            r = await client.options(path, headers=headers)
            assert (r.status_code, r.headers["access-control-allow-origin"]) == (200, "*")
        r = await client.options("/deployments", headers=headers)
        assert "access-control-allow-origin" not in r.headers
    await application.state.db.dispose()


async def test_a_follow_up_is_searched_and_answered_with_the_earlier_turns(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses include sample projects.")
    session_id = await start(api, dep)
    await ask(api, dep, session_id)
    assert fakes.rewrites == [] and fakes.histories == [[]]

    fakes.rewritten = "What are the sample projects of the courses?"
    r = await ask(api, dep, session_id, "What are the sample projects?")
    # the message alone matches nothing, so a source shows the rewritten question was searched
    assert r.json()["sources"] == ["faq.md"]
    turns = [("user", QUESTION), ("assistant", fakes.reply)]
    assert fakes.rewrites == [("What are the sample projects?", turns)]
    assert fakes.histories[-1] == turns
    assert fakes.prompts[-1][1].endswith("Question: What are the sample projects?")
    [cost] = [m.cost for m in await rows(api, Messages) if m.id == r.json()["message_id"]]
    assert cost == pytest.approx((1000 * 0.02 + 1200 * 2.5 + 120 * 10) / 1_000_000)


@pytest.mark.parametrize("cap", [None, 2])
async def test_only_the_last_pairs_of_this_session_are_sent_and_all_stay_stored(api, fakes, cap):
    dep = await deployment(api)
    if cap:
        async with api.database.sessions() as session:
            (await session.get(Deployments, dep["id"])).max_history_turns = cap
            await session.commit()
    await limit_to(api, dep, 100)  # more messages than the default rate limit allows in a minute
    await upload(api, dep, b"Courses start in May.")
    await ask(api, dep, await start(api, dep), "Courses in another session?")
    session_id = await start(api, dep)
    pairs = cap or 10
    asked = [f"Courses question {number}?" for number in range(pairs + 3)]
    for text in asked:
        assert (await ask(api, dep, session_id, text)).status_code == 200

    turns = [turn for text in asked[-pairs - 1 : -1] for turn in (("user", text), ("assistant", fakes.reply))]
    assert fakes.rewrites[-1] == (asked[-1], turns)
    assert fakes.histories[-1] == turns
    stored = [m.text for m in await rows(api, Messages) if m.session_id == session_id and m.role == "user"]
    assert sorted(stored) == sorted(asked)
    assert len(await rows(api, Messages)) == 2 * (len(asked) + 1)


async def test_a_failed_rewrite_gives_502_and_stores_nothing_more(api, fakes):
    dep = await deployment(api)
    session_id = await start(api, dep)
    await ask(api, dep, session_id)
    fakes.fail_rewrite = True
    assert (await ask(api, dep, session_id)).status_code == 502
    assert len(await rows(api, Messages)) == 2


async def test_the_rewrite_reads_the_models_json(monkeypatch):
    replies = iter(['{"question": " Projects of the Python course? "}', '{"question": " "}', "no idea"])
    sent = []

    async def complete(system, user, json_mode=False):
        sent.append(json.loads(user))
        return completion.Completion(next(replies), 7, 3)

    monkeypatch.setattr(completion, "complete", complete)
    expected = rewrite.Rewrite("Projects of the Python course?", 7, 3)
    assert await REAL_REWRITE("Projects?", [("user", "Python course?")]) == expected
    assert sent[0] == {"earlier_turns": [{"role": "user", "text": "Python course?"}], "new_message": "Projects?"}
    for _ in range(2):
        with pytest.raises(completion.CompletionError):
            await REAL_REWRITE("x", [])


async def test_the_completion_client_sends_earlier_turns_before_the_new_message(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    body = {"choices": [{"message": {"content": "Hi"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}
    sent = []
    record = httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200, json=body))
    await completion.complete("s", "u", record, history=[("user", "q"), ("assistant", "a")])
    assert [(m["role"], m["content"]) for m in json.loads(sent[0].content)["messages"]] == [
        ("system", "s"),
        ("user", "q"),
        ("assistant", "a"),
        ("user", "u"),
    ]


@pytest.mark.parametrize("used", [[], [9], [True], None, "1"])
async def test_an_answer_that_rests_on_no_extract_becomes_the_fallback(api, fakes, used):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    fakes.reply, fakes.used = "Paris is the capital of France.", used
    r = await ask(api, dep, await start(api, dep))
    assert (r.json()["answer"], r.json()["sources"]) == (config.FALLBACK_ANSWER, [])
    [reply] = [m for m in await rows(api, Messages) if m.role == "assistant"]
    assert reply.text == config.FALLBACK_ANSWER
    assert reply.cost == pytest.approx((1000 * 0.02 + 1000 * 2.5 + 100 * 10) / 1_000_000)
    assert await rows(api, MessageSources) == []


@pytest.mark.parametrize("documents", [True, False])
async def test_an_unsupported_question_is_logged_and_the_session_goes_on(api, fakes, documents):
    dep = await deployment(api)
    if documents:
        await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    for text in ("What is the capital of France?", "And of Spain?"):
        r = await ask(api, dep, session_id, text)
        assert (r.status_code, r.json()["answer"], r.json()["sources"]) == (200, config.FALLBACK_ANSWER, [])
    assert fakes.prompts == []  # no answer call, so nothing could come from general knowledge
    stored = await rows(api, Messages)
    assert len(stored) == 4
    assert all(m.cost > 0 for m in stored if m.role == "assistant")
    assert await rows(api, MessageSources) == []


async def test_a_score_equal_to_the_threshold_is_answered(api, fakes, monkeypatch):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    monkeypatch.setattr(config, "MIN_RELEVANCE_SCORE", 1.0)  # the fakes' matching score
    assert (await ask(api, dep, await start(api, dep))).json()["answer"] == fakes.reply


async def rate(api, dep, session_id, message_id, feedback="up"):
    body = {"embed_key": dep["embed_key"], "feedback": feedback}
    return await api.post(f"/chat/sessions/{session_id}/messages/{message_id}/feedback", json=body)


async def ratings(api):
    return {m.id: m.feedback for m in await rows(api, Messages)}


async def test_a_reply_is_rated_and_the_rating_can_be_changed(api, fakes):
    dep = await deployment(api)
    session_id = await start(api, dep)
    first = (await ask(api, dep, session_id)).json()["message_id"]  # the does-not-know reply
    second = (await ask(api, dep, session_id)).json()["message_id"]
    assert set((await ratings(api)).values()) == {None}
    for value in ("up", "down", "down", "up"):
        assert (await rate(api, dep, session_id, first, value)).status_code == 204
        stored = await ratings(api)
        assert (stored[first], stored[second]) == (value, None)


@pytest.mark.parametrize("value", ["sideways", "", None])
async def test_only_up_or_down_is_accepted(api, fakes, value):
    dep = await deployment(api)
    session_id = await start(api, dep)
    reply = (await ask(api, dep, session_id)).json()["message_id"]
    await rate(api, dep, session_id, reply)
    assert (await rate(api, dep, session_id, reply, value)).status_code == 422
    assert (await ratings(api))[reply] == "up"


async def test_only_a_reply_of_the_visitors_own_session_can_be_rated(api, fakes):
    dep = await deployment(api)
    other = await deployment(api, sub="other", email="other@example.com")
    session_id = await start(api, dep)
    reply = (await ask(api, dep, session_id)).json()["message_id"]
    [question] = [m.id for m in await rows(api, Messages) if m.role == "user"]
    attempts = [
        (dep, session_id, question),
        (dep, await start(api, dep), reply),
        (other, session_id, reply),
        (other, await start(api, other), reply),
        (dep, session_id, "unknown"),
        (dep, "unknown", reply),
        ({"embed_key": "unknown"}, session_id, reply),
    ]
    for attempt in attempts:
        assert (await rate(api, *attempt)).status_code == 404
    assert set((await ratings(api)).values()) == {None}


async def limit_to(api, dep, limit):
    async with api.database.sessions() as session:
        await session.execute(
            update(Deployments).where(Deployments.id == dep["id"]).values(rate_limit_per_minute=limit)
        )
        await session.commit()


async def age(api, seconds, row_id=None):
    """Moves accepted messages (or one of them) into the past."""
    past = func.strftime("%Y-%m-%d %H:%M:%f", "now", f"-{seconds} seconds")
    statement = update(AcceptedMessages).values(created_at=past)
    if row_id:
        statement = statement.where(AcceptedMessages.id == row_id)
    async with api.database.sessions() as session:
        await session.execute(statement)
        await session.commit()


async def test_the_eleventh_message_in_a_minute_is_refused_without_cost(api, fakes):
    dep = await deployment(api)
    await upload(api, dep, b"Courses start in May.")
    session_id = await start(api, dep)
    for _ in range(10):
        assert (await ask(api, dep, session_id)).status_code == 200
    calls = (len(fakes.prompts), len(fakes.rewrites), len(fakes.extractions))
    r = await ask(api, dep, session_id)
    assert (r.status_code, r.json()) == (429, {"error": "rate-limited"})
    assert (len(fakes.prompts), len(fakes.rewrites), len(fakes.extractions)) == calls
    assert len(await rows(api, Messages)) == 20 and len(await rows(api, AcceptedMessages)) == 10


async def test_one_more_is_accepted_once_the_oldest_is_a_minute_old(api, fakes):
    dep = await deployment(api)
    await limit_to(api, dep, 2)
    session_id = await start(api, dep)
    await ask(api, dep, session_id)
    [first] = await rows(api, AcceptedMessages)
    await ask(api, dep, session_id)
    await age(api, 59, first.id)
    for _ in range(3):  # refusals do not count, so they cannot lengthen the wait
        assert (await ask(api, dep, session_id)).status_code == 429
    await age(api, 61, first.id)
    assert (await ask(api, dep, session_id)).status_code == 200
    assert (await ask(api, dep, session_id)).status_code == 429


async def test_a_limit_affects_only_its_own_session_and_not_rating(api, fakes):
    dep, other = await deployment(api), await deployment(api, sub="uid-2")
    await limit_to(api, dep, 1)
    session_id = await start(api, dep)
    reply = (await ask(api, dep, session_id)).json()["message_id"]
    assert (await ask(api, dep, session_id)).status_code == 429
    assert (await ask(api, dep, await start(api, dep))).status_code == 200
    assert (await ask(api, other, await start(api, other))).status_code == 200
    assert (await rate(api, dep, session_id, reply)).status_code == 204


async def test_a_message_that_could_not_be_answered_still_counts(api, fakes):
    dep = await deployment(api)
    await limit_to(api, dep, 1)
    session_id = await start(api, dep)
    fakes.fail_embedding = True
    assert (await ask(api, dep, session_id)).status_code == 502
    assert (await ask(api, dep, session_id)).status_code == 429


async def test_parallel_messages_do_not_pass_the_limit(api, fakes):
    dep = await deployment(api)
    await limit_to(api, dep, 3)
    session_id = await start(api, dep)
    replies = await asyncio.gather(*(ask(api, dep, session_id) for _ in range(8)))
    assert sorted(r.status_code for r in replies) == [200] * 3 + [429] * 5

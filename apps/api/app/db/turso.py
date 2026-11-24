"""Async DBAPI shim for Turso (libsql) over its HTTP pipeline API (httpx, no native driver).

It mimics the part of aiosqlite that SQLAlchemy's aiosqlite dialect uses, so the engine stays async:
create_async_engine("sqlite+aiosqlite://", connect_args={"async_creator_fn": turso_creator(url, token)}).
One connection is one Hrana stream (kept open with a baton); transactions are BEGIN/COMMIT on that stream.
"""

import base64
import sqlite3
from collections import deque
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import httpx

_WRITE_VERBS = ("insert", "update", "delete", "replace")


def http_url(url: str) -> str:
    """libsql://x.turso.io -> https://x.turso.io (wss:// likewise)."""
    for old, new in (("libsql://", "https://"), ("wss://", "https://"), ("ws://", "http://")):
        if url.startswith(old):
            return new + url[len(old) :]
    return url


def _encode(value: Any) -> dict[str, Any]:
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": str(int(value))}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"type": "blob", "base64": base64.b64encode(bytes(value)).decode().rstrip("=")}
    return {"type": "text", "value": str(value)}


def _decode(cell: dict[str, Any]) -> Any:
    kind = cell.get("type")
    if kind == "null":
        return None
    if kind == "integer":
        return int(cell["value"])
    if kind == "float":
        return float(cell["value"])
    if kind == "blob":
        data = cell["base64"]
        return base64.b64decode(data + "=" * (-len(data) % 4))
    return cell["value"]


def _error(message: str) -> sqlite3.Error:
    lowered = message.lower()
    if "constraint" in lowered:
        return sqlite3.IntegrityError(message)
    return sqlite3.OperationalError(message)


class TursoCursor:
    arraysize = 1

    def __init__(self, connection: "TursoConnection") -> None:
        self._connection = connection
        self.description: tuple[Any, ...] | None = None
        self.rowcount = -1
        self.lastrowid: int | None = None
        self._rows: deque[tuple[Any, ...]] = deque()

    async def __aenter__(self) -> "TursoCursor":
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()

    async def close(self) -> None:
        self._rows.clear()

    async def execute(self, sql: str, parameters: Sequence[Any] = ()) -> "TursoCursor":
        results = await self._connection._run(sql, [list(parameters)])
        self._apply(results[-1])
        return self

    async def executemany(self, sql: str, seq_of_parameters: Sequence[Sequence[Any]]) -> "TursoCursor":
        batch = [list(p) for p in seq_of_parameters]
        total = 0
        if batch:
            results = await self._connection._run(sql, batch)
            total = sum(int(r.get("affected_row_count", 0)) for r in results)
            self._apply(results[-1])
        self.rowcount = total
        self.description = None
        self._rows.clear()
        return self

    def _apply(self, result: dict[str, Any]) -> None:
        cols = result.get("cols") or []
        self.description = tuple((c.get("name"), None, None, None, None, None, None) for c in cols) or None
        self._rows = deque(tuple(_decode(c) for c in row) for row in result.get("rows") or [])
        self.rowcount = int(result.get("affected_row_count", -1)) if not cols else -1
        last = result.get("last_insert_rowid")
        self.lastrowid = int(last) if last is not None else None

    async def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows.popleft() if self._rows else None

    async def fetchmany(self, size: int | None = None) -> list[tuple[Any, ...]]:
        count = size or self.arraysize
        return [self._rows.popleft() for _ in range(min(count, len(self._rows)))]

    async def fetchall(self) -> list[tuple[Any, ...]]:
        rows = list(self._rows)
        self._rows.clear()
        return rows

    async def setinputsizes(self, *_: Any) -> None:
        return None

    async def nextset(self) -> None:
        return None

    def setoutputsize(self, *_: Any) -> None:
        return None

    def __aiter__(self) -> "TursoCursor":
        return self

    async def __anext__(self) -> tuple[Any, ...]:
        row = await self.fetchone()
        if row is None:
            raise StopAsyncIteration
        return row


class TursoConnection:
    def __init__(self, url: str, token: str | None, timeout: float = 30.0) -> None:
        self._endpoint = http_url(url).rstrip("/") + "/v2/pipeline"
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self._client = httpx.AsyncClient(headers=headers, timeout=timeout)
        self._baton: str | None = None
        self._in_tx = False
        self._closed = False

    async def _pipeline(self, requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if self._closed:
            raise ValueError("connection closed")
        body: dict[str, Any] = {"requests": requests}
        if self._baton:
            body["baton"] = self._baton
        try:
            response = await self._client.post(self._endpoint, json=body)
        except httpx.HTTPError as err:
            self._baton, self._in_tx = None, False
            raise sqlite3.OperationalError(f"turso request failed: {type(err).__name__}") from err
        if response.status_code in (401, 403):
            raise sqlite3.OperationalError("turso rejected the auth token")
        if response.status_code >= 400:
            self._baton, self._in_tx = None, False
            raise sqlite3.OperationalError(f"turso HTTP {response.status_code}: {response.text[:200]}")
        data = response.json()
        self._baton = data.get("baton")
        results: list[dict[str, Any]] = []
        for item in data["results"]:
            if item.get("type") == "error":
                raise _error(item["error"]["message"])
            results.append(item.get("response", {}).get("result") or {})
        return results

    async def _run(self, sql: str, param_sets: list[list[Any]]) -> list[dict[str, Any]]:
        requests: list[dict[str, Any]] = []
        began = False
        if not self._in_tx and sql.lstrip().lower().startswith(_WRITE_VERBS):
            requests.append({"type": "execute", "stmt": {"sql": "BEGIN"}})
            began = True
        for params in param_sets:
            requests.append({"type": "execute", "stmt": {"sql": sql, "args": [_encode(p) for p in params]}})
        try:
            results = await self._pipeline(requests)
        except sqlite3.Error:
            if began:
                self._in_tx = False
            raise
        if began:
            self._in_tx = True
            results = results[1:]
        return results

    @property
    def _connection(self) -> bool:  # truthy while open: the aiosqlite adapter checks it before commit/rollback
        return not self._closed

    def cursor(self) -> TursoCursor:
        return TursoCursor(self)

    async def commit(self) -> None:
        if self._in_tx:
            self._in_tx = False
            await self._pipeline([{"type": "execute", "stmt": {"sql": "COMMIT"}}])

    async def rollback(self) -> None:
        if self._in_tx:
            self._in_tx = False
            await self._pipeline([{"type": "execute", "stmt": {"sql": "ROLLBACK"}}])

    async def create_function(self, *_: Any, **__: Any) -> None:
        return None  # custom SQL functions (regexp, floor) are not available remotely

    async def close(self) -> None:
        if self._closed:
            return
        try:
            if self._baton:
                await self._pipeline([{"type": "close"}])
        except sqlite3.Error:
            pass
        self._closed = True
        await self._client.aclose()

    def stop(self) -> None:
        self._closed = True


def turso_creator(url: str, token: str | None) -> Callable[..., Awaitable[TursoConnection]]:
    async def creator(*_: Any, **__: Any) -> TursoConnection:
        return TursoConnection(url, token)

    return creator

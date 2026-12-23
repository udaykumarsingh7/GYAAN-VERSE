from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest

from app import create_app


class FakeQuery:
    """In-memory query builder mimicking supabase-py table().select/insert/update."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows
        self._op = "select"
        self._payload: Any = None
        self._filters: list[tuple[str, Any]] = []
        self._order_col: str | None = None
        self._order_desc: bool = False
        self._limit: int | None = None

    def select(self, *_args) -> "FakeQuery":
        self._op = "select"
        return self

    def insert(self, payload: dict[str, Any]) -> "FakeQuery":
        self._op = "insert"
        self._payload = deepcopy(payload)
        return self

    def update(self, payload: dict[str, Any]) -> "FakeQuery":
        self._op = "update"
        self._payload = deepcopy(payload)
        return self

    def delete(self) -> "FakeQuery":
        self._op = "delete"
        return self

    def eq(self, col: str, val: Any) -> "FakeQuery":
        self._filters.append(("eq", col, val))
        return self

    def gte(self, col: str, val: Any) -> "FakeQuery":
        self._filters.append(("gte", col, val))
        return self

    def order(self, col: str, desc: bool = False) -> "FakeQuery":
        self._order_col = col
        self._order_desc = desc
        return self

    def limit(self, count: int) -> "FakeQuery":
        self._limit = count
        return self

    def _matches(self, row: dict[str, Any]) -> bool:
        for op, col, val in self._filters:
            if op == "eq" and row.get(col) != val:
                return False
            if op == "gte" and (row.get(col) or "") < val:
                return False
        return True

    def execute(self) -> SimpleNamespace:
        if self._op == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            for item in items:
                self._rows.append(item)
            return SimpleNamespace(data=deepcopy(items))

        if self._op == "update":
            updated = []
            for row in self._rows:
                if self._matches(row):
                    row.update(deepcopy(self._payload))
                    updated.append(deepcopy(row))
            return SimpleNamespace(data=updated)

        if self._op == "delete":
            kept = []
            deleted = []
            for row in self._rows:
                if self._matches(row):
                    deleted.append(deepcopy(row))
                else:
                    kept.append(row)
            self._rows[:] = kept
            return SimpleNamespace(data=deleted)

        result = [deepcopy(r) for r in self._rows if self._matches(r)]
        if self._order_col:
            result.sort(key=lambda r: r.get(self._order_col) or "", reverse=self._order_desc)
        if self._limit is not None:
            result = result[: self._limit]
        return SimpleNamespace(data=result)


class FakeSupabase:
    """In-memory Supabase client double for unit testing without live cloud calls."""

    def __init__(self) -> None:
        self._tables: dict[str, list[dict[str, Any]]] = {}

    def table(self, name: str) -> FakeQuery:
        rows = self._tables.setdefault(name, [])
        return FakeQuery(rows)


FAKE_TOKENS = {
    "token-alice": {
        "uid": "user-alice",
        "email": "alice@college.edu",
        "name": "Alice Sharma",
    },
    "token-bob": {
        "uid": "user-bob",
        "email": "bob@college.edu",
        "name": "Bob Rao",
    },
}


def fake_verify_token(token: str) -> dict[str, Any]:
    if token not in FAKE_TOKENS:
        raise ValueError("Invalid or expired token")
    return FAKE_TOKENS[token]


@pytest.fixture()
def fake_db() -> FakeSupabase:
    return FakeSupabase()


@pytest.fixture()
def app(fake_db: FakeSupabase):
    return create_app(
        {
            "TESTING": True,
            "SUPABASE_AUTH_VERIFIER": fake_verify_token,
            "SUPABASE_CLIENT": fake_db,
            "FRONTEND_ORIGIN": "http://localhost:5173",
        }
    )


@pytest.fixture()
def client(app):
    return app.test_client()

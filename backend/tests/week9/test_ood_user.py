from fastapi.testclient import TestClient
import asyncio
import json
from datetime import datetime, timedelta, timezone
import pytest
import routes

client = TestClient(routes.app, raise_server_exceptions=False)

class FakeResult:
    def __init__(self, data, count):
        self.data = data
        self.count = count

class _FakeSelectBuilder:
    def __init__(self, result):
        self._result = result

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def execute(self):
        return self._result


class _FakeSupabase:
    def __init__(self, result):
        self._result = result

    def table(self, table_name):
        return _FakeSelectBuilder(self._result)


class _FakeAniListResponse:
    def __init__(self, status_code=404, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

def test_ood_user(monkeypatch):
    stale_timestamp = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    fake_db = _FakeSupabase(
        FakeResult(
            data=[{"username": "Andyroid17", "last_updated": stale_timestamp}],
            count=1,
        )
    )

    monkeypatch.setattr(routes, "supabase", fake_db)
    monkeypatch.setattr(
        routes.requests,
        "post",
        lambda *args, **kwargs: _FakeAniListResponse(status_code=404),
    )

    response = routes.import_anilist_user("Andyroid17", force=False)

    async def collect_chunks():
        chunks = []
        async for chunk in response.body_iterator:
            text = chunk.decode() if isinstance(chunk, bytes) else chunk
            chunks.append(json.loads(text.strip()))
        return chunks

    events = asyncio.run(collect_chunks())
    steps = [event.get("step") for event in events if "step" in event]

    assert "supabase_check" in steps
    print("\n [PASS] Completed 'supabase_check' step for existing user.")

    assert "anilist_fetch" in steps
    print(f" [PASS] Stale user ({stale_timestamp}) triggered 'anilist_fetch' step.")
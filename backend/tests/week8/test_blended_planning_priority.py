from fastapi.testclient import TestClient
import routes

client = TestClient(routes.app, raise_server_exceptions=False)

class FakeResult:
    def __init__(self, data):
        self.data = data

class FakeQuery:
    def __init__(self, data):
        self.data = data

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def in_(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def range(self, *args, **kwargs):
        return self

    def execute(self):
        return FakeResult(self.data)

class FakeSupabase:
    def __init__(self, tables):
        self.tables = tables

    def table(self, name):
        return FakeQuery(self.tables.get(name, []))
    
def make_anime_record(anime_id: int, title: str, popularity: int = 1000):
    return {
        "id": anime_id,
        "anilist_id": anime_id,
        "title": title,
        "popularity": popularity,
        "cover": None,
        "anime_genres": [],
        "anime_tags": [],
        "anime_studios": [],
        "anime_directors": [],
        "anilist_recommendations": [],
    }

def test_blended_planning_priority(monkeypatch):
    users_rows = [
        {"user_id": 1, "username": "Dante", "last_updated": "2026-11-24T00:00:00Z", "pfp": None},
        {"user_id": 2, "username": "Roland", "last_updated": "2026-11-24T00:00:00Z", "pfp": None},
    ]

    users_anime_rows = [
        {"user_id": 1, "anime_id": 101, "list_status": "PLANNING", "score": 0, "anime": make_anime_record(101, "Shared Show")},
        {"user_id": 2, "anime_id": 101, "list_status": "PLANNING", "score": 0, "anime": make_anime_record(101, "Shared Show")},
        {"user_id": 1, "anime_id": 202, "list_status": "PLANNING", "score": 0, "anime": make_anime_record(202, "Dante Only Show")},
    ]

    fake_db = FakeSupabase({
        "users": users_rows,
        "users_anime": users_anime_rows,
    })

    def fake_desirability(anime, *_args, **_kwargs):
        score = 80.0 if anime["id"] == 101 else 90.0
        return {"total_score": score}

    monkeypatch.setattr(routes, "supabase", fake_db)
    monkeypatch.setattr(routes.calculations, "compute_composite_affinities", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(routes.calculations, "calculate_desirability", fake_desirability)

    res = client.get("/api/blended-recommendations", params={"usernames": "Dante,Roland"})

    assert res.status_code == 200
    ranked = res.json()["planning_anime"]

    assert [item["id"] for item in ranked] == [101, 202]
    assert ranked[0]["desirability"]["overlap_count"] == 2
    assert ranked[0]["desirability"]["total_score"] == 96.0
    assert ranked[1]["desirability"]["overlap_count"] == 1
    assert ranked[1]["desirability"]["total_score"] == 90.0

    print(f"\n Anime 1 overlap: {ranked[0]["desirability"]["overlap_count"]}, algorithm score: {ranked[0]["desirability"]["total_score"]}")
    print(f" Anime 2 overlap: {ranked[1]["desirability"]["overlap_count"]}, algorithm score: {ranked[1]["desirability"]["total_score"]}")
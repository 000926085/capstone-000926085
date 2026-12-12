import pytest
from fastapi.testclient import TestClient
from routes import app 

client = TestClient(app, raise_server_exceptions=False)

def test_login_session_identifiers():
    credentials = {"username": "roland", "password": "password"}

    res1 = client.post("/api/login", json=credentials)
    assert res1.status_code == 200
    data1 = res1.json()
    token1 = data1.get("access_token") or data1.get("token")
    assert token1 is not None, "Expected a session token in login response"
    print(f"\n [PASS] Token1 is not None: {token1}")

    res2 = client.post("/api/login", json=credentials)
    assert res2.status_code == 200
    data2 = res2.json()
    token2 = data2.get("access_token") or data2.get("token")
    assert token2 is not None, "Expected a session token on second login"
    print(f" [PASS] Token2 is not None: {token2}")

    assert token1 != token2, "Expected a new session identifier to be generated on each login"
    print(f" [PASS] Token1 != Token2")
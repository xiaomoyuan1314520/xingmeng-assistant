"""周公解梦接口自动化测试"""

import pytest

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
API_KEY_URL = "/api/auth/api-key"
INTERPRET_URL = "/api/dream/interpret"

MOCK_REPORT = {
    "focus": "事业",
    "title": "事业角度解读",
    "content": "测试梦境核心寓意",
    "advice": ["建议1", "建议2", "建议3", "建议4"],
    "verdict": "好梦",
}


@pytest.fixture(autouse=True)
def mock_ai(monkeypatch):
    monkeypatch.setattr("app.routers.dream.chat_json", lambda messages, api_key=None: MOCK_REPORT)


def _register_and_login(client, username="dream_user", with_key=True):
    client.post(REGISTER_URL, json={
        "username": username, "password": "abc123", "password_confirm": "abc123",
        "email": f"{username}@example.com",
    })
    token = client.post(LOGIN_URL, json={"username": username, "password": "abc123"}).json()["data"]["token"]
    if with_key:
        client.put(API_KEY_URL, json={"api_key": "sk-test"}, headers={"Authorization": f"Bearer {token}"})
    return token


def _payload(**overrides):
    data = {
        "dream_content": "我梦见自己在星空下不停地奔跑，周围都是闪烁的星星",
        "dream_time": "昨晚",
        "gender": "男",
        "age_group": "26-35",
        "occupation": "设计师",
        "mood": "压力大",
        "focus": "事业",
    }
    data.update(overrides)
    return data


def test_interpret_success(client):
    token = _register_and_login(client)
    resp = client.post(INTERPRET_URL, json=_payload(), headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["verdict"] == "好梦"
    assert body["data"]["title"].startswith("梦见")
    assert body["data"]["content"]["content"] == "测试梦境核心寓意"


def test_interpret_unauthorized(client):
    resp = client.post(INTERPRET_URL, json=_payload())
    assert resp.json()["code"] == 401


def test_interpret_dream_too_short(client):
    token = _register_and_login(client, username="dream_short")
    resp = client.post(INTERPRET_URL, json=_payload(dream_content="太短"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_interpret_dream_too_long(client):
    token = _register_and_login(client, username="dream_long")
    resp = client.post(INTERPRET_URL, json=_payload(dream_content="梦" * 501), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_interpret_invalid_gender(client):
    token = _register_and_login(client, username="dream_gender")
    resp = client.post(INTERPRET_URL, json=_payload(gender="其他"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_interpret_invalid_age_group(client):
    token = _register_and_login(client, username="dream_age")
    resp = client.post(INTERPRET_URL, json=_payload(age_group="99+"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_interpret_verdict_fallback(client, monkeypatch):
    token = _register_and_login(client, username="dream_verdict")
    bad_report = dict(MOCK_REPORT, verdict="非法评价")
    monkeypatch.setattr("app.routers.dream.chat_json", lambda messages, api_key=None: bad_report)
    resp = client.post(INTERPRET_URL, json=_payload(), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 0
    assert resp.json()["data"]["verdict"] == "普通"


def test_interpret_no_api_key(client):
    token = _register_and_login(client, username="dream_nokey", with_key=False)
    resp = client.post(INTERPRET_URL, json=_payload(), headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 400
    assert body["message"] == "请先设置你的 DeepSeek API key"

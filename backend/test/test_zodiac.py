"""星座分析接口自动化测试"""

import pytest

from app.services.zodiac_calc import get_zodiac_sign

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
API_KEY_URL = "/api/auth/api-key"
ANALYZE_URL = "/api/zodiac/analyze"

MOCK_REPORT = {
    "focus": "性格",
    "title": "性格特点分析",
    "content": "测试性格特点",
    "tags": ["标签A", "标签B", "标签C"],
    "lucky_color": "蓝色",
    "lucky_number": "7",
    "advice": ["建议1", "建议2", "建议3"],
}


@pytest.fixture(autouse=True)
def mock_ai(monkeypatch):
    # 测试不依赖真实 DeepSeek API
    monkeypatch.setattr("app.routers.zodiac.chat_json", lambda messages, api_key=None: MOCK_REPORT)


def _register_and_login(client, username="zodiac_user", with_key=True):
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
        "birth_date": "1995-04-01",
        "birth_hour": 8,
        "birth_place": "北京",
        "gender": "女",
        "emotion_status": "单身",
        "occupation": "学生",
        "focus": "性格",
    }
    data.update(overrides)
    return data


# ===== 星座推算（纯函数） =====
def test_zodiac_sign_boundaries():
    assert get_zodiac_sign(3, 21) == "白羊座"
    assert get_zodiac_sign(4, 19) == "白羊座"
    assert get_zodiac_sign(4, 20) == "金牛座"
    assert get_zodiac_sign(3, 20) == "双鱼座"
    assert get_zodiac_sign(12, 22) == "摩羯座"
    assert get_zodiac_sign(1, 19) == "摩羯座"
    assert get_zodiac_sign(1, 20) == "水瓶座"
    assert get_zodiac_sign(10, 24) == "天蝎座"
    assert get_zodiac_sign(10, 23) == "天秤座"
    assert get_zodiac_sign(6, 22) == "巨蟹座"
    assert get_zodiac_sign(6, 21) == "双子座"


# ===== 分析接口 =====
def test_analyze_success(client):
    token = _register_and_login(client)
    resp = client.post(ANALYZE_URL, json=_payload(), headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["zodiac_sign"] == "白羊座"
    assert body["data"]["title"] == "白羊座分析"
    assert body["data"]["content"]["content"] == "测试性格特点"


def test_analyze_unauthorized(client):
    resp = client.post(ANALYZE_URL, json=_payload())
    assert resp.json()["code"] == 401


def test_analyze_invalid_date_format(client):
    token = _register_and_login(client, username="zodiac_date")
    resp = client.post(ANALYZE_URL, json=_payload(birth_date="bad-date"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_analyze_invalid_year(client):
    token = _register_and_login(client, username="zodiac_year")
    resp = client.post(ANALYZE_URL, json=_payload(birth_date="1800-04-01"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_analyze_invalid_gender(client):
    token = _register_and_login(client, username="zodiac_gender")
    resp = client.post(ANALYZE_URL, json=_payload(gender="其他"), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400


def test_analyze_birth_hour_none(client):
    token = _register_and_login(client, username="zodiac_none")
    resp = client.post(ANALYZE_URL, json=_payload(birth_hour=None), headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 0


def test_analyze_no_api_key(client):
    token = _register_and_login(client, username="zodiac_nokey", with_key=False)
    resp = client.post(ANALYZE_URL, json=_payload(), headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 400
    assert body["message"] == "请先设置你的 DeepSeek API key"

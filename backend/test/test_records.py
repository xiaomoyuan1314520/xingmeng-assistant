"""历史记录接口自动化测试"""

from app.database import SessionLocal
from app.models import ConstellationRecord, DreamRecord

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
RECORDS_URL = "/api/records"


def _register_and_login(client, username="rec_user"):
    client.post(REGISTER_URL, json={
        "username": username, "password": "abc123", "password_confirm": "abc123",
        "email": f"{username}@example.com",
    })
    login = client.post(LOGIN_URL, json={"username": username, "password": "abc123"}).json()
    return login["data"]["token"], login["data"]["user"]["id"]


def _insert_star(user_id):
    db = SessionLocal()
    try:
        rec = ConstellationRecord(
            user_id=user_id, birth_date="1995-04-01", birth_hour=8, birth_place="北京",
            gender="女", emotion_status="单身", occupation="学生", focus="性格",
            zodiac_sign="白羊座", title="白羊座分析", summary="星座摘要",
            content='{"personality":"测试性格"}',
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec.id
    finally:
        db.close()


def _insert_dream(user_id):
    db = SessionLocal()
    try:
        rec = DreamRecord(
            user_id=user_id, dream_content="梦见自己在星空下奔跑", dream_time="昨晚",
            gender="男", age_group="26-35", occupation="设计师", mood="压力大", focus="事业",
            verdict="好梦", title="梦见自己在星空下奔跑", summary="解梦摘要",
            content='{"core_meaning":"测试寓意"}',
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec.id
    finally:
        db.close()


def test_list_empty(client):
    token, _ = _register_and_login(client)
    resp = client.get(RECORDS_URL, headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["total"] == 0
    assert body["data"]["items"] == []


def test_list_records(client):
    token, user_id = _register_and_login(client)
    _insert_star(user_id)
    _insert_dream(user_id)
    resp = client.get(RECORDS_URL, headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["total"] == 2
    types = {item["type"] for item in body["data"]["items"]}
    assert types == {"constellation", "dream"}


def test_list_type_filter(client):
    token, user_id = _register_and_login(client)
    _insert_star(user_id)
    _insert_dream(user_id)
    resp = client.get(RECORDS_URL + "?type=constellation", headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["data"]["total"] == 1
    assert body["data"]["items"][0]["type"] == "constellation"


def test_list_pagination(client):
    token, user_id = _register_and_login(client)
    for _ in range(3):
        _insert_star(user_id)
    resp = client.get(RECORDS_URL + "?page=1&size=2", headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["data"]["total"] == 3
    assert len(body["data"]["items"]) == 2


def test_get_detail_star(client):
    token, user_id = _register_and_login(client)
    rid = _insert_star(user_id)
    resp = client.get(f"{RECORDS_URL}/constellation/{rid}", headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["type"] == "constellation"
    assert body["data"]["zodiac_sign"] == "白羊座"
    assert body["data"]["content"]["personality"] == "测试性格"


def test_get_detail_dream(client):
    token, user_id = _register_and_login(client)
    rid = _insert_dream(user_id)
    resp = client.get(f"{RECORDS_URL}/dream/{rid}", headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["verdict"] == "好梦"


def test_get_detail_not_found(client):
    token, _ = _register_and_login(client)
    resp = client.get(f"{RECORDS_URL}/constellation/9999", headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 404


def test_get_detail_forbidden(client):
    token_a, user_a = _register_and_login(client, username="user_a")
    rid = _insert_star(user_a)
    token_b, _ = _register_and_login(client, username="user_b")
    resp = client.get(f"{RECORDS_URL}/constellation/{rid}", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.json()["code"] == 403


def test_delete_record(client):
    token, user_id = _register_and_login(client)
    rid = _insert_star(user_id)
    resp = client.delete(f"{RECORDS_URL}/constellation/{rid}", headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 0
    resp2 = client.get(f"{RECORDS_URL}/constellation/{rid}", headers={"Authorization": f"Bearer {token}"})
    assert resp2.json()["code"] == 404


def test_delete_forbidden(client):
    token_a, user_a = _register_and_login(client, username="del_a")
    rid = _insert_star(user_a)
    token_b, _ = _register_and_login(client, username="del_b")
    resp = client.delete(f"{RECORDS_URL}/constellation/{rid}", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.json()["code"] == 403

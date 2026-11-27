"""登录 / 注册接口自动化测试"""

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
ME_URL = "/api/auth/me"
API_KEY_URL = "/api/auth/api-key"


def _register(client, username="alice", password="abc123", email="alice@example.com", password_confirm=None):
    return client.post(REGISTER_URL, json={
        "username": username,
        "password": password,
        "password_confirm": password_confirm if password_confirm is not None else password,
        "email": email,
    })


# ===== 注册 =====
def test_register_success(client):
    resp = _register(client)
    body = resp.json()
    assert body["code"] == 0
    assert body["message"] == "注册成功"


def test_register_username_taken(client):
    _register(client, username="bob")
    resp = _register(client, username="bob", email="bob2@example.com")
    assert resp.json()["code"] == 409
    assert resp.json()["message"] == "用户名已存在"


def test_register_username_case_insensitive(client):
    _register(client, username="Carol")
    resp = _register(client, username="carol", email="carol2@example.com")
    assert resp.json()["code"] == 409


def test_register_email_taken(client):
    _register(client, username="dave", email="dave@example.com")
    resp = _register(client, username="dave2", email="dave@example.com")
    assert resp.json()["code"] == 409
    assert resp.json()["message"] == "邮箱已被注册"


def test_register_password_mismatch(client):
    resp = client.post(REGISTER_URL, json={
        "username": "eve", "password": "abc123", "password_confirm": "abc124", "email": "eve@example.com",
    })
    assert resp.json()["code"] == 400
    assert resp.json()["message"] == "密码不一致，请重新输入"


def test_register_invalid_username(client):
    resp = _register(client, username="ab")  # 少于 3 位
    assert resp.json()["code"] == 400


def test_register_invalid_password(client):
    resp = _register(client, password="123456")  # 纯数字，缺字母
    assert resp.json()["code"] == 400


def test_register_invalid_email(client):
    resp = _register(client, email="not-an-email")
    assert resp.json()["code"] == 400


# ===== 登录 =====
def test_login_success(client):
    _register(client, username="frank")
    resp = client.post(LOGIN_URL, json={"username": "frank", "password": "abc123"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["token"]
    assert body["data"]["user"]["username"] == "frank"


def test_login_wrong_password(client):
    _register(client, username="grace")
    resp = client.post(LOGIN_URL, json={"username": "grace", "password": "wrong1"})
    assert resp.json()["code"] == 401
    assert resp.json()["message"] == "用户名或密码错误"


def test_login_user_not_found(client):
    resp = client.post(LOGIN_URL, json={"username": "nobody", "password": "abc123"})
    assert resp.json()["code"] == 401


def test_login_empty(client):
    resp = client.post(LOGIN_URL, json={"username": "", "password": ""})
    assert resp.json()["code"] == 400


def test_login_lock(client):
    _register(client, username="lockuser")
    for _ in range(5):
        client.post(LOGIN_URL, json={"username": "lockuser", "password": "wrong1"})
    # 锁定后即使密码正确也返回 429
    resp = client.post(LOGIN_URL, json={"username": "lockuser", "password": "abc123"})
    assert resp.json()["code"] == 429


# ===== 当前用户 =====
def test_me_with_token(client):
    _register(client, username="henry")
    token = client.post(LOGIN_URL, json={"username": "henry", "password": "abc123"}).json()["data"]["token"]
    resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["username"] == "henry"


def test_me_without_token(client):
    resp = client.get(ME_URL)
    assert resp.json()["code"] == 401


# ===== API key =====
def test_set_and_get_api_key(client):
    _register(client, username="ikey")
    token = client.post(LOGIN_URL, json={"username": "ikey", "password": "abc123"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get(API_KEY_URL, headers=headers)
    assert resp.json()["data"]["has_key"] is False

    resp = client.put(API_KEY_URL, json={"api_key": "sk-abcdef1234567890"}, headers=headers)
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["masked"] == "sk-****7890"

    resp = client.get(API_KEY_URL, headers=headers)
    data = resp.json()["data"]
    assert data["has_key"] is True
    assert data["masked"] == "sk-****7890"
    assert "abcdef1234567890" not in str(data)


def test_set_api_key_empty(client):
    _register(client, username="ikey2")
    token = client.post(LOGIN_URL, json={"username": "ikey2", "password": "abc123"}).json()["data"]["token"]
    resp = client.put(API_KEY_URL, json={"api_key": "   "}, headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["code"] == 400

import re
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import LOGIN_LOCK_SECONDS, LOGIN_MAX_FAILURES
from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..response import CODE_BAD_REQUEST, CODE_CONFLICT, CODE_TOO_MANY, CODE_UNAUTHORIZED, fail, ok
from ..schemas import ApiKeyRequest, LoginRequest, RegisterRequest
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PASSWORD_RE = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).{6,20}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

# 内存登录失败锁定（MVP，重启重置）
_failures: dict[str, dict] = {}


@router.post("/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    username = req.username.strip()
    email = req.email.strip().lower()

    if not USERNAME_RE.fullmatch(username):
        return fail(CODE_BAD_REQUEST, "用户名需 3-20 位字母、数字或下划线")
    if not PASSWORD_RE.fullmatch(req.password):
        return fail(CODE_BAD_REQUEST, "密码 6-20 位，须同时包含字母和数字")
    if req.password_confirm != req.password:
        return fail(CODE_BAD_REQUEST, "密码不一致，请重新输入")
    if not EMAIL_RE.fullmatch(email):
        return fail(CODE_BAD_REQUEST, "邮箱格式不正确")

    username_lower = username.lower()
    if db.query(User).filter(User.username == username_lower).first():
        return fail(CODE_CONFLICT, "用户名已存在")
    if db.query(User).filter(User.email == email).first():
        return fail(CODE_CONFLICT, "邮箱已被注册")

    user = User(username=username_lower, password_hash=hash_password(req.password), email=email)
    db.add(user)
    db.commit()
    return ok("注册成功")


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    username = req.username.strip()
    password = req.password
    if not username or not password:
        return fail(CODE_BAD_REQUEST, "用户名或密码不能为空")

    username_lower = username.lower()
    rec = _failures.get(username_lower)
    if rec and rec.get("locked_until", 0) > time.time():
        return fail(CODE_TOO_MANY, "登录失败次数过多，请稍后再试")

    user = db.query(User).filter(User.username == username_lower).first()
    if user is None or not verify_password(password, user.password_hash):
        now = time.time()
        rec = _failures.setdefault(username_lower, {"count": 0, "locked_until": 0})
        rec["count"] += 1
        if rec["count"] >= LOGIN_MAX_FAILURES:
            rec["locked_until"] = now + LOGIN_LOCK_SECONDS
            rec["count"] = 0
            return fail(CODE_TOO_MANY, "登录失败次数过多，请稍后再试")
        return fail(CODE_UNAUTHORIZED, "用户名或密码错误")

    _failures.pop(username_lower, None)
    token = create_token(user.id, user.username)
    return ok("登录成功", {"token": token, "user": {"id": user.id, "username": user.username}})


@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    return ok("已退出登录")


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return ok(data={
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    })


def _mask_key(key: str) -> str:
    if len(key) <= 8:
        return "****"
    return f"{key[:3]}****{key[-4:]}"


@router.put("/api-key")
def set_api_key(req: ApiKeyRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    key = req.api_key.strip()
    if not key:
        return fail(CODE_BAD_REQUEST, "API key 不能为空")
    if len(key) > 255:
        return fail(CODE_BAD_REQUEST, "API key 过长")
    user.api_key = key
    db.commit()
    return ok("API key 已保存", {"masked": _mask_key(key)})


@router.get("/api-key")
def get_api_key(user: User = Depends(get_current_user)):
    if not user.api_key:
        return ok(data={"has_key": False, "masked": None})
    return ok(data={"has_key": True, "masked": _mask_key(user.api_key)})

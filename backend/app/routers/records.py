"""历史记录接口（列表 / 详情 / 删除）"""

import json

from fastapi import APIRouter, Depends
from sqlalchemy import func, literal, select, union_all
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ConstellationRecord, DreamRecord, User
from ..response import CODE_FORBIDDEN, CODE_NOT_FOUND, fail, ok

router = APIRouter(prefix="/api/records", tags=["records"])


def _build_queries(user_id: int):
    star = select(
        ConstellationRecord.id,
        literal("constellation").label("type"),
        ConstellationRecord.title,
        ConstellationRecord.summary,
        ConstellationRecord.created_at,
    ).where(ConstellationRecord.user_id == user_id)

    dream = select(
        DreamRecord.id,
        literal("dream").label("type"),
        DreamRecord.title,
        DreamRecord.summary,
        DreamRecord.created_at,
    ).where(DreamRecord.user_id == user_id)

    return star, dream


def _get_record(db: Session, type_: str, id_: int):
    if type_ == "constellation":
        return db.query(ConstellationRecord).filter(ConstellationRecord.id == id_).first()
    if type_ == "dream":
        return db.query(DreamRecord).filter(DreamRecord.id == id_).first()
    return None


@router.get("")
def list_records(
    page: int = 1,
    size: int = 10,
    type: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    page = max(page, 1)
    size = min(max(size, 1), 100)
    offset = (page - 1) * size

    star, dream = _build_queries(user.id)

    if type == "constellation":
        combined = star.subquery()
    elif type == "dream":
        combined = dream.subquery()
    else:
        combined = union_all(star, dream).subquery()

    total = db.execute(select(func.count()).select_from(combined)).scalar() or 0
    rows = db.execute(
        select(combined)
        .order_by(combined.c.created_at.desc())
        .limit(size)
        .offset(offset)
    ).all()

    items = [
        {
            "id": row.id,
            "type": row.type,
            "title": row.title,
            "summary": row.summary,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]
    return ok(data={"total": total, "page": page, "size": size, "items": items})


@router.get("/{type}/{id}")
def get_record(type: str, id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = _get_record(db, type, id)
    if record is None:
        return fail(CODE_NOT_FOUND, "记录不存在")
    if record.user_id != user.id:
        return fail(CODE_FORBIDDEN, "无权限访问该记录")

    try:
        content = json.loads(record.content) if record.content else {}
    except json.JSONDecodeError:
        content = {}

    data = {
        "id": record.id,
        "type": type,
        "title": record.title,
        "summary": record.summary,
        "content": content,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }
    if type == "constellation":
        data["zodiac_sign"] = record.zodiac_sign
    elif type == "dream":
        data["verdict"] = record.verdict
    return ok(data=data)


@router.delete("/{type}/{id}")
def delete_record(type: str, id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = _get_record(db, type, id)
    if record is None:
        return fail(CODE_NOT_FOUND, "记录不存在")
    if record.user_id != user.id:
        return fail(CODE_FORBIDDEN, "无权限删除该记录")

    db.delete(record)
    db.commit()
    return ok("删除成功")

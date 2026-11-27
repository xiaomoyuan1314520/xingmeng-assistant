"""星座分析接口"""

import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ConstellationRecord, User
from ..response import CODE_AI_ERROR, CODE_BAD_REQUEST, fail, ok
from ..schemas import ZodiacRequest
from ..services.ai import chat_json
from ..services.zodiac_calc import get_zodiac_sign

router = APIRouter(prefix="/api/zodiac", tags=["zodiac"])

GENDERS = ("男", "女")
EMOTIONS = ("单身", "恋爱", "已婚")

FOCUS_TITLES = {
    "性格": "性格特点分析",
    "事业": "事业运势分析",
    "感情": "感情运势分析",
    "健康": "健康运势分析",
}


def build_prompt(zodiac_sign, req: ZodiacRequest) -> str:
    birth_hour = "未知" if req.birth_hour is None else f"{req.birth_hour} 点"
    focus_title = FOCUS_TITLES.get(req.focus, f"{req.focus}分析")
    return f"""你是一位温暖、有趣、专业的星座分析专家。请根据用户的出生信息，只围绕用户选择的关注点生成分析。

用户信息：
- 星座类型：{zodiac_sign}
- 出生日期：{req.birth_date}
- 出生时间：{birth_hour}
- 出生地点：{req.birth_place}
- 性别：{req.gender}
- 情感状态：{req.emotion_status}
- 职业身份：{req.occupation}
- 关注点：{req.focus}

重要：用户只关注「{req.focus}」这一个方面，请只生成该方面的分析，不要生成性格、事业、感情、健康等其他方面的内容。

请严格按照以下 JSON 格式返回，不要输出任何其他内容或 Markdown 代码块：
{{
  "focus": "{req.focus}",
  "title": "{focus_title}",
  "content": "围绕「{req.focus}」的详细分析文本",
  "tags": ["关键词1", "关键词2", "关键词3"],
  "lucky_color": "幸运色",
  "lucky_number": "幸运数字",
  "advice": ["建议1", "建议2", "建议3"]
}}

要求：内容温暖、有趣、专业，紧扣「{req.focus}」主题，避免空泛套话。"""


@router.post("/analyze")
def analyze(req: ZodiacRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        year, month, day = (int(x) for x in req.birth_date.split("-"))
    except (ValueError, AttributeError):
        return fail(CODE_BAD_REQUEST, "出生日期格式不正确，应为 YYYY-MM-DD")
    if not (1940 <= year <= 2020):
        return fail(CODE_BAD_REQUEST, "出生年份需在 1940-2020 之间")
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return fail(CODE_BAD_REQUEST, "出生日期格式不正确")

    if req.birth_hour is not None and not (0 <= req.birth_hour <= 23):
        return fail(CODE_BAD_REQUEST, "出生时间需在 0-23 点之间")

    if not req.birth_place.strip():
        return fail(CODE_BAD_REQUEST, "出生地点不能为空")
    if req.gender not in GENDERS:
        return fail(CODE_BAD_REQUEST, "性别需为男或女")
    if req.emotion_status not in EMOTIONS:
        return fail(CODE_BAD_REQUEST, "情感状态需为单身、恋爱或已婚")
    if not req.occupation.strip():
        return fail(CODE_BAD_REQUEST, "职业身份不能为空")
    if not req.focus.strip():
        return fail(CODE_BAD_REQUEST, "关注点不能为空")

    zodiac_sign = get_zodiac_sign(month, day)

    if not user.api_key:
        return fail(CODE_BAD_REQUEST, "请先设置你的 DeepSeek API key")

    try:
        content = chat_json([
            {"role": "system", "content": "你是星梦智能助手的星座分析专家。"},
            {"role": "user", "content": build_prompt(zodiac_sign, req)},
        ], api_key=user.api_key)
    except Exception as exc:  # noqa: BLE001
        print(f"[zodiac] AI 调用失败: {exc}")
        return fail(CODE_AI_ERROR, "AI 服务异常，请稍后重试")

    content.setdefault("focus", req.focus)
    content.setdefault("title", FOCUS_TITLES.get(req.focus, f"{req.focus}分析"))

    core_text = content.get("content", "")
    summary = core_text[:80] if core_text else ""
    title = f"{zodiac_sign}分析"

    record = ConstellationRecord(
        user_id=user.id,
        birth_date=req.birth_date,
        birth_hour=req.birth_hour,
        birth_place=req.birth_place.strip(),
        gender=req.gender,
        emotion_status=req.emotion_status,
        occupation=req.occupation.strip(),
        focus=req.focus.strip(),
        zodiac_sign=zodiac_sign,
        title=title,
        summary=summary,
        content=json.dumps(content, ensure_ascii=False),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return ok(data={
        "id": record.id,
        "zodiac_sign": zodiac_sign,
        "title": title,
        "summary": summary,
        "content": content,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    })

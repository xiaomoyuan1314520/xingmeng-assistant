"""周公解梦接口"""

import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import DreamRecord, User
from ..response import CODE_AI_ERROR, CODE_BAD_REQUEST, fail, ok
from ..schemas import DreamRequest
from ..services.ai import chat_json

router = APIRouter(prefix="/api/dream", tags=["dream"])

GENDERS = ("男", "女")
AGE_GROUPS = ("18岁以下", "18-25", "26-35", "36-45", "46-55", "55+")
VERDICTS = ("好梦", "普通", "需要注意")

FOCUS_TITLES = {
    "性格": "性格角度解读",
    "事业": "事业角度解读",
    "感情": "感情角度解读",
    "健康": "健康角度解读",
}


def build_prompt(req: DreamRequest) -> str:
    focus_title = FOCUS_TITLES.get(req.focus, f"{req.focus}角度解读")
    return f"""你是一位温暖、共情、智慧的周公解梦专家。请根据用户的梦境信息，只围绕用户选择的关注点进行解读。

用户信息：
- 梦境内容：{req.dream_content}
- 做梦时间：{req.dream_time}
- 性别：{req.gender}
- 年龄：{req.age_group}
- 职业：{req.occupation}
- 近期状态：{req.mood}
- 关注点：{req.focus}

重要：用户只关注「{req.focus}」这一个角度，请只从该角度解读，不要从事业、感情、健康等其他角度解读。

请严格按照以下 JSON 格式返回，不要输出任何其他内容或 Markdown 代码块：
{{
  "focus": "{req.focus}",
  "title": "{focus_title}",
  "content": "围绕「{req.focus}」的详细解读文本",
  "advice": ["建议1", "建议2", "建议3"],
  "verdict": "好梦"
}}

要求：
1. "verdict" 只能从「好梦 / 普通 / 需要注意」三选一。
2. 内容温暖、共情、智慧，紧扣「{req.focus}」角度，避免空泛套话。"""


@router.post("/interpret")
def interpret(req: DreamRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dream = req.dream_content.strip()
    if not dream:
        return fail(CODE_BAD_REQUEST, "梦境内容不能为空")
    if not (10 <= len(dream) <= 500):
        return fail(CODE_BAD_REQUEST, "梦境内容需 10-500 个字符")
    if not req.dream_time.strip():
        return fail(CODE_BAD_REQUEST, "做梦时间不能为空")
    if req.gender not in GENDERS:
        return fail(CODE_BAD_REQUEST, "性别需为男或女")
    if req.age_group not in AGE_GROUPS:
        return fail(CODE_BAD_REQUEST, "年龄段不正确")
    if not req.occupation.strip():
        return fail(CODE_BAD_REQUEST, "职业不能为空")
    if not req.mood.strip():
        return fail(CODE_BAD_REQUEST, "近期状态不能为空")
    if not req.focus.strip():
        return fail(CODE_BAD_REQUEST, "关注点不能为空")

    if not user.api_key:
        return fail(CODE_BAD_REQUEST, "请先设置你的 DeepSeek API key")

    try:
        content = chat_json([
            {"role": "system", "content": "你是星梦智能助手的周公解梦专家。"},
            {"role": "user", "content": build_prompt(req)},
        ], api_key=user.api_key)
    except Exception as exc:  # noqa: BLE001
        print(f"[dream] AI 调用失败: {exc}")
        return fail(CODE_AI_ERROR, "AI 服务异常，请稍后重试")

    verdict = content.get("verdict", "普通")
    if verdict not in VERDICTS:
        verdict = "普通"
        content["verdict"] = verdict
    content.setdefault("focus", req.focus)
    content.setdefault("title", FOCUS_TITLES.get(req.focus, f"{req.focus}角度解读"))

    core_text = content.get("content", "")
    summary = core_text[:80] if core_text else ""
    title = "梦见" + dream[:10]

    record = DreamRecord(
        user_id=user.id,
        dream_content=dream,
        dream_time=req.dream_time.strip(),
        gender=req.gender,
        age_group=req.age_group,
        occupation=req.occupation.strip(),
        mood=req.mood.strip(),
        focus=req.focus.strip(),
        verdict=verdict,
        title=title,
        summary=summary,
        content=json.dumps(content, ensure_ascii=False),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return ok(data={
        "id": record.id,
        "verdict": verdict,
        "title": title,
        "summary": summary,
        "content": content,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    })

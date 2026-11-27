"""DeepSeek API 调用封装（OpenAI 兼容接口）"""

import json

import httpx

from ..config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL


def chat_json(messages: list[dict], temperature: float = 0.7, api_key: str | None = None) -> dict:
    """调用 DeepSeek 并要求返回 JSON 对象。失败时抛异常由上层处理。"""
    key = api_key or DEEPSEEK_API_KEY
    url = f"{DEEPSEEK_BASE_URL}/chat/completions"
    resp = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        json={
            "model": DEEPSEEK_MODEL,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return json.loads(content)

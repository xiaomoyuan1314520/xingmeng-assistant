from typing import Any

# 错误码
CODE_OK = 0
CODE_BAD_REQUEST = 400
CODE_UNAUTHORIZED = 401
CODE_FORBIDDEN = 403
CODE_NOT_FOUND = 404
CODE_CONFLICT = 409
CODE_TOO_MANY = 429
CODE_SERVER_ERROR = 500
CODE_AI_ERROR = 502


def ok(message: str = "success", data: Any = None) -> dict:
    return {"code": CODE_OK, "message": message, "data": data}


def fail(code: int, message: str, data: Any = None) -> dict:
    return {"code": code, "message": message, "data": data}

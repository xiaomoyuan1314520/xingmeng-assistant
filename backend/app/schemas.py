from pydantic import BaseModel


class RegisterRequest(BaseModel):
    username: str
    password: str
    password_confirm: str
    email: str


class LoginRequest(BaseModel):
    username: str
    password: str


class ApiKeyRequest(BaseModel):
    api_key: str


class ZodiacRequest(BaseModel):
    birth_date: str
    birth_hour: int | None = None
    birth_place: str
    gender: str
    emotion_status: str
    occupation: str
    focus: str


class DreamRequest(BaseModel):
    dream_content: str
    dream_time: str
    gender: str
    age_group: str
    occupation: str
    mood: str
    focus: str

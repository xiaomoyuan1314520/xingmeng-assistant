import os

from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "xingmeng-dev-secret-key-change-in-prod")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./star_dream.db")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 天

# 登录失败锁定
LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_SECONDS = 30

# DeepSeek AI
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(20), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    api_key = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow)


class ConstellationRecord(Base):
    __tablename__ = "constellation_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    birth_date = Column(String(10), nullable=False)
    birth_hour = Column(Integer, nullable=True)
    birth_place = Column(String(100), nullable=False)
    gender = Column(String(10), nullable=False)
    emotion_status = Column(String(20), nullable=False)
    occupation = Column(String(100), nullable=False)
    focus = Column(String(200), nullable=False)
    zodiac_sign = Column(String(20), nullable=False)
    title = Column(String(100), nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class DreamRecord(Base):
    __tablename__ = "dream_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    dream_content = Column(Text, nullable=False)
    dream_time = Column(String(50), nullable=False)
    gender = Column(String(10), nullable=False)
    age_group = Column(String(20), nullable=False)
    occupation = Column(String(100), nullable=False)
    mood = Column(String(200), nullable=False)
    focus = Column(String(200), nullable=False)
    verdict = Column(String(20), nullable=False)
    title = Column(String(100), nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)

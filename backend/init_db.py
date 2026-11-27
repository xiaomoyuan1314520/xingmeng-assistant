"""初始化数据库并预置测试账号 admin / 123456"""

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.security import hash_password

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    user = db.query(models.User).filter(models.User.username == "admin").first()
    if user is None:
        db.add(models.User(
            username="admin",
            password_hash=hash_password("123456"),
            email="admin@test.com",
        ))
        db.commit()
        print("已创建测试账号：admin / 123456")
    else:
        print("admin 账号已存在，跳过创建")
finally:
    db.close()

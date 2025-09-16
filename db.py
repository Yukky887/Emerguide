import datetime
from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine, Column, Integer, BigInteger, String, TIMESTAMP
from sqlalchemy.orm import declarative_base, sessionmaker
from config import DB_URL

Base = declarative_base()
engine = create_engine(DB_URL)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    tg_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String, nullable=True)
    sub_expire = Column(TIMESTAMP, nullable=False)
    pay_code = Column(String, unique=True, nullable=False)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_expiring_users(days: int):
    session = SessionLocal()
    now = datetime.datetime.utcnow()
    target = now + datetime.timedelta(days=days)
    users = session.query(User).filter(User.sub_expire <= target).all()
    result = [
        {
            "tg_id": u.tg_id,
            "username": u.username,
            "pay_code": u.pay_code,
        }
        for u in users
    ]
    session.close()
    return result

def add_user(tg_id: int, username: str | None):
    session = SessionLocal()
    try:
        user = session.query(User).filter_by(tg_id=tg_id).first()
        if user:
            return user, False  # уже существует

        pay_code = f"@{username}" if username else f"TG{tg_id}"

        new_user = User(
            tg_id=tg_id,
            username=username,
            sub_expire=datetime.datetime.utcnow() + datetime.timedelta(days=1),
            pay_code=pay_code
        )
        session.add(new_user)
        session.commit()
        return new_user, True
    except IntegrityError:
        session.rollback()
        return None, False
    finally:
        session.close()

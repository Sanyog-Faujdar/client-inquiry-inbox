import os

from collections.abc import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()
DATABASE_URL = os.environ.get("DATABASE_URL")

engine = create_engine(DATABASE_URL, pool_pre_ping=True) if DATABASE_URL else None

#Session object creation common pool
SessionLocal = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=engine
)if engine else None

#Database session connection for every endpoint
def get_db() -> Generator[Session, None, None]:
    if SessionLocal is None:
        raise RuntimeError("DATABASE_URL is not configured")
    db = SessionLocal()
    try :
        yield db
    finally:
        db.close()

class Base(DeclarativeBase):
    pass

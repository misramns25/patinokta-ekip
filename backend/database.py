import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/patikap")
# Render ve benzerleri "postgres://" ya da "postgresql://" verir; psycopg 3 sürücüsünü belirtelim
for _on in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_on):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_on):]

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

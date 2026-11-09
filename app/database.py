import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./lytech.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
_engine_args = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, **_engine_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_database():
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name != "sqlite":
        return

    migrations = {
        "conversas": {
            "status": "VARCHAR(30) NOT NULL DEFAULT 'bot'",
            "external_user_id": "VARCHAR(150)",
            "assigned_agent": "VARCHAR(100)",
            "last_user_message": "DATETIME",
        },
        "mensagens": {
            "external_message_id": "VARCHAR(200)",
        },
    }
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table, columns in migrations.items():
            if not inspector.has_table(table):
                continue
            existing = {item["name"] for item in inspector.get_columns(table)}
            for column, declaration in columns.items():
                if column not in existing:
                    connection.execute(text(f'ALTER TABLE "{table}" ADD COLUMN "{column}" {declaration}'))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


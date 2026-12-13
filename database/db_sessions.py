"""Инициализация SQLAlchemy Engine, Base и фабрики сессий для SQLite."""

from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


def create_db_engine(db_path: Path) -> Engine:
    """Создаёт SQLAlchemy Engine для указанного файла SQLite и включает FK."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}", echo=False)

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker:
    """Возвращает фабрику ORM-сессий, привязанную к переданному engine."""
    return sessionmaker(bind=engine, expire_on_commit=False)

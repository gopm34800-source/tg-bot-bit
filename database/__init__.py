"""Пакет работы с базой данных через SQLAlchemy 2.x ORM."""

from .db_sessions import Base, create_db_engine, create_session_factory
from .models import Inquiry, User
from .repository import (
    get_stats,
    get_user_history,
    init_db,
    log_inquiry,
    save_feedback,
)

__all__ = [
    "Base",
    "User",
    "Inquiry",
    "create_db_engine",
    "create_session_factory",
    "init_db",
    "log_inquiry",
    "save_feedback",
    "get_stats",
    "get_user_history",
]

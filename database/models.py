"""ORM-модели базы данных: пользователи (User) и обращения (Inquiry)."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .db_sessions import Base


class User(Base):
    """Пользователь Telegram, обратившийся к боту."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(64), nullable=True)
    full_name = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    inquiries = relationship(
        "Inquiry",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} tg={self.telegram_id} @{self.username}>"


class Inquiry(Base):
    """Зафиксированный вопрос пользователя, тема ответа и оценка полезности."""

    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    chat_type = Column(String(16), default="private", nullable=False)
    question_text = Column(Text, nullable=False)
    matched_topic = Column(String(64), nullable=False)
    is_helpful = Column(Boolean, nullable=True)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    user = relationship("User", back_populates="inquiries")

    def __repr__(self) -> str:
        return (
            f"<Inquiry id={self.id} topic={self.matched_topic} "
            f"helpful={self.is_helpful}>"
        )

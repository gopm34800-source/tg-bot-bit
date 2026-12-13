"""Репозиторий CRUD-операций и статистики через SQLAlchemy 2.x ORM."""

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import sessionmaker

from .db_sessions import Base
from .models import Inquiry, User


def init_db(engine: Engine) -> None:
    """Создаёт таблицы users и inquiries, если они ещё не созданы."""
    Base.metadata.create_all(engine)


def log_inquiry(
    session_factory: sessionmaker,
    telegram_id: int,
    username: str | None,
    full_name: str | None,
    chat_type: str,
    question_text: str,
    matched_topic: str,
) -> int:
    """Сохраняет (или обновляет) пользователя и записывает его обращение в БД."""
    with session_factory() as session:
        user = session.scalar(
            select(User).where(User.telegram_id == telegram_id)
        )
        if user is None:
            user = User(
                telegram_id=telegram_id,
                username=username,
                full_name=full_name,
            )
            session.add(user)
            session.flush()
        else:
            user.username = username or user.username
            user.full_name = full_name or user.full_name

        inquiry = Inquiry(
            user_id=user.id,
            chat_type=chat_type,
            question_text=question_text,
            matched_topic=matched_topic,
        )
        session.add(inquiry)
        session.commit()
        return inquiry.id


def save_feedback(
    session_factory: sessionmaker,
    inquiry_id: int,
    is_helpful: bool,
) -> bool:
    """Сохраняет оценку полезности ответа (True/False) по ID обращения."""
    with session_factory() as session:
        inquiry = session.get(Inquiry, inquiry_id)
        if inquiry is None:
            return False
        inquiry.is_helpful = is_helpful
        session.commit()
        return True


def get_stats(session_factory: sessionmaker) -> dict:
    """Возвращает агрегированную статистику обращений и оценок из БД."""
    with session_factory() as session:
        total_users = session.scalar(select(func.count(User.id))) or 0
        total_inquiries = session.scalar(select(func.count(Inquiry.id))) or 0
        matched_inquiries = (
            session.scalar(
                select(func.count(Inquiry.id)).where(
                    Inquiry.matched_topic != "fallback"
                )
            )
            or 0
        )
        helpful_count = (
            session.scalar(
                select(func.count(Inquiry.id)).where(
                    Inquiry.is_helpful.is_(True)
                )
            )
            or 0
        )
        unhelpful_count = (
            session.scalar(
                select(func.count(Inquiry.id)).where(
                    Inquiry.is_helpful.is_(False)
                )
            )
            or 0
        )
        top_rows = session.execute(
            select(Inquiry.matched_topic, func.count(Inquiry.id).label("cnt"))
            .where(Inquiry.matched_topic != "fallback")
            .group_by(Inquiry.matched_topic)
            .order_by(func.count(Inquiry.id).desc())
            .limit(3)
        ).all()

    return {
        "total_users": total_users,
        "total_inquiries": total_inquiries,
        "matched_inquiries": matched_inquiries,
        "helpful_count": helpful_count,
        "unhelpful_count": unhelpful_count,
        "top_topics": [(row[0], row[1]) for row in top_rows],
    }


def get_user_history(
    session_factory: sessionmaker,
    telegram_id: int,
    limit: int = 5,
) -> list[Inquiry]:
    """Возвращает последние вопросы конкретного пользователя."""
    with session_factory() as session:
        stmt = (
            select(Inquiry)
            .join(User, Inquiry.user_id == User.id)
            .where(User.telegram_id == telegram_id)
            .order_by(Inquiry.created_at.desc(), Inquiry.id.desc())
            .limit(limit)
        )
        return list(session.scalars(stmt).all())

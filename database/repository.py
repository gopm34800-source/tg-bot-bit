from sqlalchemy import func, select

from .db_sessions import Base
from .models import Inquiry, User


def init_db(engine):
    # Создаём таблицы, если их ещё нет
    Base.metadata.create_all(engine)


def log_inquiry(
    session_factory,
    telegram_id,
    username,
    full_name,
    chat_type,
    question_text,
    matched_topic,
):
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
            if username:
                user.username = username
            if full_name:
                user.full_name = full_name

        inquiry = Inquiry(
            user_id=user.id,
            chat_type=chat_type,
            question_text=question_text,
            matched_topic=matched_topic,
        )
        session.add(inquiry)
        session.commit()
        return inquiry.id


def save_feedback(session_factory, inquiry_id, is_helpful):
    with session_factory() as session:
        inquiry = session.get(Inquiry, inquiry_id)
        if inquiry is None:
            return False
        inquiry.is_helpful = is_helpful
        session.commit()
        return True


def get_stats(session_factory):
    with session_factory() as session:
        total_users = session.scalar(select(func.count(User.id))) or 0
        total_inquiries = session.scalar(select(func.count(Inquiry.id))) or 0

        matched_q = select(func.count(Inquiry.id)).where(
            Inquiry.matched_topic != "fallback"
        )
        matched_inquiries = session.scalar(matched_q) or 0

        helpful_q = select(func.count(Inquiry.id)).where(
            Inquiry.is_helpful.is_(True)
        )
        helpful_count = session.scalar(helpful_q) or 0

        unhelpful_q = select(func.count(Inquiry.id)).where(
            Inquiry.is_helpful.is_(False)
        )
        unhelpful_count = session.scalar(unhelpful_q) or 0

        top_q = (
            select(Inquiry.matched_topic, func.count(Inquiry.id).label("cnt"))
            .where(Inquiry.matched_topic != "fallback")
            .group_by(Inquiry.matched_topic)
            .order_by(func.count(Inquiry.id).desc())
            .limit(3)
        )
        top_rows = session.execute(top_q).all()

    return {
        "total_users": total_users,
        "total_inquiries": total_inquiries,
        "matched_inquiries": matched_inquiries,
        "helpful_count": helpful_count,
        "unhelpful_count": unhelpful_count,
        "top_topics": [(row[0], row[1]) for row in top_rows],
    }


def get_user_history(session_factory, telegram_id, limit=5):
    with session_factory() as session:
        query = (
            select(Inquiry)
            .join(User, Inquiry.user_id == User.id)
            .where(User.telegram_id == telegram_id)
            .order_by(Inquiry.created_at.desc(), Inquiry.id.desc())
            .limit(limit)
        )
        return list(session.scalars(query).all())

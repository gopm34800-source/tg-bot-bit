"""Работа с базой данных SQLite для учёта обращений к боту."""

from datetime import datetime
from pathlib import Path
import sqlite3


def init_db(db_path: Path) -> None:
    """Создаёт папку и таблицу логов обращений, если они ещё не существуют."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS inquiries_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                question_text TEXT NOT NULL,
                matched_topic TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def log_inquiry(
    db_path: Path,
    user_id: int,
    username: str | None,
    question_text: str,
    matched_topic: str,
) -> None:
    """Сохраняет вопрос пользователя и найденную тему в SQLite."""
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO inquiries_log (
                user_id, username, question_text, matched_topic, created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, username or "", question_text, matched_topic, now_str),
        )
        connection.commit()
    finally:
        connection.close()


def get_stats(db_path: Path) -> tuple[int, int]:
    """Возвращает общее число вопросов и число ответов, найденных по Положению."""
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM inquiries_log")
        total = cursor.fetchone()[0]
        cursor.execute(
            "SELECT COUNT(*) FROM inquiries_log WHERE matched_topic != ?",
            ("fallback",),
        )
        matched = cursor.fetchone()[0]
        return total, matched
    finally:
        connection.close()

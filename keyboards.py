"""Построение Inline- и Reply-клавиатур бота (сдержанное оформление)."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def build_answer_keyboard(
    rules_url: str,
    vk_url: str,
    feedback_form_url: str,
    inquiry_id: int | None = None,
    rated: bool = False,
) -> InlineKeyboardMarkup:
    """Создаёт аккуратные Inline-кнопки под ответом: оценка, ссылки, погода, отзыв."""
    builder = InlineKeyboardBuilder()

    if inquiry_id is not None and not rated:
        builder.row(
            InlineKeyboardButton(
                text="Полезно (+)",
                callback_data=f"fb:{inquiry_id}:1",
            ),
            InlineKeyboardButton(
                text="Не помогло (-)",
                callback_data=f"fb:{inquiry_id}:0",
            ),
        )

    builder.row(
        InlineKeyboardButton(text="Положение на сайте", url=rules_url),
        InlineKeyboardButton(text="Группа ВК", url=vk_url),
    )

    action_row = [
        InlineKeyboardButton(
            text="Погода в Ангасолке",
            callback_data="weather_now",
        )
    ]
    if feedback_form_url:
        action_row.append(
            InlineKeyboardButton(text="Оставить отзыв", url=feedback_form_url)
        )
    builder.row(*action_row)
    return builder.as_markup()


def build_group_welcome_keyboard(
    bot_username: str,
    rules_url: str,
) -> InlineKeyboardMarkup:
    """Кнопки в приветственном сообщении для нового участника группового чата."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="Задать вопрос боту",
            url=f"https://t.me/{bot_username}",
        ),
        InlineKeyboardButton(text="Положение 2027", url=rules_url),
    )
    return builder.as_markup()


def build_quick_menu_keyboard() -> ReplyKeyboardMarkup:
    """Опциональное компактное Reply-меню по команде /menu (можно скрыть)."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="Погода в Ангасолке"),
        KeyboardButton(text="Что взять с собой"),
    )
    builder.row(
        KeyboardButton(text="Положение"),
        KeyboardButton(text="Статистика"),
    )
    builder.row(KeyboardButton(text="Скрыть меню"))
    return builder.as_markup(resize_keyboard=True)

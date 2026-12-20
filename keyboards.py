from aiogram.types import InlineKeyboardButton, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


# Inline-кнопки под ответом: оценка полезности, ссылки, погода и форма отзыва
def build_answer_keyboard(
    rules_url,
    vk_url,
    feedback_form_url,
    inquiry_id=None,
    rated=False,
):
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

    bottom_row = [
        InlineKeyboardButton(
            text="Погода в Ангасолке",
            callback_data="weather_now",
        )
    ]
    if feedback_form_url:
        bottom_row.append(
            InlineKeyboardButton(text="Оставить отзыв", url=feedback_form_url)
        )
    builder.row(*bottom_row)
    return builder.as_markup()


# Кнопки в приветствии для нового участника в групповом чате
def build_group_welcome_keyboard(bot_username, rules_url):
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="Задать вопрос боту",
            url=f"https://t.me/{bot_username}",
        ),
        InlineKeyboardButton(text="Положение 2027", url=rules_url),
    )
    return builder.as_markup()


# Обычная Reply-клавиатура, открывается только по команде /menu
def build_quick_menu_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="Погода в Ангасолке"),
        KeyboardButton(text="Что взять с собой"),
    )
    builder.row(
        KeyboardButton(text="Положение"),
        KeyboardButton(text="Мои вопросы"),
    )
    builder.row(KeyboardButton(text="Скрыть меню"))
    return builder.as_markup(resize_keyboard=True)

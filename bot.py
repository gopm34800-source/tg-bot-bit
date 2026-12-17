"""Telegram-бот поддержки участников зимнего забега BAIKAL ICE TRAIL 2027."""

import asyncio
import logging

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, LinkPreviewOptions

from config import (
    BOT_TOKEN,
    BOT_USERNAME,
    DB_PATH,
    FEEDBACK_FORM_URL,
    KNOWLEDGE_BASE_PATH,
    ORG_EMAIL,
    ORG_PHONE,
    REGULATION_FILE_PATH,
    REGULATION_URL,
    RULES_URL,
)
from database import (
    create_db_engine,
    create_session_factory,
    get_stats,
    get_user_history,
    init_db,
    log_inquiry,
    save_feedback,
)
from keyboards import (
    build_answer_keyboard,
    build_group_welcome_keyboard,
    build_quick_menu_keyboard,
)
from qa_engine import RegulationQA, is_weather_query, strip_bot_mention
from weather_api import fetch_race_weather

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

qa = RegulationQA(
    kb_path=KNOWLEDGE_BASE_PATH,
    rules_url=RULES_URL,
    regulation_url=REGULATION_URL,
    org_phone=ORG_PHONE,
    org_email=ORG_EMAIL,
)

engine = create_db_engine(DB_PATH)
SessionFactory = create_session_factory(engine)

dp = Dispatcher()
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)


def _get_user_meta(user: types.User | None) -> tuple[int, str | None, str | None]:
    """Извлекает (telegram_id, username, full_name) из объекта пользователя."""
    if user is None:
        return 0, None, None
    return user.id, user.username, user.full_name


@dp.message(F.new_chat_members)
async def handle_new_group_members(message: types.Message) -> None:
    """Приветствует новых участников в группе и сообщает о боте-помощнике."""
    if not message.new_chat_members:
        return

    names = [
        member.first_name or "участник"
        for member in message.new_chat_members
        if not member.is_bot
    ]
    if not names:
        return

    greeting_names = ", ".join(names)
    welcome_text = (
        f"Добро пожаловать, {greeting_names}!\n\n"
        f"В этой группе работает бот-помощник @{BOT_USERNAME} по зимнему "
        "забегу «BAIKAL ICE TRAIL 2027». Напишите ему в личные сообщения "
        "любой вопрос обычным текстом — он сразу ответит по Положению "
        "(электрички, медсправка, снаряжение, слоты) и подскажет погоду "
        "в Старой Ангасолке."
    )
    keyboard = build_group_welcome_keyboard(BOT_USERNAME, RULES_URL)
    await message.answer(
        welcome_text,
        reply_markup=keyboard,
        link_preview_options=NO_PREVIEW,
    )


@dp.message(Command("start"))
async def cmd_start(message: types.Message) -> None:
    """Приветствует участника и объясняет формат живого общения."""
    welcome_text = (
        "Привет! Я бот-помощник зимнего забега «BAIKAL ICE TRAIL 2027» "
        "(26–28 февраля 2027, п. Старая Ангасолка).\n\n"
        "Напишите свой вопрос обычным сообщением в чат, например:\n"
        "• Что взять с собой?\n"
        "• Во сколько электричка из Иркутска?\n"
        "• Нужна ли медицинская справка и копия?\n"
        "• Сколько стоит участие и как вернуть взнос?\n"
        "• Какая погода в Ангасолке?\n\n"
        "В каждом ответе я пришлю информацию по сути, пункт Положения "
        "и ссылки на официальный сайт и группу ВК.\n\n"
        "Команды: /weather — погода, /polozhenie — файл Положения, "
        "/menu — быстрые кнопки, /history — ваши вопросы, /help — справка."
    )
    await message.answer(
        welcome_text,
        reply_markup=types.ReplyKeyboardRemove(),
        link_preview_options=NO_PREVIEW,
    )


@dp.message(Command("menu"))
async def cmd_menu(message: types.Message) -> None:
    """Показывает компактную Reply-клавиатуру по запросу пользователя."""
    await message.answer(
        "Быстрое меню включено. Вы также можете писать любые вопросы "
        "обычным текстом или нажать «Скрыть меню».",
        reply_markup=build_quick_menu_keyboard(),
    )


@dp.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    """Выводит краткую справку и контакты организаторов."""
    help_text = (
        "Напишите любой вопрос по забегу «BAIKAL ICE TRAIL 2027» обычным "
        "текстом — я найду ответ в Положении или проверю погоду.\n\n"
        "Команды:\n"
        "/start — описание работы бота\n"
        "/weather — актуальная погода в Старой Ангасолке (Open-Meteo)\n"
        "/polozhenie — скачать полный текст Положения 2027\n"
        "/menu — показать быстрые кнопки\n"
        "/history — последние 5 ваших вопросов\n"
        "/stats — статистика бота из базы данных\n\n"
        f"Официальное положение: {RULES_URL}\n"
        f"Группа ВК: {REGULATION_URL}\n"
        f"Контакты оргкомитета: {ORG_PHONE}, {ORG_EMAIL}"
    )
    await message.answer(help_text, link_preview_options=NO_PREVIEW)


@dp.message(Command("polozhenie"))
async def cmd_polozhenie(message: types.Message) -> None:
    """Отправляет полный файл Положения 2027 в чат."""
    document = FSInputFile(REGULATION_FILE_PATH, filename="Polozhenie_BIT_2027.txt")
    caption = (
        "Полный текст Положения «BAIKAL ICE TRAIL 2027».\n"
        f"Официальное положение: {RULES_URL}\n"
        f"Группа ВК: {REGULATION_URL}"
    )
    await message.answer_document(document=document, caption=caption)


@dp.message(Command("weather"))
async def cmd_weather(message: types.Message) -> None:
    """Запрашивает погоду в Старой Ангасолке через стороннее Open-Meteo API."""
    weather_text = await fetch_race_weather()
    tg_id, username, full_name = _get_user_meta(message.from_user)
    inquiry_id = log_inquiry(
        SessionFactory,
        tg_id,
        username,
        full_name,
        message.chat.type,
        message.text or "/weather",
        "weather_api",
    )
    reply_markup = build_answer_keyboard(
        RULES_URL, REGULATION_URL, FEEDBACK_FORM_URL, inquiry_id=inquiry_id
    )
    await message.answer(
        weather_text,
        reply_markup=reply_markup,
        link_preview_options=NO_PREVIEW,
    )


@dp.message(Command("history"))
async def cmd_history(message: types.Message) -> None:
    """Показывает последние 5 вопросов текущего пользователя из БД."""
    tg_id, _, _ = _get_user_meta(message.from_user)
    rows = get_user_history(SessionFactory, tg_id, limit=5)
    if not rows:
        await message.answer("История пуста — вы ещё не задавали вопросов.")
        return

    lines = ["Ваши последние вопросы:"]
    for idx, item in enumerate(rows, start=1):
        ts_str = item.created_at.strftime("%d.%m %H:%M")
        rating = ""
        if item.is_helpful is True:
            rating = " [полезно]"
        elif item.is_helpful is False:
            rating = " [не помогло]"
        lines.append(f"{idx}. ({ts_str}) {item.question_text[:70]}{rating}")

    await message.answer("\n".join(lines))


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message) -> None:
    """Показывает статистику обращений и оценок из базы данных SQLAlchemy."""
    stats = get_stats(SessionFactory)
    lines = [
        "Статистика бота (SQLAlchemy ORM):",
        f"• Пользователей в БД: {stats['total_users']}",
        f"• Всего обращений: {stats['total_inquiries']}",
        f"• Автоматически отвечено: {stats['matched_inquiries']}",
        f"• Оценки ответов: полезно — {stats['helpful_count']}, "
        f"не помогло — {stats['unhelpful_count']}",
    ]
    if stats["top_topics"]:
        lines.append("\nПопулярные темы:")
        for topic, cnt in stats["top_topics"]:
            lines.append(f"• {topic}: {cnt}")
    await message.answer("\n".join(lines))


@dp.callback_query(F.data == "weather_now")
async def cb_weather_now(callback: types.CallbackQuery) -> None:
    """Обрабатывает нажатие Inline-кнопки «Погода в Ангасолке»."""
    await callback.answer("Загружаю погоду...")
    weather_text = await fetch_race_weather()
    tg_id, username, full_name = _get_user_meta(callback.from_user)
    chat_type = callback.message.chat.type if callback.message else "private"
    inquiry_id = log_inquiry(
        SessionFactory,
        tg_id,
        username,
        full_name,
        chat_type,
        "[кнопка] Погода в Ангасолке",
        "weather_api",
    )
    reply_markup = build_answer_keyboard(
        RULES_URL, REGULATION_URL, FEEDBACK_FORM_URL, inquiry_id=inquiry_id
    )
    if callback.message:
        await callback.message.answer(
            weather_text,
            reply_markup=reply_markup,
            link_preview_options=NO_PREVIEW,
        )


@dp.callback_query(F.data.startswith("fb:"))
async def cb_feedback(callback: types.CallbackQuery) -> None:
    """Сохраняет оценку полезности ответа (Полезно / Не помогло) в SQLAlchemy."""
    parts = (callback.data or "").split(":")
    if len(parts) != 3:
        await callback.answer()
        return

    try:
        inquiry_id = int(parts[1])
        is_helpful = parts[2] == "1"
    except ValueError:
        await callback.answer()
        return

    save_feedback(SessionFactory, inquiry_id, is_helpful)
    if callback.message:
        updated_kb = build_answer_keyboard(
            RULES_URL, REGULATION_URL, FEEDBACK_FORM_URL, rated=True
        )
        try:
            await callback.message.edit_reply_markup(reply_markup=updated_kb)
        except Exception:
            pass

    note = "Спасибо за оценку!" if is_helpful else (
        "Спасибо! Попробуйте уточнить вопрос или напишите отзыв по кнопке."
    )
    await callback.answer(note)


@dp.message(F.text == "Скрыть меню")
async def handle_hide_menu(message: types.Message) -> None:
    """Скрывает Reply-клавиатуру, возвращая чистый текстовый режим."""
    await message.answer(
        "Меню скрыто. Просто пишите вопросы текстом в чат.",
        reply_markup=types.ReplyKeyboardRemove(),
    )


@dp.message(F.text == "Положение")
async def handle_menu_polozhenie(message: types.Message) -> None:
    """Обрабатывает кнопку «Положение» из Reply-меню."""
    await cmd_polozhenie(message)


@dp.message(F.text == "Статистика")
async def handle_menu_stats(message: types.Message) -> None:
    """Обрабатывает кнопку «Статистика» из Reply-меню."""
    await cmd_stats(message)


@dp.message()
async def handle_question(message: types.Message) -> None:
    """Обрабатывает живые вопросы в личке и обращения по @упоминанию в группах."""
    raw_text = message.text or message.caption or ""
    chat_type = message.chat.type

    # В групповом чате отвечаем только если бота явно упомянули или ответили ему
    if chat_type in {"group", "supergroup"}:
        if not raw_text:
            return
        mention_tag = f"@{BOT_USERNAME.lower()}"
        is_mentioned = mention_tag in raw_text.lower()
        is_reply_to_bot = bool(
            message.reply_to_message
            and message.reply_to_message.from_user
            and message.reply_to_message.from_user.is_bot
            and (message.reply_to_message.from_user.username or "").lower()
            == BOT_USERNAME.lower()
        )
        if not (is_mentioned or is_reply_to_bot):
            return
        raw_text = strip_bot_mention(raw_text, BOT_USERNAME)

    tg_id, username, full_name = _get_user_meta(message.from_user)

    if is_weather_query(raw_text):
        reply_text = await fetch_race_weather()
        topic_id = "weather_api"
    else:
        reply_text, topic_id = qa.get_answer(raw_text)

    inquiry_id = log_inquiry(
        SessionFactory,
        tg_id,
        username,
        full_name,
        chat_type,
        raw_text,
        topic_id,
    )
    reply_markup = build_answer_keyboard(
        RULES_URL, REGULATION_URL, FEEDBACK_FORM_URL, inquiry_id=inquiry_id
    )

    logging.info("Вопрос от %s [%s/%s]: %s", tg_id, chat_type, topic_id, raw_text)
    await message.answer(
        reply_text,
        reply_markup=reply_markup,
        link_preview_options=NO_PREVIEW,
    )


async def main() -> None:
    """Инициализирует ORM-таблицы и запускает опрос серверов Telegram."""
    if not BOT_TOKEN or BOT_TOKEN == "ВАШ_ТОКЕН_ОТ_BOTFATHER":
        raise RuntimeError(
            "Не задан BOT_TOKEN! Укажите токен от @BotFather в файле .env "
            "(скопируйте .env.example в .env и впишите BOT_TOKEN=...)."
        )

    init_db(engine)
    bot = Bot(token=BOT_TOKEN)
    logging.info("Бот BAIKAL ICE TRAIL 2027 запущен (режим polling)...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

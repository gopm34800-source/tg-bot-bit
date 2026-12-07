"""Telegram-бот поддержки участников зимнего забега BAIKAL ICE TRAIL 2027."""

import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, LinkPreviewOptions

from config import (
    BOT_TOKEN,
    DB_PATH,
    KNOWLEDGE_BASE_PATH,
    ORG_EMAIL,
    ORG_PHONE,
    REGULATION_FILE_PATH,
    REGULATION_URL,
    RULES_URL,
)
from db import get_stats, init_db, log_inquiry
from qa_engine import RegulationQA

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

dp = Dispatcher()
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)


@dp.message(Command("start"))
async def cmd_start(message: types.Message) -> None:
    """Приветствует участника и объясняет формат живого общения без кнопок."""
    welcome_text = (
        "Привет! Я бот-помощник зимнего забега «BAIKAL ICE TRAIL 2027» "
        "(26–28 февраля 2027, п. Старая Ангасолка).\n\n"
        "Просто напишите свой вопрос обычным сообщением в чат, например:\n"
        "• Что взять с собой?\n"
        "• Во сколько электричка из Иркутска?\n"
        "• Нужна ли медицинская справка и копия?\n"
        "• Сколько стоит участие и как вернуть взнос?\n\n"
        "В каждом ответе я пришлю информацию по сути, пункт Положения "
        "и ссылки на официальное положение и группу ВК для проверки актуальности.\n\n"
        "Дополнительные команды: /help — справка, /polozhenie — файл Положения."
    )
    await message.answer(
        welcome_text,
        reply_markup=types.ReplyKeyboardRemove(),
        link_preview_options=NO_PREVIEW,
    )


@dp.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    """Выводит краткую справку и контакты организаторов."""
    help_text = (
        "Напишите любой вопрос по забегу «BAIKAL ICE TRAIL 2027» обычным "
        "текстом — я найду ответ в Положении.\n\n"
        "Команды:\n"
        "/start — описание работы бота\n"
        "/polozhenie — скачать полный текст Положения 2027\n"
        "/stats — статистика обработанных вопросов\n\n"
        f"Официальное положение: {RULES_URL}\n"
        f"Группа ВК (новости и актуальность): {REGULATION_URL}\n"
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


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message) -> None:
    """Показывает количество обработанных обращений из базы SQLite."""
    total, matched = get_stats(DB_PATH)
    await message.answer(
        f"Всего получено вопросов: {total}\n"
        f"Найдено ответов по Положению: {matched}"
    )


@dp.message()
async def handle_question(message: types.Message) -> None:
    """Обрабатывает живой текстовый вопрос пользователя."""
    user_text = message.text or message.caption or ""
    reply_text, topic_id = qa.get_answer(user_text)

    user_id = message.from_user.id if message.from_user else 0
    username = message.from_user.username if message.from_user else None
    log_inquiry(DB_PATH, user_id, username, user_text, topic_id)

    logging.info("Вопрос от %s [%s]: %s", user_id, topic_id, user_text)
    await message.answer(reply_text, link_preview_options=NO_PREVIEW)


async def main() -> None:
    """Инициализирует базу данных и запускает опрос серверов Telegram."""
    if not BOT_TOKEN or BOT_TOKEN == "ВАШ_ТОКЕН_ОТ_BOTFATHER":
        raise RuntimeError(
            "Не задан BOT_TOKEN! Укажите токен от @BotFather в файле .env "
            "(скопируйте .env.example в .env и впишите BOT_TOKEN=...)."
        )

    init_db(DB_PATH)
    bot = Bot(token=BOT_TOKEN)
    logging.info("Бот BAIKAL ICE TRAIL 2027 запущен (режим polling)...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

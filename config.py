"""Конфигурация Telegram-бота BAIKAL ICE TRAIL 2027."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"


def _load_dotenv(env_path: Path) -> None:
    """Читает переменные вида KEY=VALUE из файла .env без внешних зависимостей."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Официальные ресурсы забега
RULES_URL = os.getenv("RULES_URL", "https://baikalicetrail.ru/rules2027")
REGULATION_URL = os.getenv("REGULATION_URL", "https://vk.com/baikal_ice_trail")
ORG_PHONE = "8 (914) 932-91-62"
ORG_EMAIL = "angtrl@yandex.ru"

KNOWLEDGE_BASE_PATH = BASE_DIR / "data" / "knowledge_base.json"
REGULATION_FILE_PATH = BASE_DIR / "data" / "polozhenie_2027.txt"
DB_PATH = BASE_DIR / "db" / "bot_logs.sqlite"

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"


# Читаем переменные из .env, если файл лежит рядом с ботом
def load_env(path):
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env(ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "baikal_ice_trail_bot").lstrip("@")
ADMIN_IDS = {
    int(item.strip())
    for item in os.getenv("ADMIN_IDS", "1465564068").split(",")
    if item.strip().isdigit()
}

# Ссылки на ресурсы забега и форму отзывов
RULES_URL = os.getenv("RULES_URL", "https://baikalicetrail.ru/rules2027")
REGULATION_URL = os.getenv("REGULATION_URL", "https://vk.com/baikal_ice_trail")
FEEDBACK_FORM_URL = os.getenv(
    "FEEDBACK_FORM_URL",
    "https://forms.gle/vwfc1Afgu8ftMKu66",
)
ORG_PHONE = "8 (914) 932-91-62"
ORG_EMAIL = "angtrl@yandex.ru"

# Координаты Старой Ангасолки (149 км КБЖД) для Open-Meteo
RACE_LATITUDE = 51.7375
RACE_LONGITUDE = 103.8225
RACE_LOCATION_NAME = "п. Старая Ангасолка (149-й км КБЖД, оз. Байкал)"
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

# Статику держим в resources/, т.к. /app/data на Bothost занят под БД
KNOWLEDGE_BASE_PATH = BASE_DIR / "resources" / "knowledge_base.json"
REGULATION_FILE_PATH = BASE_DIR / "resources" / "polozhenie_2027.txt"
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "db")))
DB_PATH = DATA_DIR / "bot_logs_orm.sqlite"

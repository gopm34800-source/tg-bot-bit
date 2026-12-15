"""Клиент стороннего Open-Meteo API для получения погоды в месте старта."""

import asyncio
from datetime import datetime

import aiohttp

from config import (
    RACE_LATITUDE,
    RACE_LOCATION_NAME,
    RACE_LONGITUDE,
    WEATHER_API_URL,
)

WMO_CODES_RU: dict[int, str] = {
    0: "ясно",
    1: "преимущественно ясно",
    2: "переменная облачность",
    3: "пасмурно",
    45: "туман",
    48: "изморозь",
    51: "слабая морось",
    53: "морось",
    55: "сильная морось",
    61: "слабый дождь",
    63: "дождь",
    65: "сильный дождь",
    71: "небольшой снег",
    73: "умеренный снег",
    75: "сильный снег",
    77: "снежные зёрна",
    80: "кратковременный дождь",
    85: "слабый снегопад",
    86: "сильный снегопад",
    95: "гроза",
}


def describe_wmo_code(code: int | None) -> str:
    """Переводит числовой код погоды WMO (Open-Meteo) в понятный текст."""
    if code is None:
        return "нет данных"
    return WMO_CODES_RU.get(int(code), f"код погоды {code}")


def build_gear_advice(temp_c: float, wind_ms: float) -> str:
    """Формирует краткий совет по экипировке на основе п. 7.2 Положения."""
    tips: list[str] = []
    if temp_c <= -15:
        tips.append("тёплое термобельё, плотный флис, ветровка, баф и тёплые перчатки")
    elif temp_c <= -5:
        tips.append("термобельё, флисовая кофта, ветровка, шапка и перчатки")
    else:
        tips.append("лёгкое термобельё и ветрозащитный верхний слой")

    if wind_ms >= 7:
        tips.append("на открытом льду ощутимый ветер — обязательна ветрозащита и баф")

    tips.append("шипованные или трейловые кроссовки + термоодеяло (п. 7.1–7.2)")
    return "; ".join(tips) + "."


def format_weather_report(data: dict) -> str:
    """Форматирует JSON-ответ Open-Meteo в читаемую сводку для участника."""
    current = data.get("current", {})
    daily = data.get("daily", {})

    temp = current.get("temperature_2m")
    feels = current.get("apparent_temperature")
    wind = current.get("wind_speed_10m")
    code = current.get("weather_code")

    lines = [
        f"Погода в точке старта: {RACE_LOCATION_NAME}",
        f"Сейчас: {temp:+.1f} °C (ощущается как {feels:+.1f} °C), "
        f"{describe_wmo_code(code)}, ветер {wind:.1f} м/с.",
    ]

    dates = daily.get("time", [])
    t_min_list = daily.get("temperature_2m_min", [])
    t_max_list = daily.get("temperature_2m_max", [])
    w_max_list = daily.get("wind_speed_10m_max", [])
    codes = daily.get("weather_code", [])

    if dates:
        lines.append("\nПрогноз на 3 дня:")
        for idx in range(min(3, len(dates))):
            try:
                day_label = datetime.strptime(dates[idx], "%Y-%m-%d").strftime(
                    "%d.%m"
                )
            except ValueError:
                day_label = dates[idx]
            lines.append(
                f"• {day_label}: от {t_min_list[idx]:+.0f} до "
                f"{t_max_list[idx]:+.0f} °C, {describe_wmo_code(codes[idx])}, "
                f"ветер до {w_max_list[idx]:.0f} м/с"
            )

    if isinstance(temp, (int, float)) and isinstance(wind, (int, float)):
        lines.append(f"\nРекомендация по экипировке: {build_gear_advice(temp, wind)}")

    lines.append("Источник данных: Open-Meteo API (обновляется в реальном времени).")
    return "\n".join(lines)


async def fetch_race_weather(timeout_sec: int = 8) -> str:
    """Делает асинхронный HTTP-запрос к Open-Meteo API и возвращает сводку."""
    params = {
        "latitude": RACE_LATITUDE,
        "longitude": RACE_LONGITUDE,
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "wind_speed_10m_max"
        ),
        "wind_speed_unit": "ms",
        "timezone": "Asia/Irkutsk",
        "forecast_days": 3,
    }
    timeout = aiohttp.ClientTimeout(total=timeout_sec)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(WEATHER_API_URL, params=params) as resp:
                resp.raise_for_status()
                payload = await resp.json()
        return format_weather_report(payload)
    except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, ValueError):
        return (
            f"Не удалось получить актуальную погоду в {RACE_LOCATION_NAME} — "
            "сервис Open-Meteo временно недоступен. Попробуйте повторить запрос "
            "через минуту."
        )

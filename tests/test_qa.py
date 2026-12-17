"""Автотесты поиска ответов, погодного API и SQLAlchemy ORM (unittest)."""

from pathlib import Path
import tempfile
import unittest

from config import KNOWLEDGE_BASE_PATH, ORG_EMAIL, ORG_PHONE, REGULATION_URL, RULES_URL
from database import (
    create_db_engine,
    create_session_factory,
    get_stats,
    get_user_history,
    init_db,
    log_inquiry,
    save_feedback,
)
from qa_engine import RegulationQA, is_weather_query, strip_bot_mention
from weather_api import build_gear_advice, describe_wmo_code, format_weather_report


class TestRegulationQA(unittest.TestCase):
    """Проверка корректности ответов, ссылок и распознавания погоды."""

    def setUp(self) -> None:
        self.qa = RegulationQA(
            kb_path=KNOWLEDGE_BASE_PATH,
            rules_url=RULES_URL,
            regulation_url=REGULATION_URL,
            org_phone=ORG_PHONE,
            org_email=ORG_EMAIL,
        )

    def test_reply_contains_rules_and_vk_links(self) -> None:
        reply, topic_id = self.qa.get_answer("Нужна ли медицинская справка?")
        self.assertEqual(topic_id, "medical_certificate")
        self.assertIn("ОРИГИНАЛ", reply)
        self.assertIn("КОПИЯ", reply)
        self.assertIn(RULES_URL, reply)
        self.assertIn(REGULATION_URL, reply)
        self.assertIn("Положение:", reply)

    def test_short_colloquial_and_basic_queries(self) -> None:
        for short_q in ("что взять", "что необходимо", "что иметь с собой", "список вещей"):
            reply, topic_id = self.qa.get_answer(short_q)
            self.assertEqual(topic_id, "what_to_bring_checklist")
            self.assertIn("термоодеяло", reply)

        self.assertEqual(self.qa.get_answer("где")[1], "place_dates")
        self.assertEqual(self.qa.get_answer("скок")[1], "registration_price_slots")
        self.assertEqual(self.qa.get_answer("А кому можно участвовать?")[1], "medical_certificate")
        self.assertEqual(self.qa.get_answer("что ты умеешь?")[1], "capabilities")

    def test_weather_query_detection_and_formatting(self) -> None:
        weather_samples = (
            "погода",
            "какая погода в ангасолке",
            "сильный ли мороз",
            "прогноз на 3 дня",
            "сколько градусов",
        )
        for q in weather_samples:
            self.assertTrue(is_weather_query(q), f"Должен распознать погоду: {q}")

        self.assertFalse(is_weather_query("отменят ли старт из-за сильного ветра?"))
        self.assertFalse(is_weather_query("нужна ли справка?"))
        self.assertEqual(
            strip_bot_mention("@baikal_ice_trail_bot какая погода?", "baikal_ice_trail_bot"),
            "какая погода?",
        )

        sample_payload = {
            "current": {
                "temperature_2m": -14.2,
                "apparent_temperature": -20.5,
                "weather_code": 71,
                "wind_speed_10m": 8.4,
            },
            "daily": {
                "time": ["2027-02-26", "2027-02-27", "2027-02-28"],
                "temperature_2m_min": [-21.0, -19.0, -17.0],
                "temperature_2m_max": [-10.0, -9.0, -8.0],
                "wind_speed_10m_max": [9.0, 6.0, 5.0],
                "weather_code": [71, 0, 2],
            },
        }
        report = format_weather_report(sample_payload)
        self.assertIn("-14.2 °C", report)
        self.assertIn("небольшой снег", report)
        self.assertIn("27.02", report)
        self.assertIn("Open-Meteo", report)
        self.assertEqual(describe_wmo_code(0), "ясно")
        self.assertIn("ветер", build_gear_advice(-18.0, 9.0))

    def test_sqlalchemy_orm_crud_and_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_file = Path(tmp_dir) / "test_orm.sqlite"
            engine = create_db_engine(db_file)
            try:
                init_db(engine)
                session_factory = create_session_factory(engine)

                inq1 = log_inquiry(
                    session_factory,
                    101,
                    "runner",
                    "Иван",
                    "private",
                    "Во сколько старт?",
                    "schedule_start_briefing",
                )
                inq2 = log_inquiry(
                    session_factory, 101, "runner", "Иван", "private", "погода", "weather_api"
                )
                log_inquiry(
                    session_factory, 102, None, "Анна", "group", "Ищу попутчика", "fallback"
                )

                self.assertTrue(save_feedback(session_factory, inq1, True))
                self.assertTrue(save_feedback(session_factory, inq2, False))

                stats = get_stats(session_factory)
                self.assertEqual(stats["total_users"], 2)
                self.assertEqual(stats["total_inquiries"], 3)
                self.assertEqual(stats["matched_inquiries"], 2)
                self.assertEqual(stats["helpful_count"], 1)
                self.assertEqual(stats["unhelpful_count"], 1)

                history = get_user_history(session_factory, 101, limit=5)
                self.assertEqual(len(history), 2)
                self.assertEqual(history[0].matched_topic, "weather_api")
            finally:
                engine.dispose()


if __name__ == "__main__":
    unittest.main()

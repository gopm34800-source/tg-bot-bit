"""Автотесты поиска ответов и логирования в SQLite (unittest)."""

from pathlib import Path
import tempfile
import unittest

from config import KNOWLEDGE_BASE_PATH, ORG_EMAIL, ORG_PHONE, REGULATION_URL, RULES_URL
from db import get_stats, init_db, log_inquiry
from qa_engine import RegulationQA


class TestRegulationQA(unittest.TestCase):
    """Проверка корректности ответов и обязательного формата ссылок."""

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
        self.assertIn("КОПИЮ", reply)
        self.assertIn(RULES_URL, reply)
        self.assertIn(REGULATION_URL, reply)
        self.assertNotIn("tilda.ws", reply)
        self.assertIn("Положение:", reply)

    def test_trains_and_gear_questions(self) -> None:
        _, topic1 = self.qa.get_answer("Во сколько электричка из Иркутска до Слюдянки?")
        self.assertEqual(topic1, "trains_to_start")

        _, topic2 = self.qa.get_answer("Обязательно ли брать термоодеяло и стаканчик?")
        self.assertEqual(topic2, "mandatory_gear")

        _, topic3 = self.qa.get_answer("Сколько стоит участие и однодневный слот?")
        self.assertEqual(topic3, "registration_price_slots")

        _, topic4 = self.qa.get_answer("Можно ли вернуть деньги при отказе?")
        self.assertEqual(topic4, "refund_policy")

    def test_short_colloquial_and_basic_queries(self) -> None:
        for short_q in ("что взять", "что необходимо", "что иметь с собой", "список вещей"):
            reply, topic_id = self.qa.get_answer(short_q)
            self.assertEqual(topic_id, "what_to_bring_checklist")
            self.assertIn("ОРИГИНАЛ", reply)
            self.assertIn("термоодеяло", reply)

        self.assertEqual(self.qa.get_answer("где")[1], "place_dates")
        self.assertEqual(self.qa.get_answer("скок")[1], "registration_price_slots")
        self.assertEqual(self.qa.get_answer("с женой можно")[1], "companions_family_pets")
        self.assertEqual(self.qa.get_answer("а с собакой можно?")[1], "companions_family_pets")
        self.assertEqual(self.qa.get_answer("что ты умеешь?")[1], "capabilities")
        self.assertEqual(self.qa.get_answer("как дела")[1], "smalltalk")
        self.assertEqual(self.qa.get_answer("пока")[1], "goodbye")
        self.assertEqual(
            self.qa.get_answer("до какого числа правки положения?")[1],
            "contacts_organizers",
        )
        self.assertEqual(
            self.qa.get_answer("А кому можно участвовать?")[1],
            "medical_certificate",
        )

    def test_non_standard_question_fallback(self) -> None:
        reply, topic_id = self.qa.get_answer("Я потерял очки на финише, никто не видел?")
        self.assertEqual(topic_id, "fallback")
        self.assertIn(RULES_URL, reply)
        self.assertIn(REGULATION_URL, reply)

        reply2, topic_id2 = self.qa.get_answer("Кто едет на такси из аэропорта завтра?")
        self.assertEqual(topic_id2, "fallback")
        self.assertIn(ORG_PHONE, reply2)

    def test_sqlite_logging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_file = Path(tmp_dir) / "test.sqlite"
            init_db(db_file)
            log_inquiry(db_file, 101, "runner", "Во сколько старт?", "schedule_start_briefing")
            log_inquiry(db_file, 102, None, "Ищу попутчика", "fallback")
            total, matched = get_stats(db_file)
            self.assertEqual(total, 2)
            self.assertEqual(matched, 1)


if __name__ == "__main__":
    unittest.main()

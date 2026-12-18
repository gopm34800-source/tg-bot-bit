import json
import re

# Частые слова-связки, которые не влияют на выбор темы
STOP_WORDS = {
    "и", "в", "во", "на", "по", "с", "со", "к", "ко", "о", "об", "от", "до",
    "из", "за", "у", "ли", "не", "ни", "а", "но", "или", "что", "как", "где",
    "кто", "мне", "мы", "вы", "я", "он", "она", "они", "это", "то", "же",
    "бы", "для", "при", "про", "без", "под", "над", "еще", "уже", "очень",
    "плиз", "пожалуйста", "подскажите", "скажите", "здравствуйте", "привет",
    "добрый", "день", "вечер", "утро", "вопрос", "организаторам", "спасибо",
    "заранее", "знать", "важно", "нужно", "можно", "будет", "есть",
}

# Личные и бытовые сообщения между участниками (не из Положения)
PERSONAL_MARKERS = (
    "потерял",
    "находил",
    "одолжит",
    "выручит",
    "забыл дом",
    "давайте объедин",
    "попутчик",
    "лишний слот",
    "продает слот",
    "куплю слот",
    "свободное спальное место",
)

WEATHER_PHRASES = (
    "какая погода",
    "прогноз погоды",
    "сколько градусов",
    "сильный ветер",
    "будет ли снег",
    "погода в ангасолке",
    "погода на байкале",
)

WEATHER_STEMS = (
    "погод",
    "прогноз",
    "градус",
    "мороз",
    "температур",
    "осадк",
    "метел",
    "снегопад",
    "ветер",
    "ветр",
)

GREETING_WORDS = {
    "привет", "здравствуйте", "здравствуй", "добрый день", "добрый вечер",
    "доброе утро", "начать", "помощь", "ку", "хай",
}

THANKS_WORDS = {
    "спасибо", "благодарю", "спасибо большое", "понял", "поняла", "ок", "супер",
}

GOODBYE_WORDS = {"пока", "до свидания", "удачи", "всего доброго"}

CAPABILITY_MARKERS = (
    "что ты умеешь",
    "что умеешь",
    "кто ты",
    "чем поможешь",
    "как пользоваться",
    "что спросить",
)


def normalize_text(text):
    cleaned = text.lower().replace("ё", "е")
    cleaned = re.sub(r"[^a-zа-я0-9:\s-]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_tokens(norm_text):
    tokens = norm_text.split()
    return [tok for tok in tokens if len(tok) >= 2 and tok not in STOP_WORDS]


def is_weather_query(raw_text):
    norm_text = normalize_text(raw_text)
    if not norm_text:
        return False
    # Вопросы про отмену старта из-за ветра/трещин относятся к п. 8.6 Положения
    if any(w in norm_text for w in ("отмен", "катаклизм", "трещин", "землетряс")):
        return False
    if any(phrase in norm_text for phrase in WEATHER_PHRASES):
        return True
    tokens = extract_tokens(norm_text)
    for tok in tokens:
        for stem in WEATHER_STEMS:
            if tok.startswith(stem):
                return True
    return False


def strip_bot_mention(raw_text, bot_username):
    if not raw_text:
        return ""
    pattern = re.compile(rf"@{re.escape(bot_username)}\b", re.IGNORECASE)
    return pattern.sub("", raw_text).strip()


class RegulationQA:
    def __init__(self, kb_path, rules_url, regulation_url, org_phone, org_email):
        self.kb_path = kb_path
        self.rules_url = rules_url
        self.regulation_url = regulation_url
        self.org_phone = org_phone
        self.org_email = org_email
        with kb_path.open("r", encoding="utf-8") as file:
            self.entries = json.load(file)

    def _score_entry(self, norm_text, tokens, entry):
        score = 0
        for phrase in entry.get("keywords", []):
            norm_phrase = normalize_text(phrase)
            if norm_phrase and norm_phrase in norm_text:
                score += 4

        for stem in entry.get("stems", []):
            norm_stem = normalize_text(stem)
            if any(tok.startswith(norm_stem) for tok in tokens):
                score += 2

        return score

    def format_reply(self, answer_text, section_ref):
        return (
            f"Ответ:\n{answer_text}\n\n"
            f"Положение: {section_ref} (полный файл — /polozhenie)\n"
            f"Официальное положение: {self.rules_url}\n"
            f"Проверить актуальность в группе ВК: {self.regulation_url}"
        )

    def get_answer(self, raw_text):
        norm_text = normalize_text(raw_text)
        tokens = extract_tokens(norm_text)

        if not norm_text:
            reply = self.format_reply(
                "Напишите ваш вопрос обычным текстом "
                "(например: «Что взять с собой?», «Какая нужна медсправка?», "
                "«Во сколько старт?» или «Какая погода?»).",
                "Общая информация Положения «BAIKAL ICE TRAIL 2027»",
            )
            return reply, "fallback"

        if norm_text in GREETING_WORDS:
            reply = self.format_reply(
                "Привет! Напишите любой вопрос по забегу «BAIKAL ICE TRAIL 2027» — "
                "например: «Что взять с собой?», «Сколько стоит слот?», "
                "«Погода в Ангасолке» или «Нужна ли медсправка?».",
                "Общая информация Положения «BAIKAL ICE TRAIL 2027»",
            )
            return reply, "greeting"

        if norm_text in THANKS_WORDS:
            reply = self.format_reply(
                "Рад помочь! Если появятся ещё вопросы по забегу — пишите в любое время.",
                "Общая информация Положения «BAIKAL ICE TRAIL 2027»",
            )
            return reply, "thanks"

        if norm_text in GOODBYE_WORDS:
            reply = self.format_reply(
                "До встречи на льду Байкала! Если появятся вопросы — просто напишите сюда.",
                "Общая информация Положения «BAIKAL ICE TRAIL 2027»",
            )
            return reply, "goodbye"

        if "как дела" in norm_text:
            reply = self.format_reply(
                "Отлично, готов к старту на Байкале! Напишите любой вопрос по забегу "
                "или спросите актуальную погоду в Старой Ангасолке.",
                "Общая информация Положения «BAIKAL ICE TRAIL 2027»",
            )
            return reply, "smalltalk"

        if any(m in norm_text for m in CAPABILITY_MARKERS):
            reply = self.format_reply(
                "Я отвечаю на вопросы по Положению «BAIKAL ICE TRAIL 2027»: "
                "даты и место, электрички и пересадки, тайминг дня, дистанции и лимит, "
                "медсправка и допуск 18+, стоимость и возврат, перерегистрация, "
                "обязательное снаряжение, пункты питания, запреты, правила на льду, "
                "а также показываю актуальную погоду в Старой Ангасолке (/weather).",
                "Все разделы Положения 1–12",
            )
            return reply, "capabilities"

        if norm_text in {"где", "куда", "когда"}:
            for entry in self.entries:
                if entry["id"] == "place_dates":
                    return (
                        self.format_reply(entry["answer"], entry["section"]),
                        "place_dates",
                    )

        if any(marker in norm_text for marker in PERSONAL_MARKERS):
            fallback_answer = (
                "Это индивидуальный или бытовой запрос между участниками "
                "(потерянные вещи, поиск попутчиков, личные договорённости) — "
                "он не регулируется Положением.\n"
                "Напишите в общий чат участников в группе ВК или свяжитесь "
                "с оргкомитетом напрямую:\n"
                f"• Телефон: {self.org_phone}\n"
                f"• Почта: {self.org_email}"
            )
            reply = self.format_reply(
                fallback_answer,
                "Преамбула и Раздел 2 «Организация забега», п. 2.3",
            )
            return reply, "fallback"

        # Ищем карточку с максимальным количеством совпадений
        best_entry = None
        best_score = 0

        for entry in self.entries:
            score = self._score_entry(norm_text, tokens, entry)
            if score > best_score:
                best_score = score
                best_entry = entry

        if best_entry is not None and best_score >= 2:
            reply = self.format_reply(
                best_entry["answer"], best_entry["section"]
            )
            return reply, best_entry["id"]

        fallback_answer = (
            "Не удалось однозначно распознать тему вопроса по Положению — "
            "попробуйте уточнить формулировку (например: «что взять с собой», "
            "«стоимость слота», «поезд из Иркутска», «медсправка», «погода») "
            "или свяжитесь с организаторами напрямую:\n"
            f"• Телефон: {self.org_phone}\n"
            f"• Почта: {self.org_email}"
        )
        reply = self.format_reply(
            fallback_answer,
            "Преамбула и Раздел 2 «Организация забега», п. 2.3",
        )
        return reply, "fallback"

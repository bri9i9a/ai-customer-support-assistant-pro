import re
from difflib import SequenceMatcher
from database import get_connection


LANGUAGE_HINTS = {
    "fr": ["bonjour", "merci", "batterie", "frein", "moteur", "huile", "chaine", "garantie", "pneu"],
    "es": ["hola", "gracias", "bateria", "frenos", "motor", "aceite", "cadena", "garantia", "luz"],
    "ar": ["سلام", "شكرا", "بطارية", "فرامل", "محرك", "زيت", "ضمان", "صيانة", "قطع"],
}


def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9\u0600-\u06FF\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_language(text):
    normalized = normalize(text)
    for lang, hints in LANGUAGE_HINTS.items():
        for hint in hints:
            if hint in normalized:
                return lang
    return "en"


def similarity(a, b):
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def calculate_score(user_text, faq):
    normalized_user = normalize(user_text)
    user_words = set(normalized_user.split())

    score = 0
    keywords = [k.strip().lower() for k in faq["keywords"].split(",") if k.strip()]

    for keyword in keywords:
        norm_keyword = normalize(keyword)
        if norm_keyword in normalized_user:
            score += 8

        keyword_words = set(norm_keyword.split())
        common = user_words.intersection(keyword_words)
        score += len(common) * 3

        # fuzzy match for spelling mistakes
        for user_word in user_words:
            for key_word in keyword_words:
                if len(user_word) > 4 and len(key_word) > 4:
                    if similarity(user_word, key_word) > 0.78:
                        score += 2

    question_score = similarity(user_text, faq["question"])
    score += int(question_score * 10)

    # answer terms can also help
    answer_words = set(normalize(faq["answer"]).split())
    score += min(5, len(user_words.intersection(answer_words)))

    return score


def add_language_note(response, lang):
    if lang == "fr":
        return response + "\n\nNote: Vous pouvez aussi poser votre question en français simple."
    if lang == "es":
        return response + "\n\nNota: También puedes hacer tu pregunta en español simple."
    if lang == "ar":
        return response + "\n\nملاحظة: يمكنك أيضًا طرح السؤال بالعربية بشكل بسيط."
    return response


def smart_fallback(user_message):
    text = normalize(user_message)

    if len(text.split()) <= 3:
        return (
            "Please give me more details so I can help better. For example: "
            "motorcycle model, part name, what happened, when it started, and any warning signs."
        )

    return (
        "I do not have an exact match yet, but based on your message this may need technical diagnosis. "
        "Please provide: motorcycle model, VIN/serial number, part involved, symptoms, photos/videos, "
        "and whether the issue happens while starting, braking, accelerating, or riding. "
        "You can ask about battery, brakes, engine overheating, oil, chain, headlights, tires, warranty, delivery, or spare parts."
    )


def get_support_response(user_message):
    conn = get_connection()
    faqs = conn.execute("SELECT * FROM faqs").fetchall()

    best_match = None
    best_score = 0
    second_best = None
    second_score = 0

    for faq in faqs:
        score = calculate_score(user_message, faq)

        if score > best_score:
            second_best = best_match
            second_score = best_score
            best_match = faq
            best_score = score
        elif score > second_score:
            second_best = faq
            second_score = score

    lang = detect_language(user_message)

    if best_match and best_score >= 8:
        confidence = min(96, 45 + best_score * 3)
        response = best_match["answer"]
        category = best_match["category"]

        if second_best and second_score >= 8 and second_best["category"] != category:
            response += f"\n\nThis issue may also be related to: {second_best['category']}. You may check that area too."

        response = add_language_note(response, lang)
    else:
        confidence = 30
        category = "General"
        response = add_language_note(smart_fallback(user_message), lang)

    conn.execute(
        """
        INSERT INTO conversations
        (user_message, assistant_response, matched_category, confidence)
        VALUES (?, ?, ?, ?)
        """,
        (user_message, response, category, confidence),
    )
    conn.commit()
    conn.close()

    return {
        "response": response,
        "category": category,
        "confidence": confidence,
    }

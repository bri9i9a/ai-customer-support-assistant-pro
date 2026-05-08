import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "support_assistant.db"
SEED_PATH = BASE_DIR / "data" / "faq_seed.json"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS faqs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            question TEXT NOT NULL,
            keywords TEXT NOT NULL,
            answer TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_message TEXT NOT NULL,
            assistant_response TEXT NOT NULL,
            matched_category TEXT,
            confidence INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    conn.commit()

    count = cur.execute("SELECT COUNT(*) AS count FROM faqs").fetchone()["count"]
    if count == 0 and SEED_PATH.exists():
        data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        for item in data:
            cur.execute(
                """
                INSERT INTO faqs (category, question, keywords, answer)
                VALUES (?, ?, ?, ?)
                """,
                (
                    item["category"],
                    item["question"],
                    ",".join(item["keywords"]),
                    item["answer"],
                ),
            )
        conn.commit()

    conn.close()

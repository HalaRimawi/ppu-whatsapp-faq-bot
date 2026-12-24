"""SQLite source of truth and Whoosh FAQ retrieval (Chapter 16, Section 4)."""
import json
import re
import sqlite3
from pathlib import Path
from whoosh import scoring
from whoosh.analysis import RegexTokenizer, LowercaseFilter
from whoosh.fields import Schema, TEXT, ID
from whoosh.filedb.filestore import RamStorage
from whoosh.qparser import QueryParser, OrGroup

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "data" / "faq.db"
FALLBACK = ("عذراً، لم أجد جواباً مناسباً لسؤالك.\n"
            "جرّب: كيف أقدم طلب التحاق؟ / هل يوجد ماجستير؟ / أين تقع الجامعة؟\n"
            "https://www.ppu.edu")
GREETING = ("أهلاً بك في مساعد جامعة بوليتكنك فلسطين (مشروع تعليمي).\n"
            "اسألني عن القبول، الرسوم، التخصصات، المنح أو الماجستير.")

STOP_WORDS = set("هل كم كيف ما ماذا اين متى من في على عن الى او و هو هي يوجد يمكن عند عندي لي لو ممكن بدي اريد الجامعة يا انا بدّي the a an is are do does how what where when can i to in and of for".split())


def normalize(value):
    value = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", value.lower())
    value = value.translate(str.maketrans("أإآٱىةؤئ", "اااايهوي"))
    return " ".join(re.findall(r"[\w]+", value))


def terms(value):
    return " ".join(word for word in normalize(value).split()
                    if word not in STOP_WORDS and len(word) > 1)


def init_db(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    seed = json.loads((BASE / "faqs.json").read_text(encoding="utf-8"))
    with sqlite3.connect(db_path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS faqs (
            id INTEGER PRIMARY KEY, question TEXT UNIQUE NOT NULL,
            answer TEXT NOT NULL, keywords TEXT NOT NULL
        )""")
        conn.executemany(
            """INSERT INTO faqs(question, answer, keywords) VALUES (?, ?, ?)
            ON CONFLICT(question) DO UPDATE SET answer=excluded.answer,
            keywords=excluded.keywords""",
            [(row["question"], row["answer"], row["keywords"]) for row in seed])
    return db_path


def get_faqs(db_path=DB_PATH):
    with sqlite3.connect(db_path) as conn:
        return conn.execute(
            "SELECT id, question, answer, keywords FROM faqs ORDER BY id"
        ).fetchall()


def build_faq_index(rows):
    analyzer = RegexTokenizer() | LowercaseFilter()
    schema = Schema(doc_id=ID(stored=True), question=TEXT(stored=True, analyzer=analyzer),
                    answer=TEXT(stored=True))
    index = RamStorage().create_index(schema)
    writer = index.writer()
    for row_id, question, answer, keywords in rows:
        writer.add_document(doc_id=str(row_id), question=terms(question + " " + keywords),
                            answer=answer)
    writer.commit()
    return index


def find_answer(question, index, threshold=1.0):
    query_text = terms(question)
    if not query_text:
        return None
    parser = QueryParser("question", index.schema, group=OrGroup)
    query = parser.parse(query_text)
    with index.searcher(weighting=scoring.BM25F()) as searcher:
        results = searcher.search(query, limit=1)
        if not results or results.score(0) < threshold:
            return None
        return results[0]["answer"]


def reply_to(question, index):
    if normalize(question) in {"مرحبا", "السلام عليكم", "اهلا", "اهلا وسهلا",
                               "hello", "hi", "start", "مساعده"}:
        return GREETING
    return find_answer(question, index) or FALLBACK


if __name__ == "__main__":
    init_db()
    for row_id, question, answer, _ in get_faqs():
        print(f"{row_id}. {question}\n   {answer}")

import sqlite3
import logging
from contextlib import closing
from config import DB_PATH

logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    query = """
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        client TEXT NOT NULL,
        category TEXT NOT NULL,
        rate REAL NOT NULL,
        payment_type TEXT NOT NULL,
        start_date TEXT NOT NULL,
        deadline TEXT NOT NULL,
        status TEXT NOT NULL,
        hours_worked REAL DEFAULT 0.0,
        total_amount REAL,
        paid INTEGER NOT NULL DEFAULT 0,
        paid_date TEXT
    );
    """
    execute_query(query)

def execute_query(query, params=(), fetch_all=False):
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            with closing(conn.cursor()) as cursor:
                cursor.execute(query, params)
                if fetch_all:
                    return [dict(row) for row in cursor.fetchall()]
                conn.commit()
                return cursor.lastrowid
    except sqlite3.Error as e:
        logging.error(f"Database error: {e} | Query: {query}")
        raise

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = Path(os.getenv("DB_PATH", "data/freelancelog.sqlite"))
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH

BACKUP_DIR = BASE_DIR / "backups"
EXPORT_DIR = BASE_DIR / "exports"
DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "₽")

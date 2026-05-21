from database import init_db
from services import backup_db
from cli import cli_main

if __name__ == "__main__":
    try:
        init_db()
        backup_db()
        cli_main()
    except KeyboardInterrupt:
        print("\nПриложение остановлено пользователем.")

import os
from datetime import datetime
from pathlib import Path
from config import DEFAULT_CURRENCY
from services import (
    create_project,
    get_projects,
    update_project,
    delete_project,
    mark_project_paid,
    create_client_filter,
    create_category_income_filter,
    create_status_filter,
    create_period_filter,
    filter_projects,
    get_analytics_summary,
    get_category_stats,
    get_monthly_income,
    get_current_month_forecast,
    backup_db,
    export_to_zip,
    import_from_zip,
)

def get_str(prompt_text, allow_empty=False):
    while True:
        val = input(prompt_text).strip()
        if not val and not allow_empty:
            print("Поле не может быть пустым.")
            continue
        return val

def get_float(prompt_text, min_val=0.0, allow_empty=False):
    while True:
        val = input(prompt_text).strip()
        if not val and allow_empty:
            return None
        try:
            f_val = float(val)
            if f_val < min_val:
                print(f"Число должно быть не меньше {min_val}.")
                continue
            return f_val
        except ValueError:
            print("Введите корректное число.")

def get_date(prompt_text, allow_empty=False):
    while True:
        val = input(prompt_text).strip()
        if not val and allow_empty:
            return None
        try:
            datetime.strptime(val, "%Y-%m-%d")
            return val
        except ValueError:
            print("Неверный формат даты. Используйте YYYY-MM-DD.")

def get_choice(prompt_text, choices, default=None):
    while True:
        choices_str = "/".join(choices)
        suffix = f" [{default}]" if default else ""
        val = input(f"{prompt_text} ({choices_str}){suffix}: ").strip()
        if not val and default:
            return default
        if val in choices:
            return val
        print(f"Выберите один из вариантов: {choices_str}")

def display_projects_table(projects):
    if not projects:
        print("\nСписок проектов пуст.")
        return
    
    header = (
        f"{'ID':<4} | {'Название':<25} | {'Клиент':<15} | "
        f"{'Категория':<15} | {'Сумма':<10} | {'Статус':<10} | {'Оплата':<6}"
    )
    print("\n" + header)
    print("-" * len(header))
    
    for p in projects:
        paid_mark = "Да" if p["paid"] else "Нет"
        amt = f"{p['total_amount'] or 0.0:,.2f}"
        title = p["title"][:25]
        client = p["client"][:15]
        cat = p["category"][:15]
        print(
            f"{p['id']:<4} | {title:<25} | {client:<15} | "
            f"{cat:<15} | {amt:<10} | {p['status']:<10} | {paid_mark:<6}"
        )

def view_projects_flow():
    try:
        projects = get_projects()
        if not projects:
            print("\nНет проектов для отображения.")
            return
        
        print("\n--- Фильтрация проектов ---")
        print("1. Показать все")
        print("2. Фильтр по клиенту")
        print("3. Фильтр по категории")
        print("4. Фильтр по статусу")
        print("5. Фильтр по периоду начала")
        choice = input("Выберите вариант: ").strip()
        
        filtered = projects
        if choice == "2":
            client = get_str("Введите имя клиента: ")
            filtered = filter_projects(projects, create_client_filter(client))
        elif choice == "3":
            category = get_str("Введите категорию: ")
            filtered = filter_projects(
                projects, create_category_income_filter(category)
            )
        elif choice == "4":
            status = get_choice(
                "Выберите статус",
                [
                    "в ожидании",
                    "в работе",
                    "на проверке",
                    "завершён",
                    "отменён",
                ],
            )
            filtered = filter_projects(projects, create_status_filter(status))
        elif choice == "5":
            start = get_date("Дата начала с (YYYY-MM-DD): ")
            end = get_date("Дата начала по (YYYY-MM-DD): ")
            filtered = filter_projects(
                projects, create_period_filter(start, end)
            )
            
        print("\n--- Сортировка проектов ---")
        print("1. Без сортировки")
        print("2. Сортировать по дате начала")
        print("3. Сортировать по сумме оплаты")
        sort_choice = input("Выберите вариант: ").strip()
        
        if sort_choice == "2":
            filtered = sorted(filtered, key=lambda x: x["start_date"])
        elif sort_choice == "3":
            filtered = sorted(
                filtered, key=lambda x: x["total_amount"] or 0.0
            )
            
        display_projects_table(filtered)
    except Exception as e:
        print(f"Ошибка при выводе проектов: {e}")

def create_project_flow():
    try:
        print("\n--- Создание нового проекта ---")
        title = get_str("Название проекта: ")
        client = get_str("Клиент: ")
        category = get_str("Категория: ")
        rate = get_float("Ставка: ")
        payment_type = get_choice(
            "Тип оплаты", ["фиксированная", "почасовая"]
        )
        start_date = get_date("Дата начала (YYYY-MM-DD): ")
        deadline = get_date("Дедлайн (YYYY-MM-DD): ")
        status = get_choice(
            "Статус",
            [
                "в ожидании",
                "в работе",
                "на проверке",
                "завершён",
                "отменён",
            ],
            default="в ожидании",
        )
        
        hours_worked = 0.0
        if payment_type == "почасовая":
            hours_worked = get_float("Фактические часы: ", min_val=0.0)
            
        data = {
            "title": title,
            "client": client,
            "category": category,
            "rate": rate,
            "payment_type": payment_type,
            "start_date": start_date,
            "deadline": deadline,
            "status": status,
            "hours_worked": hours_worked,
        }
        create_project(data)
        print("Проект успешно создан.")
    except Exception as e:
        print(f"Ошибка при создании проекта: {e}")

def edit_project_flow():
    try:
        projects = get_projects()
        display_projects_table(projects)
        if not projects:
            return
        
        pid = int(get_float("\nВведите ID проекта для редактирования: "))
        found = list(filter(lambda p: p["id"] == pid, projects))
        if not found:
            print("Проект с таким ID не найден.")
            return
        
        p = found[0]
        print(f"\nРедактирование проекта {p['title']}")
        print("Оставьте поле пустым, чтобы сохранить текущее значение.")
        
        title = get_str(f"Название [{p['title']}]: ", allow_empty=True)
        title = title if title else p["title"]
        
        client = get_str(f"Клиент [{p['client']}]: ", allow_empty=True)
        client = client if client else p["client"]
        
        category = get_str(
            f"Категория [{p['category']}]: ", allow_empty=True
        )
        category = category if category else p["category"]
        
        rate_val = get_float(
            f"Ставка [{p['rate']}]: ", allow_empty=True
        )
        rate = rate_val if rate_val is not None else p["rate"]
        
        payment_type = get_choice(
            "Тип оплаты", ["фиксированная", "почасовая"],
            default=p["payment_type"]
        )
        
        start_date = get_date(
            f"Дата начала [{p['start_date']}]: ", allow_empty=True
        )
        start_date = start_date if start_date else p["start_date"]
        
        deadline = get_date(
            f"Дедлайн [{p['deadline']}]: ", allow_empty=True
        )
        deadline = deadline if deadline else p["deadline"]
        
        status = get_choice(
            "Статус",
            [
                "в ожидании",
                "в работе",
                "на проверке",
                "завершён",
                "отменён",
            ],
            default=p["status"],
        )
        
        hours_worked = p["hours_worked"]
        if payment_type == "почасовая":
            hours_val = get_float(
                f"Часы [{p['hours_worked']}]: ", allow_empty=True
            )
            hours_worked = (
                hours_val if hours_val is not None else p["hours_worked"]
            )
            
        data = {
            "title": title,
            "client": client,
            "category": category,
            "rate": rate,
            "payment_type": payment_type,
            "start_date": start_date,
            "deadline": deadline,
            "status": status,
            "hours_worked": hours_worked,
        }
        update_project(pid, data)
        print("Проект успешно обновлен.")
    except Exception as e:
        print(f"Ошибка при изменении проекта: {e}")

def delete_project_flow():
    try:
        projects = get_projects()
        display_projects_table(projects)
        if not projects:
            return
        
        pid = int(get_float("\nВведите ID проекта для удаления: "))
        found = list(filter(lambda p: p["id"] == pid, projects))
        if not found:
            print("Проект с таким ID не найден.")
            return
        
        confirm = get_choice("Вы уверены?", ["да", "нет"], default="нет")
        if confirm == "да":
            delete_project(pid)
            print("Проект удален.")
    except Exception as e:
        print(f"Ошибка при удалении проекта: {e}")

def mark_project_paid_flow():
    try:
        projects = get_projects()
        unpaid = list(filter(lambda p: not p["paid"], projects))
        display_projects_table(unpaid)
        if not unpaid:
            print("\nНет неоплаченных проектов.")
            return
        
        pid = int(get_float("\nВведите ID проекта для оплаты: "))
        found = list(filter(lambda p: p["id"] == pid, unpaid))
        if not found:
            print("Проект не найден в списке неоплаченных.")
            return
        
        p_date = get_date(
            "Введите дату оплаты (YYYY-MM-DD) или Enter для сегодня: ",
            allow_empty=True,
        )
        mark_project_paid(pid, p_date)
        print("Проект успешно оплачен.")
    except Exception as e:
        print(f"Ошибка при отметке оплаты: {e}")

def show_monthly_report():
    try:
        ans = get_analytics_summary()
        print("\n--- Ежемесячный финансовый отчет ---")
        print(f"Общее количество проектов: {ans['total_projects']}")
        
        income_str = f"{ans['total_income']:,.2f} {DEFAULT_CURRENCY}"
        print(f"Суммарный доход:           {income_str}")
        
        avg_str = f"{ans['avg_check']:,.2f} {DEFAULT_CURRENCY}"
        print(f"Средний чек:               {avg_str}")
        
        print(f"Процент завершенных:       {ans['pct_completed']:.1f}%")
        print(f"Процент оплаченных:        {ans['pct_paid']:.1f}%")
    except Exception as e:
        print(f"Ошибка при получении отчета: {e}")

def show_monthly_income_chart():
    try:
        data = get_monthly_income()
        if not data:
            print("\nНет данных об оплаченных проектах.")
            return
        
        max_val = max(data.values())
        months_map = {
            "01": "Янв", "02": "Фев", "03": "Мар", "04": "Апр",
            "05": "Май", "06": "Июн", "07": "Июл", "08": "Авг",
            "09": "Сен", "10": "Окт", "11": "Ноя", "12": "Дек"
        }
        
        print("\n--- Визуализация дохода по месяцам ---")
        for month_str, amount in data.items():
            year, month = month_str.split("-")
            month_name = months_map.get(month, month)
            label = f"{month_name} {year}:"
            
            blocks = int((amount / max_val) * 15) if max_val else 0
            bar = "█" * blocks
            print(
                f"{label:<10} {bar:<15} {amount:,.0f} {DEFAULT_CURRENCY}"
            )
    except Exception as e:
        print(f"Ошибка при построении диаграммы: {e}")

def show_category_stats():
    try:
        stats = get_category_stats()
        if not stats:
            print("\nНет данных о доходах по категориям.")
            return
        
        print("\n--- Статистика по категориям ---")
        first = True
        for cat, data in stats.items():
            pct = data["percent"]
            amt = data["income"]
            if first:
                print(
                    f"«{pct:.0f}% вашего дохода приходится на {cat}»\n"
                )
                first = False
            print(
                f"  • {cat}: {pct:.1f}% ({amt:,.2f} {DEFAULT_CURRENCY})"
            )
    except Exception as e:
        print(f"Ошибка при получении статистики по категориям: {e}")

def show_income_forecast():
    try:
        forecast = get_current_month_forecast()
        print("\n--- Прогноз дохода на текущий месяц ---")
        print(
            f"Прогноз: {forecast:,.2f} {DEFAULT_CURRENCY} "
            "(на основе завершенных проектов с дедлайном в этом месяце)"
        )
    except Exception as e:
        print(f"Ошибка при прогнозе дохода: {e}")

def export_zip_flow():
    try:
        filepath = export_to_zip()
        print(f"Все данные успешно экспортированы в ZIP-архив:\n{filepath}")
    except Exception as e:
        print(f"Ошибка экспорта: {e}")

def import_zip_flow():
    try:
        path_str = get_str("Введите путь к ZIP-архиву импорта: ")
        zip_path = Path(path_str)
        if not zip_path.is_file():
            print("Указанный файл не найден.")
            return
        
        confirm = get_choice(
            "Импорт заменит все текущие данные. Вы уверены?",
            ["да", "нет"], default="нет"
        )
        if confirm == "да":
            import_from_zip(zip_path)
            print("Данные успешно импортированы.")
    except Exception as e:
        print(f"Ошибка импорта: {e}")

def manual_backup_flow():
    try:
        backup_file = backup_db()
        print(f"Резервная копия успешно создана по пути:\n{backup_file}")
    except Exception as e:
        print(f"Ошибка создания бэкапа: {e}")

def projects_menu():
    while True:
        print("\n=== Управление проектами ===")
        print("1. Список проектов")
        print("2. Создать проект")
        print("3. Редактировать проект")
        print("4. Удалить проект")
        print("5. Отметить проект как оплаченный")
        print("0. Назад")
        choice = input("Выберите действие: ").strip()
        if choice == "1":
            view_projects_flow()
        elif choice == "2":
            create_project_flow()
        elif choice == "3":
            edit_project_flow()
        elif choice == "4":
            delete_project_flow()
        elif choice == "5":
            mark_project_paid_flow()
        elif choice == "0":
            break
        else:
            print("Неверный выбор. Попробуйте еще раз.")

def analytics_menu():
    while True:
        print("\n=== Финансовая аналитика ===")
        print("1. Ежемесячный отчет")
        print("2. Диаграмма доходов по месяцам")
        print("3. Статистика по категориям")
        print("4. Прогноз дохода на текущий месяц")
        print("0. Назад")
        choice = input("Выберите действие: ").strip()
        if choice == "1":
            show_monthly_report()
        elif choice == "2":
            show_monthly_income_chart()
        elif choice == "3":
            show_category_stats()
        elif choice == "4":
            show_income_forecast()
        elif choice == "0":
            break
        else:
            print("Неверный выбор. Попробуйте еще раз.")

def data_menu():
    while True:
        print("\n=== Управление данными ===")
        print("1. Экспорт в ZIP (CSV, JSON, База данных)")
        print("2. Импорт из ZIP-архива")
        print("3. Создать бэкап базы данных")
        print("0. Назад")
        choice = input("Выберите действие: ").strip()
        if choice == "1":
            export_zip_flow()
        elif choice == "2":
            import_zip_flow()
        elif choice == "3":
            manual_backup_flow()
        elif choice == "0":
            break
        else:
            print("Неверный выбор. Попробуйте еще раз.")

def cli_main():
    while True:
        print("\n=== FreelanceLog CLI ===")
        print("1. Управление проектами")
        print("2. Финансовая аналитика")
        print("3. Управление данными")
        print("0. Выход")
        choice = input("Выберите действие: ").strip()
        if choice == "1":
            projects_menu()
        elif choice == "2":
            analytics_menu()
        elif choice == "3":
            data_menu()
        elif choice == "0":
            print("До свидания!")
            break
        else:
            print("Неверный выбор. Попробуйте еще раз.")

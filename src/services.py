import csv
import json
import zipfile
import shutil
import logging
from datetime import datetime, date
from pathlib import Path
from config import DB_PATH, BACKUP_DIR, EXPORT_DIR
from database import execute_query

def calculate_amount(rate, payment_type, hours):
    if payment_type == "почасовая":
        return rate * hours
    return rate

def create_project(data):
    try:
        amount = calculate_amount(
            data["rate"], data["payment_type"], data.get("hours_worked", 0.0)
        )
        query = """
        INSERT INTO projects (
            title, client, category, rate, payment_type, start_date,
            deadline, status, hours_worked, total_amount, paid, paid_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL)
        """
        params = (
            data["title"], data["client"], data["category"], data["rate"],
            data["payment_type"], data["start_date"], data["deadline"],
            data["status"], data.get("hours_worked", 0.0), amount
        )
        execute_query(query, params)
        logging.info(f"Project created: {data['title']}")
    except Exception as e:
        logging.error(f"Error creating project: {e}")
        raise

def get_projects():
    try:
        return execute_query("SELECT * FROM projects", fetch_all=True)
    except Exception as e:
        logging.error(f"Error fetching projects: {e}")
        raise

def update_project(project_id, data):
    try:
        amount = calculate_amount(
            data["rate"], data["payment_type"], data.get("hours_worked", 0.0)
        )
        query = """
        UPDATE projects SET
            title = ?, client = ?, category = ?, rate = ?, payment_type = ?,
            start_date = ?, deadline = ?, status = ?, hours_worked = ?,
            total_amount = ?
        WHERE id = ?
        """
        params = (
            data["title"], data["client"], data["category"], data["rate"],
            data["payment_type"], data["start_date"], data["deadline"],
            data["status"], data.get("hours_worked", 0.0), amount, project_id
        )
        execute_query(query, params)
        logging.info(f"Project updated: ID {project_id}")
    except Exception as e:
        logging.error(f"Error updating project ID {project_id}: {e}")
        raise

def delete_project(project_id):
    try:
        execute_query("DELETE FROM projects WHERE id = ?", (project_id,))
        logging.info(f"Project deleted: ID {project_id}")
    except Exception as e:
        logging.error(f"Error deleting project ID {project_id}: {e}")
        raise

def mark_project_paid(project_id, paid_date_str=None):
    try:
        if not paid_date_str:
            paid_date_str = date.today().isoformat()
        execute_query(
            "UPDATE projects SET status = 'завершён', paid = 1, "
            "paid_date = ? WHERE id = ?",
            (paid_date_str, project_id)
        )
        logging.info(f"Project ID {project_id} marked as paid on {paid_date_str}")
    except Exception as e:
        logging.error(f"Error marking project ID {project_id} as paid: {e}")
        raise

def create_category_income_filter(category):
    return lambda proj: proj["category"] == category

def create_client_filter(client):
    return lambda proj: proj["client"] == client

def create_status_filter(status):
    return lambda proj: proj["status"] == status

def create_period_filter(start_date_str, end_date_str):
    return lambda proj: start_date_str <= proj["start_date"] <= end_date_str

def filter_projects(projects_list, filter_fn):
    return list(filter(filter_fn, projects_list))

def get_analytics_summary():
    try:
        projects = get_projects()
        paid_projects = list(filter(lambda p: p["paid"] == 1, projects))
        total_income = sum(
            map(lambda p: p["total_amount"] or 0.0, paid_projects)
        )
        completed_projects = list(
            filter(lambda p: p["status"] == "завершён", projects)
        )
        
        total = len(projects)
        pct_completed = (len(completed_projects) / total * 100) if total else 0.0
        pct_paid = (len(paid_projects) / total * 100) if total else 0.0
        avg_check = (total_income / len(paid_projects)) if paid_projects else 0.0
        
        return {
            "total_projects": total,
            "total_income": total_income,
            "avg_check": avg_check,
            "pct_completed": pct_completed,
            "pct_paid": pct_paid
        }
    except Exception as e:
        logging.error(f"Error running analytics summary: {e}")
        raise

def get_category_stats():
    try:
        projects = get_projects()
        paid_projects = list(filter(lambda p: p["paid"] == 1, projects))
        total_income = sum(
            map(lambda p: p["total_amount"] or 0.0, paid_projects)
        )
        
        categories = set(map(lambda p: p["category"], paid_projects))
        stats = {}
        for cat in categories:
            cat_filter = create_category_income_filter(cat)
            cat_projects = filter_projects(paid_projects, cat_filter)
            cat_income = sum(
                map(lambda p: p["total_amount"] or 0.0, cat_projects)
            )
            pct = (cat_income / total_income * 100) if total_income else 0.0
            stats[cat] = {"income": cat_income, "percent": pct}
        return dict(
            sorted(stats.items(), key=lambda x: x[1]["percent"], reverse=True)
        )
    except Exception as e:
        logging.error(f"Error calculating category stats: {e}")
        raise

def get_monthly_income():
    try:
        projects = get_projects()
        paid_projects = list(filter(lambda p: p["paid"] == 1, projects))
        monthly_data = {}
        for p in paid_projects:
            if not p["paid_date"]:
                continue
            month_key = p["paid_date"][:7]
            amount = p["total_amount"] or 0.0
            monthly_data[month_key] = monthly_data.get(month_key, 0.0) + amount
        return dict(sorted(monthly_data.items()))
    except Exception as e:
        logging.error(f"Error getting monthly income: {e}")
        raise

def get_current_month_forecast():
    try:
        current_month = datetime.now().strftime("%Y-%m")
        projects = get_projects()
        completed = list(filter(lambda p: p["status"] == "завершён", projects))
        month_completed = list(
            filter(
                lambda p: p["deadline"].startswith(current_month), completed
            )
        )
        return sum(
            map(lambda p: p["total_amount"] or 0.0, month_completed)
        )
    except Exception as e:
        logging.error(f"Error calculating forecast: {e}")
        raise

def backup_db():
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        backup_file = BACKUP_DIR / f"backup_{timestamp}.sqlite"
        shutil.copy2(DB_PATH, backup_file)
        logging.info(f"Database backed up to {backup_file}")
        return backup_file
    except Exception as e:
        logging.error(f"Error backing up database: {e}")
        raise

def export_to_csv(filepath):
    try:
        projects = get_projects()
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Клиент", "Проект", "Категория", "Сумма", "Статус", "Дата оплаты"
            ])
            for p in projects:
                writer.writerow([
                    p["client"], p["title"], p["category"],
                    p["total_amount"], p["status"], p["paid_date"] or ""
                ])
        logging.info(f"Data exported to CSV: {filepath}")
    except Exception as e:
        logging.error(f"Error exporting to CSV: {e}")
        raise

def export_to_zip():
    try:
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d")
        zip_filepath = EXPORT_DIR / f"export_{timestamp}.zip"
        temp_dir = EXPORT_DIR / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        csv_path = temp_dir / "projects.csv"
        export_to_csv(csv_path)
        
        projects = get_projects()
        json_path = temp_dir / "projects.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(projects, f, ensure_ascii=False, indent=4)
            
        with zipfile.ZipFile(zip_filepath, "w") as zf:
            zf.write(csv_path, "projects.csv")
            zf.write(json_path, "projects.json")
            zf.write(DB_PATH, "freelancelog.sqlite")
            
        shutil.rmtree(temp_dir)
        logging.info(f"Data exported to ZIP: {zip_filepath}")
        return zip_filepath
    except Exception as e:
        logging.error(f"Error exporting to ZIP: {e}")
        raise

def import_from_zip(zip_filepath):
    try:
        backup_db()
        with zipfile.ZipFile(zip_filepath, "r") as zf:
            json_data = zf.read("projects.json").decode("utf-8")
            projects = json.loads(json_data)
            
        execute_query("DELETE FROM projects")
        for p in projects:
            query = """
            INSERT INTO projects (
                id, title, client, category, rate, payment_type, start_date,
                deadline, status, hours_worked, total_amount, paid, paid_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                p.get("id"), p["title"], p["client"], p["category"],
                p["rate"], p["payment_type"], p["start_date"], p["deadline"],
                p["status"], p.get("hours_worked", 0.0), p.get("total_amount"),
                p.get("paid", 0), p.get("paid_date")
            )
            execute_query(query, params)
        logging.info(
            f"Database successfully imported from ZIP: {zip_filepath}"
        )
    except Exception as e:
        logging.error(f"Error importing from ZIP: {e}")
        raise

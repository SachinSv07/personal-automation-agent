
import sqlite3
import json
from datetime import datetime

DB_NAME = "agent.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    # NOTES
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # SCRIPTS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scripts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idea TEXT NOT NULL,
            version TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # EXISTING TASKS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instruction TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            result TEXT,
            created_at TEXT NOT NULL,
            completed_at TEXT
        )
    """)

    # TOOL EXECUTION LOGS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tool_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            tool_name TEXT NOT NULL,
            arguments TEXT,
            result TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    """)

    # NEW: SCHEDULED TASKS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instruction TEXT NOT NULL,
            scheduled_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Scheduled',
            result TEXT,
            created_at TEXT NOT NULL,
            completed_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ==========================================
# NOTES
# ==========================================

def save_note(title, content):
    conn = get_connection()
    cursor = conn.cursor()

    columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(notes)")
    }

    if "created_at" in columns:
        cursor.execute(
            "INSERT INTO notes (title, content, created_at) VALUES (?, ?, ?)",
            (title, content, datetime.now().isoformat())
        )
    else:
        cursor.execute(
            "INSERT INTO notes (title, content) VALUES (?, ?)",
            (title, content)
        )

    conn.commit()
    conn.close()


def fetch_notes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM notes")
    notes = cursor.fetchall()
    conn.close()
    return notes


# ==========================================
# SCRIPTS
# ==========================================

def save_script(idea, version, content):
    conn = get_connection()
    cursor = conn.cursor()

    columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(scripts)")
    }

    if "created_at" in columns:
        cursor.execute(
            """INSERT INTO scripts (idea, version, content, created_at)
               VALUES (?, ?, ?, ?)""",
            (idea, version, content, datetime.now().isoformat())
        )
    else:
        cursor.execute(
            "INSERT INTO scripts (idea, version, content) VALUES (?, ?, ?)",
            (idea, version, content)
        )

    conn.commit()
    conn.close()


def fetch_scripts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, idea, version, content FROM scripts")
    scripts = cursor.fetchall()
    conn.close()
    return scripts


# ==========================================
# TASK MANAGEMENT
# ==========================================

def create_task(instruction):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """INSERT INTO tasks (instruction, status, created_at)
           VALUES (?, ?, ?)""",
        (instruction, "Running", datetime.now().isoformat())
    )

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return task_id


def update_task(task_id, status, result=None):
    conn = get_connection()
    cursor = conn.cursor()

    completed_at = None

    if status in ["Completed", "Failed"]:
        completed_at = datetime.now().isoformat()

    cursor.execute(
        """UPDATE tasks
           SET status = ?, result = ?, completed_at = ?
           WHERE id = ?""",
        (status, result, completed_at, task_id)
    )

    conn.commit()
    conn.close()


def fetch_tasks():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, instruction, status, result, created_at, completed_at
        FROM tasks
        ORDER BY id DESC
    """)

    tasks = cursor.fetchall()
    conn.close()

    return tasks


def recover_incomplete_tasks():
    conn = get_connection()
    cursor = conn.cursor()

    message = (
        "\nTask interrupted before completion. "
        "Check its tool logs before manually retrying."
    )

    cursor.execute("""
        UPDATE tasks
        SET status = 'Failed',
            result = COALESCE(result, '') || ?,
            completed_at = ?
        WHERE status = 'Running'
    """, (message, datetime.now().isoformat()))

    recovered_count = cursor.rowcount

    conn.commit()
    conn.close()

    return recovered_count


# ==========================================
# TOOL EXECUTION LOGS
# ==========================================

def log_tool_execution(task_id, tool_name, arguments, result, status):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO tool_logs (
            task_id, tool_name, arguments, result, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        task_id,
        tool_name,
        json.dumps(arguments, ensure_ascii=False),
        str(result),
        status,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def fetch_tool_logs(task_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, tool_name, arguments, result, status, created_at
        FROM tool_logs
        WHERE task_id = ?
        ORDER BY id ASC
    """, (task_id,))

    logs = cursor.fetchall()
    conn.close()

    return logs


# ==========================================
# SCHEDULED TASKS
# ==========================================

def create_scheduled_task(instruction, scheduled_at):
    # Validate the date/time format
    scheduled_time = datetime.fromisoformat(scheduled_at)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO scheduled_tasks (
            instruction, scheduled_at, status, created_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        instruction,
        scheduled_time.isoformat(),
        "Scheduled",
        datetime.now().isoformat()
    ))

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return task_id


def fetch_scheduled_tasks():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, instruction, scheduled_at, status,
               result, created_at, completed_at
        FROM scheduled_tasks
        ORDER BY scheduled_at ASC
    """)

    tasks = cursor.fetchall()
    conn.close()

    return tasks


def update_scheduled_task(task_id, status, result=None):
    conn = get_connection()
    cursor = conn.cursor()

    completed_at = None

    if status in ["Completed", "Failed", "Cancelled"]:
        completed_at = datetime.now().isoformat()

    cursor.execute("""
        UPDATE scheduled_tasks
        SET status = ?, result = ?, completed_at = ?
        WHERE id = ?
    """, (status, result, completed_at, task_id))

    conn.commit()
    conn.close()


import sqlite3
import json
from datetime import datetime

from .paths import PROJECT_ROOT

DB_NAME = PROJECT_ROOT / "agent.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scripts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idea TEXT NOT NULL,
            version TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS content_ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idea TEXT NOT NULL,
            platform TEXT,
            category TEXT,
            created_at TEXT NOT NULL
        )
    """)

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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            message_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_conversation_messages
        ON conversation_messages(conversation_id, id)
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation_attachment_context (
            conversation_id INTEGER PRIMARY KEY,
            content TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)

    task_columns = {
        row[1] for row in cursor.execute(
            "PRAGMA table_info(tasks)"
        )
    }

    if "conversation_id" not in task_columns:
        cursor.execute("""
            ALTER TABLE tasks
            ADD COLUMN conversation_id INTEGER
        """)

    conn.commit()
    conn.close()


# ==========================================
# NOTES
# ==========================================

def save_note(title, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO notes (title, content, created_at)
        VALUES (?, ?, ?)
    """, (
        title,
        content,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def fetch_notes():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, title, content, created_at
        FROM notes
        ORDER BY id DESC
    """)

    notes = cursor.fetchall()
    conn.close()

    return notes


# ==========================================
# CONTENT IDEAS
# ==========================================

def save_content_idea(idea, platform=None, category=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO content_ideas (
            idea,
            platform,
            category,
            created_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        idea,
        platform,
        category,
        datetime.now().isoformat()
    ))

    idea_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return idea_id


def fetch_content_ideas(query=None):
    conn = get_connection()
    cursor = conn.cursor()

    if query and query.strip():
        search = f"%{query.strip()}%"
        cursor.execute("""
            SELECT id, idea, platform, category, created_at
            FROM content_ideas
            WHERE idea LIKE ?
                OR platform LIKE ?
                OR category LIKE ?
            ORDER BY id DESC
        """, (search, search, search))
    else:
        cursor.execute("""
            SELECT id, idea, platform, category, created_at
            FROM content_ideas
            ORDER BY id DESC
        """)

    ideas = cursor.fetchall()
    conn.close()

    return ideas


# ==========================================
# SCRIPTS
# ==========================================

def save_script(idea, version, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO scripts (idea, version, content, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        idea,
        version,
        content,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def fetch_scripts():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, idea, version, content, created_at
        FROM scripts
        ORDER BY id DESC
    """)

    scripts = cursor.fetchall()
    conn.close()

    return scripts


# ==========================================
# TASK MANAGEMENT
# ==========================================

def create_task(instruction, conversation_id=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO tasks (
            instruction,
            status,
            created_at,
            conversation_id
        )
        VALUES (?, ?, ?, ?)
    """, (
        instruction,
        "Running",
        datetime.now().isoformat(),
        conversation_id
    ))

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return task_id


def fetch_waiting_task(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id
        FROM tasks
        WHERE conversation_id = ?
            AND status = 'Waiting for Input'
        ORDER BY id DESC
        LIMIT 1
    """, (conversation_id,))

    task = cursor.fetchone()
    conn.close()

    return task[0] if task else None


def update_task(task_id, status, result=None):
    conn = get_connection()
    cursor = conn.cursor()

    completed_at = None

    if status in [
        "Completed",
        "Failed",
        "Partially Completed",
        "Cancelled"
    ]:
        completed_at = datetime.now().isoformat()

    cursor.execute("""
        UPDATE tasks
        SET status = ?, result = ?, completed_at = ?
        WHERE id = ?
    """, (
        status,
        result,
        completed_at,
        task_id
    ))

    conn.commit()
    conn.close()


def fetch_tasks():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            instruction,
            status,
            result,
            created_at,
            completed_at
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
    """, (
        message,
        datetime.now().isoformat()
    ))

    recovered_count = cursor.rowcount

    conn.commit()
    conn.close()

    return recovered_count


# ==========================================
# TOOL EXECUTION LOGS
# ==========================================

def log_tool_execution(
    task_id,
    tool_name,
    arguments,
    result,
    status
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO tool_logs (
            task_id,
            tool_name,
            arguments,
            result,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        task_id,
        tool_name,
        json.dumps(arguments, ensure_ascii=False, default=str),
        json.dumps(result, ensure_ascii=False, default=str),
        status,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def fetch_tool_logs(task_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            tool_name,
            arguments,
            result,
            status,
            created_at
        FROM tool_logs
        WHERE task_id = ?
        ORDER BY id ASC
    """, (task_id,))

    logs = cursor.fetchall()
    conn.close()

    return logs


def fetch_conversation_activity(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            tool_logs.id,
            tool_logs.task_id,
            tool_logs.tool_name,
            tool_logs.arguments,
            tool_logs.result,
            tool_logs.status,
            tool_logs.created_at
        FROM tool_logs
        INNER JOIN tasks
            ON tasks.id = tool_logs.task_id
        WHERE tasks.conversation_id = ?
        ORDER BY tool_logs.id ASC
    """, (conversation_id,))

    rows = cursor.fetchall()
    conn.close()

    activities = []

    for row in rows:
        try:
            arguments = json.loads(row[3]) if row[3] else {}
        except (json.JSONDecodeError, TypeError):
            arguments = {}

        try:
            result = json.loads(row[4]) if row[4] else None
        except (json.JSONDecodeError, TypeError):
            result = row[4]

        activities.append({
            "id": row[0],
            "task_id": row[1],
            "tool": row[2],
            "arguments": arguments,
            "result": result,
            "status": row[5],
            "created_at": row[6]
        })

    return activities


# ==========================================
# SCHEDULED TASKS
# ==========================================

def create_scheduled_task(instruction, scheduled_at):
    scheduled_time = datetime.fromisoformat(scheduled_at)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO scheduled_tasks (
            instruction,
            scheduled_at,
            status,
            created_at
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
        SELECT
            id,
            instruction,
            scheduled_at,
            status,
            result,
            created_at,
            completed_at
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
    """, (
        status,
        result,
        completed_at,
        task_id
    ))

    conn.commit()
    conn.close()


# ==========================================
# CONVERSATIONS
# ==========================================

def create_conversation(title):
    conn = get_connection()
    cursor = conn.cursor()

    now = datetime.now().isoformat()

    cursor.execute("""
        INSERT INTO conversations (
            title,
            status,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        title,
        "active",
        now,
        now
    ))

    conversation_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return conversation_id


def fetch_conversation(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            title,
            status,
            created_at,
            updated_at
        FROM conversations
        WHERE id = ?
    """, (conversation_id,))

    conversation = cursor.fetchone()
    conn.close()

    return conversation


def fetch_conversations():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            title,
            status,
            created_at,
            updated_at,
            (
                SELECT content
                FROM conversation_messages
                WHERE conversation_id = conversations.id
                    AND role = 'user'
                ORDER BY id
                LIMIT 1
            ) AS first_user_message
        FROM conversations
        ORDER BY updated_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    conversations = []
    for row in rows:
        title = row[1]
        first_user_message = row[5]
        if title == "New conversation" and first_user_message:
            title = conversation_title_from_message(first_user_message)
        conversations.append((row[0], title, row[2], row[3], row[4]))

    return conversations


def conversation_title_from_message(message, max_length=48):
    title = " ".join(str(message).split())
    if len(title) > max_length:
        return title[:max_length - 3].rstrip() + "..."
    return title or "New conversation"


def update_conversation(conversation_id, status, title=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE conversations
        SET status = ?, title = COALESCE(?, title), updated_at = ?
        WHERE id = ?
    """, (
        status,
        title,
        datetime.now().isoformat(),
        conversation_id
    ))

    conn.commit()
    conn.close()


def add_conversation_message(conversation_id, message):
    conn = get_connection()
    cursor = conn.cursor()

    role = message.get("role", "assistant")
    content = message.get("content")

    if not isinstance(content, str) and content is not None:
        display_content = json.dumps(
            content,
            ensure_ascii=False,
            default=str
        )
    else:
        display_content = content

    message_json = json.dumps(
        message,
        ensure_ascii=False,
        default=str
    )

    cursor.execute("""
        INSERT INTO conversation_messages (
            conversation_id,
            role,
            content,
            message_json,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        conversation_id,
        role,
        display_content,
        message_json,
        datetime.now().isoformat()
    ))

    cursor.execute("""
        UPDATE conversations
        SET updated_at = ?
        WHERE id = ?
    """, (
        datetime.now().isoformat(),
        conversation_id
    ))

    conn.commit()
    conn.close()


def fetch_conversation_messages(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT message_json
        FROM conversation_messages
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,))

    rows = cursor.fetchall()
    conn.close()

    return [
        json.loads(row[0])
        for row in rows
    ]


def save_conversation_attachment_context(conversation_id, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO conversation_attachment_context (
            conversation_id,
            content,
            updated_at
        )
        VALUES (?, ?, ?)
        ON CONFLICT(conversation_id) DO UPDATE SET
            content = excluded.content,
            updated_at = excluded.updated_at
    """, (
        conversation_id,
        content,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def fetch_conversation_attachment_context(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT content
        FROM conversation_attachment_context
        WHERE conversation_id = ?
    """, (conversation_id,))

    row = cursor.fetchone()
    conn.close()

    return row[0] if row else None

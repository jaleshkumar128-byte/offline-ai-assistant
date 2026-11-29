
import sqlite3

DB_NAME = "chat_history.db"


def get_connection():

    conn = sqlite3.connect(DB_NAME)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def create_tables():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT 'New Chat'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            role TEXT,
            message TEXT,
            FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)

    conn.commit()

    # Migrate an older chat_history table if necessary
    columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(chat_history)"
        ).fetchall()
    ]

    if "conversation_id" not in columns:

        cursor.execute("""
            ALTER TABLE chat_history
            ADD COLUMN conversation_id INTEGER
        """)

        conn.commit()

    conn.close()


def create_conversation(title="New Chat"):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO conversations (title) VALUES (?)",
        (title,)
    )

    conversation_id = cursor.lastrowid

    conn.commit()

    conn.close()

    return conversation_id


def get_conversations():

    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM conversations
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def save_message(conversation_id, role, message):

    conn = get_connection()

    conn.execute("""
        INSERT INTO chat_history
        (conversation_id, role, message)
        VALUES (?, ?, ?)
    """, (conversation_id, role, message))

    conn.commit()

    conn.close()


def load_messages(conversation_id):

    conn = get_connection()

    rows = conn.execute("""
        SELECT role, message
        FROM chat_history
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,)).fetchall()

    conn.close()

    return [
        {
            "role": row["role"],
            "content": row["message"]
        }
        for row in rows
    ]


def update_title(conversation_id, title):

    conn = get_connection()

    conn.execute("""
        UPDATE conversations
        SET title = ?
        WHERE id = ?
    """, (title, conversation_id))

    conn.commit()

    conn.close()


def delete_conversation(conversation_id):

    conn = get_connection()

    conn.execute("""
        DELETE FROM conversations
        WHERE id = ?
    """, (conversation_id,))

    conn.commit()

    conn.close()

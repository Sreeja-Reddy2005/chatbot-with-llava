import sqlite3

def create_tables():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER,
        role TEXT,
        content TEXT
    )
    """)

    # add image column safely
    try:
        cursor.execute("ALTER TABLE messages ADD COLUMN image TEXT")
    except:
        pass

    conn.commit()
    conn.close()


def create_conversation(user_id, title):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO conversations (user_id, title) VALUES (?, ?)",
        (user_id, title)
    )

    cid = cursor.lastrowid
    conn.commit()
    conn.close()
    return cid


def save_message(conversation_id, role, content, image=None):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO messages (conversation_id, role, content, image)
    VALUES (?, ?, ?, ?)
    """, (conversation_id, role, content, image))

    conn.commit()
    conn.close()


def get_conversations(user_id):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, title FROM conversations
    WHERE user_id=?
    ORDER BY id DESC
    """, (user_id,))

    rows = cursor.fetchall()
    conn.close()
    return rows


def get_messages(conversation_id):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT role, content, image
    FROM messages
    WHERE conversation_id=?
    ORDER BY id ASC
    """, (conversation_id,))

    rows = cursor.fetchall()
    conn.close()

    history = []
    for role, content, image in rows:
        msg = {"role": role, "content": content}
        if image:
            msg["image"] = image
        history.append(msg)

    return history


def delete_conversation(conversation_id):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM messages WHERE conversation_id=?", (conversation_id,))
    cursor.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))

    conn.commit()
    conn.close()
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_NAME = BASE_DIR / "retail_sop.db"


def _connect():
    return sqlite3.connect(DB_NAME)


def create_tables():
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            answer TEXT,
            feedback_type TEXT,
            issue TEXT,
            suggestion TEXT,
            role TEXT,
            rating INTEGER,
            citations TEXT,
            review_status TEXT,
            timestamp TEXT
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT,
            version TEXT,
            uploaded_by TEXT,
            uploaded_at TEXT
        )
        """
    )

    cursor.execute("PRAGMA table_info(feedback)")
    feedback_columns = {row[1] for row in cursor.fetchall()}
    for column_name in [
        "question",
        "answer",
        "feedback_type",
        "issue",
        "suggestion",
        "role",
        "rating",
        "citations",
        "review_status",
        "timestamp",
    ]:
        if column_name not in feedback_columns:
            column_type = "INTEGER" if column_name == "rating" else "TEXT"
            cursor.execute(f"ALTER TABLE feedback ADD COLUMN {column_name} {column_type}")

    cursor.execute("PRAGMA table_info(documents)")
    document_columns = {row[1] for row in cursor.fetchall()}
    for column_name in ["file_name", "version", "uploaded_by", "uploaded_at"]:
        if column_name not in document_columns:
            cursor.execute(f"ALTER TABLE documents ADD COLUMN {column_name} TEXT")

    conn.commit()
    conn.close()


def add_feedback(
    question,
    feedback_type,
    issue,
    suggestion,
    timestamp,
    answer="",
    role="",
    rating=None,
    citations="",
    review_status="Reviewed",
):
    create_tables()
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO feedback (
            question,
            answer,
            feedback_type,
            issue,
            suggestion,
            role,
            rating,
            citations,
            review_status,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            question,
            answer,
            feedback_type,
            issue,
            suggestion,
            role,
            rating,
            citations,
            review_status,
            timestamp,
        ),
    )

    conn.commit()
    conn.close()


def save_feedback(
    question,
    answer,
    feedback_type,
    role,
    issue="",
    suggestion="",
    rating=5,
    citations="",
):
    add_feedback(
        question=question,
        answer=answer,
        feedback_type=feedback_type,
        role=role,
        issue=issue,
        suggestion=suggestion,
        rating=rating,
        citations=citations,
        review_status="Pending Review" if feedback_type == "BAD" else "Reviewed",
        timestamp="",
    )


def add_document(file_name, version, uploaded_by, uploaded_at):
    create_tables()
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO documents (
            file_name,
            version,
            uploaded_by,
            uploaded_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (file_name, version, uploaded_by, uploaded_at),
    )

    conn.commit()
    conn.close()


def get_feedback_counts():
    create_tables()
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type='GOOD'")
    good = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type='BAD'")
    bad = cursor.fetchone()[0]

    conn.close()
    return good, bad


def get_feedback_records(limit=200):
    create_tables()
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            id,
            question,
            feedback_type,
            rating,
            issue,
            suggestion,
            role,
            citations,
            review_status,
            timestamp
        FROM feedback
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id": row[0],
            "question": row[1],
            "feedback_type": row[2],
            "rating": row[3],
            "issue": row[4],
            "suggestion": row[5],
            "role": row[6],
            "citations": row[7],
            "review_status": row[8],
            "timestamp": row[9],
        }
        for row in rows
    ]


def get_documents():
    create_tables()
    conn = _connect()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT file_name, version, uploaded_by, uploaded_at
        FROM documents
        ORDER BY id DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "file_name": file_name,
            "version": version,
            "uploaded_by": uploaded_by,
            "uploaded_at": uploaded_at,
        }
        for file_name, version, uploaded_by, uploaded_at in rows
    ]


def update_review_status(feedback_id, status):
    create_tables()
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE feedback SET review_status=? WHERE id=?",
        (status, feedback_id),
    )
    conn.commit()
    conn.close()


init_db = create_tables
init_db()

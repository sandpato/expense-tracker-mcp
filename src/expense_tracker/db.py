import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

# Default location: a file in the project root. Tests can override it.
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2]/"expense.db"

@contextmanager
def get_connection(db_path:Path | str= DEFAULT_DB_PATH):
    """ Open a connection, commit on success, rollback on error, always close """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # let us access column by name
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db(db_path: Path| str= DEFAULT_DB_PATH) -> None:
    """" create expense table if it is not created yet """
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                amount      REAL    NOT NULL CHECK (amount > 0),
                category    TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT '',
                date        TEXT    NOT NULL
            )
            """
        )

def add_expense(
        amount: float,
        category : str,
        description: str= "",
        expense_date : str|None=None,
        db_path: Path | str= DEFAULT_DB_PATH,
)-> dict:
    """Insert an expense and return it as a dict."""
    expense_date= expense_date or date.today().isoformat()
    with get_connection(db_path) as conn:
        cursor = conn.execute("INSERT INTO expenses (amount, category, description, date) "
            "VALUES (?, ?, ?, ?)",
            (amount, category.strip().lower(), description, expense_date))
        row = conn.execute("SELECT * FROM expenses WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def list_expenses(
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict]:
    """Return expenses, newest first, with optional filters."""
    query = "SELECT * FROM expenses WHERE 1=1"
    params: list = []

    if category:
        query += " AND category = ?"
        params.append(category.strip().lower())
    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)

    query += " ORDER BY date DESC, id DESC"

    with get_connection(db_path) as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def delete_expense(expense_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> bool:
    """Delete by id. Returns True if a row was deleted, False if none matched."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        return cursor.rowcount > 0

def summarize_by_category(start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH) -> list[dict]:
    """Total spending per category, highest first."""
    query = "SELECT category, ROUND(SUM(amount), 2) AS total, COUNT(*) AS count FROM expenses WHERE 1=1"
    params: list = []

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)

    query += " GROUP BY category ORDER BY total DESC"

    with get_connection(db_path) as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


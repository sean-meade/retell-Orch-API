import os
import sqlite3
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request

load_dotenv()

app = Flask(__name__)

API_KEY = os.environ.get("API_KEY", "")

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
# Using SQLite with an in-memory database seeded on startup.
# To swap in a real database, replace `get_db` / `init_db` / `lookup_account`
# with your preferred driver (psycopg2, pymysql, etc.) and update
# requirements.txt accordingly.  The rest of the app doesn't need to change.
# ---------------------------------------------------------------------------

DATABASE = ":memory:"  # change to a file path (e.g. "accounts.db") or a real DB URL

_connection: sqlite3.Connection | None = None  # single shared connection for in-memory DB


def get_db() -> sqlite3.Connection:
    """Return the shared database connection, creating it if necessary."""
    global _connection
    if _connection is None:
        _connection = sqlite3.connect(DATABASE, check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        init_db(_connection)
    return _connection


def init_db(conn: sqlite3.Connection) -> None:
    """Create the accounts table and seed it with test records."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id          TEXT PRIMARY KEY,
            phone       TEXT,
            email       TEXT,
            status      TEXT NOT NULL DEFAULT 'active'
        )
        """
    )
    # Seed data — status values: 'active' | 'inactive' | 'suspended'
    seed_records = [
        ("ACC-001", "+15550001111", "alice@example.com", "active"),
        ("ACC-002", "+15550002222", "bob@example.com",   "inactive"),
        ("ACC-003", "+15550003333", "carol@example.com", "active"),
        ("ACC-004", "+15550004444", "dave@example.com",  "suspended"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO accounts (id, phone, email, status) VALUES (?, ?, ?, ?)",
        seed_records,
    )
    conn.commit()


def lookup_account(identifier: str) -> sqlite3.Row | None:
    """Return a Row for the account matching the identifier, or None."""
    db = get_db()
    return db.execute(
        """
        SELECT * FROM accounts
        WHERE id = ?1 OR phone = ?1 OR email = ?1
        LIMIT 1
        """,
        (identifier,),
    ).fetchone()


# ---------------------------------------------------------------------------
# Auth middleware
# ---------------------------------------------------------------------------

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer ") or auth_header[7:] != API_KEY:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/account/status")
@require_api_key
def account_status():
    body = request.get_json(silent=True) or {}
    identifier = (body.get("user_identifier") or "").strip()

    if not identifier:
        return jsonify({"error": "user_identifier is required"}), 400

    account = lookup_account(identifier)

    if account is None:
        return jsonify(
            {
                "active": False,
                "status": "not_found",
                "message": "No account found for the given identifier.",
            }
        ), 404

    acct_status = account["status"]

    if acct_status == "active":
        return jsonify(
            {
                "active": True,
                "status": "active",
                "message": "Account is active and in good standing.",
            }
        )

    # inactive / suspended / any other non-active status
    status_messages = {
        "inactive": "Account is inactive.",
        "suspended": "Account is suspended.",
    }
    message = status_messages.get(acct_status, f"Account status: {acct_status}.")
    return jsonify(
        {
            "active": False,
            "status": acct_status,
            "message": message,
        }
    )


# ---------------------------------------------------------------------------
# Entry point (local dev only — gunicorn imports `app` directly)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)

"""SQLite persistence for claims, the evidence graph, and the immutable audit log.

Stands in for the doc's "DynamoDB or PostgreSQL for evidence and immutable
audit logs" (Section 18.1) -- functionally equivalent for a local demo.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# CLAIMGOV_DB_DIR lets the container point this at a mounted persistent volume
# (e.g. the EFS mount in infra/cloudformation.yaml); defaults to the package
# directory so local dev is unaffected.
DB_PATH = Path(os.environ.get("CLAIMGOV_DB_DIR", Path(__file__).parent)) / "claimgov.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    intake_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'SUBMITTED',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    category TEXT NOT NULL,
    label TEXT NOT NULL,
    value_json TEXT NOT NULL,
    confidence REAL NOT NULL,
    provenance TEXT NOT NULL,
    originating_system TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    FOREIGN KEY (claim_id) REFERENCES claims (claim_id)
);

CREATE TABLE IF NOT EXISTS decisions (
    claim_id TEXT PRIMARY KEY,
    governance_json TEXT NOT NULL,
    recommendation_json TEXT NOT NULL,
    decision_context_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (claim_id) REFERENCES claims (claim_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    detail_json TEXT NOT NULL,
    prev_hash TEXT,
    entry_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (claim_id) REFERENCES claims (claim_id)
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(reset: bool = False) -> None:
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def reset_claim(conn: sqlite3.Connection, claim_id: str) -> None:
    """Wipe any prior run of this claim_id so re-submitting a demo claim is idempotent."""
    conn.execute("DELETE FROM evidence_nodes WHERE claim_id = ?", (claim_id,))
    conn.execute("DELETE FROM decisions WHERE claim_id = ?", (claim_id,))
    conn.execute("DELETE FROM audit_log WHERE claim_id = ?", (claim_id,))
    conn.execute("DELETE FROM claims WHERE claim_id = ?", (claim_id,))


def insert_claim(conn: sqlite3.Connection, claim_id: str, intake_json: dict, created_at: str) -> None:
    conn.execute(
        "INSERT INTO claims (claim_id, intake_json, status, created_at) VALUES (?, ?, 'SUBMITTED', ?)",
        (claim_id, json.dumps(intake_json), created_at),
    )


def set_claim_status(conn: sqlite3.Connection, claim_id: str, status: str) -> None:
    conn.execute("UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id))


def insert_evidence_node(conn: sqlite3.Connection, claim_id: str, node: dict) -> None:
    conn.execute(
        """INSERT INTO evidence_nodes
           (claim_id, category, label, value_json, confidence, provenance, originating_system, timestamp)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            claim_id,
            node["category"],
            node["label"],
            json.dumps(node["value"]),
            node["confidence"],
            node["provenance"],
            node["originating_system"],
            node["timestamp"],
        ),
    )


def get_evidence_nodes(conn: sqlite3.Connection, claim_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM evidence_nodes WHERE claim_id = ? ORDER BY id", (claim_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def insert_decision(conn: sqlite3.Connection, claim_id: str, governance: dict, recommendation: dict, decision_context: dict, created_at: str) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO decisions (claim_id, governance_json, recommendation_json, decision_context_json, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (claim_id, json.dumps(governance), json.dumps(recommendation), json.dumps(decision_context), created_at),
    )


def get_decision(conn: sqlite3.Connection, claim_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)).fetchone()
    return dict(row) if row else None


def get_last_audit_hash(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
    return row["entry_hash"] if row else None


def insert_audit_entry(conn: sqlite3.Connection, claim_id: str, event_type: str, actor: str, detail: dict, prev_hash: str | None, entry_hash: str, created_at: str) -> None:
    conn.execute(
        """INSERT INTO audit_log (claim_id, event_type, actor, detail_json, prev_hash, entry_hash, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (claim_id, event_type, actor, json.dumps(detail), prev_hash, entry_hash, created_at),
    )


def get_audit_trail(conn: sqlite3.Connection, claim_id: str | None = None) -> list[dict]:
    if claim_id:
        rows = conn.execute(
            "SELECT * FROM audit_log WHERE claim_id = ? ORDER BY id", (claim_id,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM audit_log ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def list_claims(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM claims ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]

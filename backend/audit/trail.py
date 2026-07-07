"""Immutable, hash-chained audit trail (doc Section 15/16.2: 'SHA-256 hash per decision').

Each entry's hash covers its own content plus the previous entry's hash, so
the chain can be walked to detect any retroactive tampering -- a cheap local
stand-in for the doc's "immutable audit trail" requirement.
"""

import hashlib
import json
from datetime import datetime, timezone

from backend import db


def _canonical(detail: dict) -> str:
    return json.dumps(detail, sort_keys=True, default=str)


def compute_hash(claim_id: str, event_type: str, actor: str, detail: dict, prev_hash: str | None, created_at: str) -> str:
    payload = f"{claim_id}|{event_type}|{actor}|{_canonical(detail)}|{prev_hash or ''}|{created_at}"
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_event(conn, claim_id: str, event_type: str, actor: str, detail: dict) -> dict:
    """Append one hash-chained entry to the audit log. Returns the entry as written."""
    created_at = datetime.now(timezone.utc).isoformat()
    prev_hash = db.get_last_audit_hash(conn)
    entry_hash = compute_hash(claim_id, event_type, actor, detail, prev_hash, created_at)
    db.insert_audit_entry(conn, claim_id, event_type, actor, detail, prev_hash, entry_hash, created_at)
    return {
        "claim_id": claim_id,
        "event_type": event_type,
        "actor": actor,
        "detail": detail,
        "prev_hash": prev_hash,
        "entry_hash": entry_hash,
        "created_at": created_at,
    }


def verify_chain(entries: list[dict]) -> bool:
    """Recompute each entry's hash from its stored fields and check the chain links up."""
    prev = None
    for e in entries:
        detail = json.loads(e["detail_json"]) if isinstance(e["detail_json"], str) else e["detail_json"]
        expected = compute_hash(e["claim_id"], e["event_type"], e["actor"], detail, e["prev_hash"], e["created_at"])
        if expected != e["entry_hash"]:
            return False
        if e["prev_hash"] != prev:
            return False
        prev = e["entry_hash"]
    return True

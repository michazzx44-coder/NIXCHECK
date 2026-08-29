"""
История проверок — SQLite через стандартный sqlite3.
"""
import sqlite3
import json
import time
from pathlib import Path
from typing import List, Optional, Dict, Any

DB_PATH = Path(__file__).parent.parent.parent / "data" / "history.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                game        TEXT    NOT NULL,
                scan_type   TEXT    NOT NULL,
                timestamp   REAL    NOT NULL,
                duration    REAL    NOT NULL,
                files_scanned   INTEGER NOT NULL DEFAULT 0,
                procs_scanned   INTEGER NOT NULL DEFAULT 0,
                suspicious_count INTEGER NOT NULL DEFAULT 0,
                status      TEXT    NOT NULL,
                risk_score  INTEGER NOT NULL DEFAULT 0,
                items_json  TEXT    NOT NULL DEFAULT '[]'
            )
        """)
        conn.commit()


def save_scan(result) -> int:
    """Сохраняет ScanResult и возвращает id записи."""
    items_data = [
        {
            "type": item.item_type,
            "name": item.name,
            "path": item.path,
            "reason": item.reason,
            "risk_level": item.risk_level,
            "details": item.details
        }
        for item in result.suspicious_items
    ]
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO scan_history
            (game, scan_type, timestamp, duration, files_scanned,
             procs_scanned, suspicious_count, status, risk_score, items_json)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (
            result.game,
            result.scan_type,
            result.start_time,
            result.duration,
            result.files_scanned,
            result.processes_scanned,
            len(result.suspicious_items),
            result.status,
            result.risk_score,
            json.dumps(items_data, ensure_ascii=False)
        ))
        conn.commit()
        return cur.lastrowid


def get_history(limit: int = 100) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM scan_history ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_scan_by_id(scan_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM scan_history WHERE id=?", (scan_id,)
        ).fetchone()
    if row:
        d = dict(row)
        d["items"] = json.loads(d.get("items_json", "[]"))
        return d
    return None


def get_stats() -> Dict[str, Any]:
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM scan_history").fetchone()[0]
        suspicious = conn.execute(
            "SELECT COUNT(*) FROM scan_history WHERE status != 'ЧИСТО'"
        ).fetchone()[0]
        by_game = conn.execute(
            "SELECT game, COUNT(*) as cnt FROM scan_history GROUP BY game"
        ).fetchall()
    return {
        "total_scans": total,
        "suspicious_scans": suspicious,
        "clean_scans": total - suspicious,
        "by_game": {row["game"]: row["cnt"] for row in by_game}
    }

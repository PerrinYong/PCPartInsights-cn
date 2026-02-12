import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS parts (
  opendb_id TEXT PRIMARY KEY,
  source_layer TEXT,
  category TEXT,
  name TEXT,
  manufacturer TEXT,
  series TEXT,
  variant TEXT,
  part_numbers_json TEXT,
  path TEXT
);

CREATE INDEX IF NOT EXISTS idx_parts_category ON parts(category);
CREATE INDEX IF NOT EXISTS idx_parts_manufacturer ON parts(manufacturer);
CREATE INDEX IF NOT EXISTS idx_parts_name ON parts(name);
"""


def load_records(index_json_path: Path) -> List[Dict[str, Any]]:
    with index_json_path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        return payload["records"]
    if isinstance(payload, list):
        return payload
    return []


def build_sqlite(index_json_path: Path, sqlite_path: Path) -> Dict[str, int]:
    records = load_records(index_json_path)
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(sqlite_path))
    try:
        conn.executescript(SCHEMA_SQL)
        conn.execute("DELETE FROM parts")

        rows = [to_row(r) for r in records]
        conn.executemany(
            """
            INSERT OR REPLACE INTO parts(
              opendb_id, source_layer, category, name, manufacturer, series, variant, part_numbers_json, path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()

        cur = conn.execute("SELECT COUNT(*) FROM parts")
        count = int(cur.fetchone()[0])
        return {"records": count}
    finally:
        conn.close()


def to_row(record: Dict[str, Any]) -> Iterable[Any]:
    return (
        str(record.get("opendb_id", "")),
        str(record.get("source_layer", "")),
        str(record.get("category", "")),
        str(record.get("name", "")),
        _to_nullable_text(record.get("manufacturer")),
        _to_nullable_text(record.get("series")),
        _to_nullable_text(record.get("variant")),
        json.dumps(record.get("part_numbers", []) or [], ensure_ascii=False),
        str(record.get("path", "")),
    )


def _to_nullable_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None

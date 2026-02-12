import json
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings


class ProductCatalogService:
    def list_parts(
        self,
        category: Optional[str],
        q: Optional[str],
        page: int,
        page_size: int,
    ) -> Tuple[List[Dict[str, Any]], int]:
        conn = self._connect_readonly()
        if conn is None:
            return [], 0

        try:
            where_parts: List[str] = []
            params: List[Any] = []

            if category:
                where_parts.append("LOWER(category) = LOWER(?)")
                params.append(category)

            if q:
                where_parts.append("(LOWER(name) LIKE LOWER(?) OR LOWER(manufacturer) LIKE LOWER(?) OR LOWER(opendb_id) LIKE LOWER(?))")
                wildcard = "%{}%".format(q)
                params.extend([wildcard, wildcard, wildcard])

            where_sql = ""
            if where_parts:
                where_sql = " WHERE " + " AND ".join(where_parts)

            count_sql = "SELECT COUNT(*) FROM parts{}".format(where_sql)
            total = int(conn.execute(count_sql, params).fetchone()[0])

            offset = (page - 1) * page_size
            list_sql = (
                "SELECT opendb_id, source_layer, category, name, manufacturer, series, variant "
                "FROM parts{} ORDER BY name ASC LIMIT ? OFFSET ?"
            ).format(where_sql)
            rows = conn.execute(list_sql, params + [page_size, offset]).fetchall()

            items = [
                {
                    "opendb_id": r[0],
                    "source_layer": r[1],
                    "category": r[2],
                    "name": r[3],
                    "manufacturer": r[4],
                    "series": r[5],
                    "variant": r[6],
                }
                for r in rows
            ]
            return items, total
        finally:
            conn.close()

    def get_part(self, product_id: str) -> Optional[Dict[str, Any]]:
        conn = self._connect_readonly()
        if conn is None:
            return None

        try:
            row = conn.execute(
                "SELECT opendb_id, source_layer, category, name, manufacturer, series, variant, part_numbers_json, path "
                "FROM parts WHERE opendb_id = ?",
                [product_id],
            ).fetchone()
            if row is None:
                return None

            return {
                "opendb_id": row[0],
                "source_layer": row[1],
                "category": row[2],
                "name": row[3],
                "manufacturer": row[4],
                "series": row[5],
                "variant": row[6],
                "part_numbers": _safe_json_list(row[7]),
                "path": row[8],
            }
        finally:
            conn.close()

    def _connect_readonly(self) -> Optional[sqlite3.Connection]:
        sqlite_path = settings.resolve_product_sqlite()
        if sqlite_path is None:
            return None

        uri = "file:{}?mode=ro".format(str(sqlite_path).replace("\\", "/"))
        return sqlite3.connect(uri, uri=True)


def _safe_json_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        try:
            payload = json.loads(value)
            if isinstance(payload, list):
                return [str(x) for x in payload]
        except Exception:
            return []
    return []


catalog_service = ProductCatalogService()

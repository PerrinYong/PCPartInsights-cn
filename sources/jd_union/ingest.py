import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .apis import goods_jingfen_query
from .client import JdUnionClient, JdUnionConfig


def ingest_jingfen_to_paths(
    raw_dir: Path,
    normalized_dir: Path,
    elite_id: int,
    page_index: int,
    page_size: int,
) -> Dict[str, Any]:
    config = JdUnionConfig.from_env()
    client = JdUnionClient(config)
    payload = goods_jingfen_query(
        client,
        elite_id=elite_id,
        page_index=page_index,
        page_size=page_size,
    )

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_base = "jingfen_e{}_p{}_{}".format(elite_id, page_index, ts)

    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)

    raw_path = raw_dir / (file_base + ".json")
    with raw_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    candidates = extract_candidates(payload)
    normalized = {
        "source": "jd_union",
        "method": "jd.union.open.goods.jingfen.query",
        "elite_id": elite_id,
        "page_index": page_index,
        "page_size": page_size,
        "captured_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "candidates": candidates,
    }

    normalized_path = normalized_dir / (file_base + ".normalized.json")
    with normalized_path.open("w", encoding="utf-8") as f:
        json.dump(normalized, f, ensure_ascii=False, indent=2)

    return {
        "raw_snapshot_path": str(raw_path),
        "normalized_path": str(normalized_path),
        "extracted_candidates": len(candidates),
    }


def extract_candidates(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    product_rows = _collect_product_like_rows(payload)
    out: List[Dict[str, Any]] = []
    for row in product_rows:
        channel_sku = _pick_text(row, ["skuId", "sku_id", "wareId", "id"])
        title = _pick_text(row, ["skuName", "goodsName", "name", "wareName"])
        brand = _pick_text(row, ["brandName", "brand", "owner"])
        category_hint = _pick_text(row, ["cidName", "categoryInfo", "categoryName"])

        if not channel_sku and not title:
            continue

        evidence_hash = hashlib.sha256(
            json.dumps(row, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        out.append(
            {
                "channel": "jd_union",
                "channel_sku": channel_sku,
                "title": title,
                "brand": brand,
                "category_hint": category_hint,
                "evidence_hash": evidence_hash,
            }
        )

    dedup: Dict[str, Dict[str, Any]] = {}
    for item in out:
        key = (item.get("channel_sku") or "") + "|" + (item.get("title") or "")
        dedup[key] = item
    return list(dedup.values())


def _collect_product_like_rows(node: Any) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    if isinstance(node, list):
        for item in node:
            if isinstance(item, dict) and _looks_like_product(item):
                result.append(item)
            result.extend(_collect_product_like_rows(item))
        return result

    if isinstance(node, dict):
        if _looks_like_product(node):
            result.append(node)
        for value in node.values():
            result.extend(_collect_product_like_rows(value))
        return result

    return result


def _looks_like_product(row: Dict[str, Any]) -> bool:
    keys = set(row.keys())
    product_markers = {"skuId", "skuName", "goodsName", "priceInfo", "commissionInfo", "imageInfo"}
    return len(keys & product_markers) >= 2


def _pick_text(row: Dict[str, Any], keys: List[str]) -> str:
    for key in keys:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, dict):
            nested = value.get("name") or value.get("title")
            if isinstance(nested, str) and nested.strip():
                return nested.strip()
    return ""

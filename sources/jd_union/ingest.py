import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .apis import goods_jingfen_query, goods_query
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
    listings = extract_listings(payload)
    offers = extract_offers(payload, listings)
    normalized = {
        "source": "jd_union",
        "method": "jd.union.open.goods.jingfen.query",
        "elite_id": elite_id,
        "page_index": page_index,
        "page_size": page_size,
        "captured_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "listings": listings,
        "offers": offers,
        "candidates": candidates,
    }

    normalized_path = normalized_dir / (file_base + ".normalized.json")
    with normalized_path.open("w", encoding="utf-8") as f:
        json.dump(normalized, f, ensure_ascii=False, indent=2)

    return {
        "raw_snapshot_path": str(raw_path),
        "normalized_path": str(normalized_path),
        "method": "jd.union.open.goods.jingfen.query",
        "listings": len(listings),
        "offers": len(offers),
        "extracted_candidates": len(candidates),
    }


def ingest_goods_query_to_paths(
    raw_dir: Path,
    normalized_dir: Path,
    keyword: str,
    page_index: int,
    page_size: int,
) -> Dict[str, Any]:
    config = JdUnionConfig.from_env()
    client = JdUnionClient(config)
    payload = goods_query(
        client,
        keyword=keyword,
        page_index=page_index,
        page_size=page_size,
    )

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_keyword = "".join(ch if ch.isalnum() else "_" for ch in keyword)[:24] or "kw"
    file_base = "goodsq_{}_p{}_{}".format(safe_keyword, page_index, ts)

    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)

    raw_path = raw_dir / (file_base + ".json")
    with raw_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    candidates = extract_candidates(payload)
    listings = extract_listings(payload)
    offers = extract_offers(payload, listings)
    normalized = {
        "source": "jd_union",
        "method": "jd.union.open.goods.query",
        "keyword": keyword,
        "page_index": page_index,
        "page_size": page_size,
        "captured_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "listings": listings,
        "offers": offers,
        "candidates": candidates,
    }

    normalized_path = normalized_dir / (file_base + ".normalized.json")
    with normalized_path.open("w", encoding="utf-8") as f:
        json.dump(normalized, f, ensure_ascii=False, indent=2)

    return {
        "raw_snapshot_path": str(raw_path),
        "normalized_path": str(normalized_path),
        "method": "jd.union.open.goods.query",
        "keyword": keyword,
        "listings": len(listings),
        "offers": len(offers),
        "extracted_candidates": len(candidates),
    }


def extract_candidates(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    product_rows = _collect_product_like_rows(payload)
    out: List[Dict[str, Any]] = []
    for row in product_rows:
        channel_sku = _pick_text(
            row, ["skuId", "sku_id", "wareId", "itemId", "spuid", "id"]
        )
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


def extract_listings(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    product_rows = _collect_product_like_rows(payload)
    out: Dict[str, Dict[str, Any]] = {}
    for row in product_rows:
        channel_sku = _pick_text(
            row, ["skuId", "sku_id", "wareId", "itemId", "spuid", "id"]
        )
        title = _pick_text(row, ["skuName", "goodsName", "name", "wareName"])
        brand = _pick_text(row, ["brandName", "brand", "owner"])
        category_hint = _pick_text(row, ["cidName", "categoryName"])
        shop_name = _pick_shop_name(row)

        if not channel_sku and not title:
            continue

        listing_id = _listing_id("jd_union", channel_sku, shop_name)
        evidence_hash = hashlib.sha256(
            json.dumps(row, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        out[listing_id] = {
            "listing_id": listing_id,
            "channel": "jd_union",
            "channel_sku": channel_sku,
            "title": title,
            "brand": brand,
            "category_hint": category_hint,
            "shop_name": shop_name,
            "evidence_hash": evidence_hash,
        }

    return list(out.values())


def extract_offers(
    payload: Dict[str, Any], listings: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    by_key: Dict[str, str] = {}
    for listing in listings:
        key = (listing.get("channel_sku") or "") + "|" + (listing.get("title") or "")
        by_key[key] = str(listing.get("listing_id") or "")

    product_rows = _collect_product_like_rows(payload)
    out: Dict[str, Dict[str, Any]] = {}
    captured_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for row in product_rows:
        channel_sku = _pick_text(
            row, ["skuId", "sku_id", "wareId", "itemId", "spuid", "id"]
        )
        title = _pick_text(row, ["skuName", "goodsName", "name", "wareName"])
        key = channel_sku + "|" + title
        listing_id = by_key.get(key)
        if not listing_id:
            continue

        price_info = (
            row.get("priceInfo") if isinstance(row.get("priceInfo"), dict) else {}
        )
        if not isinstance(price_info, dict):
            price_info = {}
        base_price = _pick_float(price_info, ["lowestPrice", "price", "lowest_price"])
        final_price = _pick_float(price_info, ["lowestCouponPrice", "lowest_price"])
        if final_price is None:
            final_price = base_price

        commission_info = (
            row.get("commissionInfo")
            if isinstance(row.get("commissionInfo"), dict)
            else {}
        )
        if not isinstance(commission_info, dict):
            commission_info = {}
        commission_share = _pick_float(
            commission_info, ["commissionShare", "couponCommissionShare"]
        )

        promo_hint = _pick_text(price_info, ["lowestPriceType"])
        stock_status = _pick_text(row, ["inOrderCount30Days", "inOrderCount30DaysSku"])

        out[listing_id] = {
            "listing_id": listing_id,
            "captured_at": captured_at,
            "currency": "CNY",
            "base_price": base_price,
            "final_price": final_price,
            "promo_hint": promo_hint,
            "stock_status": stock_status,
            "commission_share": commission_share,
        }

    return list(out.values())


def _collect_product_like_rows(node: Any) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []

    if isinstance(node, str):
        text = node.strip()
        if text.startswith("{") or text.startswith("["):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return result
            return _collect_product_like_rows(parsed)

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
    product_markers = {
        "skuId",
        "skuName",
        "goodsName",
        "priceInfo",
        "commissionInfo",
        "imageInfo",
    }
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


def _pick_shop_name(row: Dict[str, Any]) -> str:
    shop_info = row.get("shopInfo")
    if isinstance(shop_info, dict):
        shop_name = shop_info.get("shopName") or shop_info.get("shop_name")
        if isinstance(shop_name, str) and shop_name.strip():
            return shop_name.strip()
    return _pick_text(row, ["owner", "ownerName", "shopName"])


def _pick_float(row: Dict[str, Any], keys: List[str]) -> Optional[float]:
    for key in keys:
        value = row.get(key)
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            text = value.strip()
            if not text:
                continue
            try:
                return float(text)
            except ValueError:
                continue
    return None


def _listing_id(channel: str, channel_sku: str, shop_name: str) -> str:
    raw = "{}|{}|{}".format(channel, channel_sku, shop_name)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .apis import goods_jingfen_query, goods_query
from .client import JdUnionClient, JdUnionConfig


JINGFEN_PROFILE_ELITES: Dict[str, List[int]] = {
    # broader pool blend for better PC parts coverage
    "pc_core": [1, 10, 15, 22, 24],
    # same as pc_core but kept explicit for future tuning
    "pc_expanded": [1, 10, 15, 22, 24],
    # broad fallback that keeps old behavior semantics near elite=1
    "default": [1],
}

PC_INCLUDE_KEYWORDS: List[str] = [
    "cpu",
    "processor",
    "ryzen",
    "core i",
    "intel",
    "amd",
    "处理器",
    "显卡",
    "gpu",
    "rtx",
    "gtx",
    "radeon",
    "主板",
    "motherboard",
    "chipset",
    "b650",
    "b760",
    "z790",
    "x670",
    "h610",
    "am4",
    "am5",
    "lga1700",
    "内存",
    "内存条",
    "ddr4",
    "ddr5",
    "ssd",
    "nvme",
    "m.2",
    "固态",
    "硬盘",
    "机械硬盘",
    "电源",
    "psu",
    "atx",
    "sfx",
    "机箱",
    "散热",
    "散热器",
    "水冷",
    "风冷",
    "机箱风扇",
    "cpu风扇",
]

PC_CATEGORY_HINT_KEYWORDS: List[str] = [
    "电脑",
    "电脑配件",
    "diy",
    "装机",
    "cpu",
    "显卡",
    "主板",
    "内存",
    "硬盘",
    "固态",
    "机箱",
    "电源",
    "散热",
]

PC_EXCLUDE_KEYWORDS: List[str] = [
    "手机",
    "iphone",
    "安卓",
    "平板",
    "电视",
    "空调",
    "冰箱",
    "洗衣机",
    "扫地机器人",
    "投影仪",
    "耳机",
    "音箱",
    "音响",
    "路由器",
    "键盘",
    "鼠标",
    "显示器",
    "笔记本",
    "整机",
    "整机电脑",
    "主机整机",
    "游戏本",
    "充电器",
    "电源适配器",
    "适配器",
    "数据线",
]

PC_STRONG_SIGNAL_KEYWORDS: List[str] = [
    "ryzen",
    "core i",
    "rtx",
    "gtx",
    "radeon",
    "ddr4",
    "ddr5",
    "nvme",
    "m.2",
    "am4",
    "am5",
    "lga1700",
    "b650",
    "b760",
    "z790",
]

PC_MODEL_REGEX = re.compile(
    r"\b(?:i[3579]-\d{4,5}[a-z]{0,2}|r[3579]\s?\d{4,5}[a-z]{0,2})\b",
    re.IGNORECASE,
)


def resolve_jingfen_profile_elites(profile: str, elite_id: int) -> List[int]:
    key = (profile or "").strip().lower()
    if key in JINGFEN_PROFILE_ELITES:
        return list(JINGFEN_PROFILE_ELITES[key])
    if elite_id > 0:
        return [elite_id]
    return list(JINGFEN_PROFILE_ELITES["default"])


def ingest_jingfen_to_paths(
    raw_dir: Path,
    normalized_dir: Path,
    elite_id: int,
    page_index: int,
    page_size: int,
    max_pages: int = 1,
) -> Dict[str, Any]:
    config = JdUnionConfig.from_env()
    client = JdUnionClient(config)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)

    listing_map: Dict[str, Dict[str, Any]] = {}
    offer_map: Dict[str, Dict[str, Any]] = {}
    candidate_map: Dict[str, Dict[str, Any]] = {}
    raw_paths: List[str] = []

    pages = max(int(max_pages), 1)
    for offset in range(pages):
        current_page = page_index + offset
        payload = goods_jingfen_query(
            client,
            elite_id=elite_id,
            page_index=current_page,
            page_size=page_size,
        )

        file_base = "jingfen_e{}_p{}_{}".format(elite_id, current_page, ts)
        raw_path = raw_dir / (file_base + ".json")
        with raw_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        raw_paths.append(str(raw_path))

        listings = extract_listings(payload)
        offers = extract_offers(payload, listings)
        candidates = extract_candidates(payload)

        for listing in listings:
            listing_id = str(listing.get("listing_id") or "")
            if listing_id:
                listing_map[listing_id] = listing
        for offer in offers:
            listing_id = str(offer.get("listing_id") or "")
            if listing_id:
                offer_map[listing_id] = offer
        for candidate in candidates:
            key = (
                str(candidate.get("channel_sku") or "")
                + "|"
                + str(candidate.get("title") or "")
            ).strip()
            if key:
                candidate_map[key] = candidate

    listings = list(listing_map.values())
    offers = list(offer_map.values())
    candidates = list(candidate_map.values())

    file_base = "jingfen_e{}_p{}_{}".format(elite_id, page_index, ts)
    normalized = {
        "source": "jd_union",
        "method": "jd.union.open.goods.jingfen.query",
        "elite_id": elite_id,
        "page_index": page_index,
        "max_pages": pages,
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
        "raw_snapshot_path": raw_paths[0] if raw_paths else "",
        "raw_snapshot_paths": raw_paths,
        "normalized_path": str(normalized_path),
        "method": "jd.union.open.goods.jingfen.query",
        "elite_id": elite_id,
        "max_pages": pages,
        "listings": len(listings),
        "offers": len(offers),
        "extracted_candidates": len(candidates),
    }


def ingest_jingfen_multi_to_paths(
    raw_dir: Path,
    normalized_dir: Path,
    elite_ids: List[int],
    page_index: int,
    page_size: int,
    pc_only: bool = True,
    max_pages: int = 1,
) -> Dict[str, Any]:
    config = JdUnionConfig.from_env()
    client = JdUnionClient(config)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)

    all_listings: Dict[str, Dict[str, Any]] = {}
    all_offers: Dict[str, Dict[str, Any]] = {}
    all_candidates: Dict[str, Dict[str, Any]] = {}
    raw_paths: List[str] = []
    fetched_elites: List[int] = []

    pages = max(int(max_pages), 1)
    for elite_id in elite_ids:
        for offset in range(pages):
            current_page = page_index + offset
            payload = goods_jingfen_query(
                client,
                elite_id=elite_id,
                page_index=current_page,
                page_size=page_size,
            )
            file_base = "jingfen_e{}_p{}_{}".format(elite_id, current_page, ts)
            raw_path = raw_dir / (file_base + ".json")
            with raw_path.open("w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            raw_paths.append(str(raw_path))

            listings = extract_listings(payload)
            offers = extract_offers(payload, listings)
            candidates = extract_candidates(payload)

            for listing in listings:
                listing_id = str(listing.get("listing_id") or "")
                if listing_id:
                    all_listings[listing_id] = listing
            for offer in offers:
                listing_id = str(offer.get("listing_id") or "")
                if listing_id:
                    all_offers[listing_id] = offer
            for candidate in candidates:
                key = (
                    str(candidate.get("channel_sku") or "")
                    + "|"
                    + str(candidate.get("title") or "")
                ).strip()
                if key:
                    all_candidates[key] = candidate

        fetched_elites.append(int(elite_id))

    merged = {
        "source": "jd_union",
        "method": "jd.union.open.goods.jingfen.query",
        "elite_ids": fetched_elites,
        "page_index": page_index,
        "max_pages": pages,
        "page_size": page_size,
        "captured_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "listings": list(all_listings.values()),
        "offers": list(all_offers.values()),
        "candidates": list(all_candidates.values()),
    }

    if pc_only:
        merged = _filter_pc_only(merged)
        merged["pc_only"] = True
    else:
        merged["pc_only"] = False

    elite_tag = "-".join(str(e) for e in fetched_elites[:8])
    file_base = "jingfen_multi_e{}_p{}_{}".format(elite_tag, page_index, ts)
    normalized_path = normalized_dir / (file_base + ".normalized.json")
    with normalized_path.open("w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    merged_listings = _as_dict_list(merged.get("listings"))
    merged_offers = _as_dict_list(merged.get("offers"))
    merged_candidates = _as_dict_list(merged.get("candidates"))

    return {
        "raw_snapshot_paths": raw_paths,
        "normalized_path": str(normalized_path),
        "method": "jd.union.open.goods.jingfen.query",
        "elite_ids": fetched_elites,
        "pc_only": bool(pc_only),
        "max_pages": pages,
        "listings": len(merged_listings),
        "offers": len(merged_offers),
        "extracted_candidates": len(merged_candidates),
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


def _filter_pc_only(normalized: Dict[str, Any]) -> Dict[str, Any]:
    listings_in = _as_dict_list(normalized.get("listings"))
    offers_in = _as_dict_list(normalized.get("offers"))
    candidates_in = _as_dict_list(normalized.get("candidates"))

    listing_keep: Dict[str, Dict[str, Any]] = {}
    for listing in listings_in:
        title = str(listing.get("title") or "")
        category_hint = str(listing.get("category_hint") or "")
        if _is_pc_related(title=title, category_hint=category_hint):
            listing_id = str(listing.get("listing_id") or "")
            if listing_id:
                listing_keep[listing_id] = listing

    offers_keep = [
        offer
        for offer in offers_in
        if str(offer.get("listing_id") or "") in listing_keep
    ]

    candidates_keep = []
    for candidate in candidates_in:
        title = str(candidate.get("title") or "")
        category_hint = str(candidate.get("category_hint") or "")
        if _is_pc_related(title=title, category_hint=category_hint):
            candidates_keep.append(candidate)

    out = dict(normalized)
    out["listings"] = list(listing_keep.values())
    out["offers"] = offers_keep
    out["candidates"] = candidates_keep
    out["pc_filter"] = {
        "enabled": True,
        "listings_before": len(listings_in),
        "listings_after": len(out["listings"]),
        "candidates_before": len(candidates_in),
        "candidates_after": len(out["candidates"]),
    }
    return out


def _is_pc_related(title: str, category_hint: str) -> bool:
    merged_text = "{} {}".format(title or "", category_hint or "")
    text = merged_text.lower()
    category_text = (category_hint or "").lower()

    include_hit = any(token in text for token in PC_INCLUDE_KEYWORDS)
    category_hit = any(token in category_text for token in PC_CATEGORY_HINT_KEYWORDS)
    if not include_hit and not category_hit:
        return False

    has_strong_signal = any(token in text for token in PC_STRONG_SIGNAL_KEYWORDS)
    has_model_signal = bool(PC_MODEL_REGEX.search(text))
    exclude_hit = any(token in text for token in PC_EXCLUDE_KEYWORDS)
    if exclude_hit and not (has_strong_signal or has_model_signal):
        return False

    return True


def _as_dict_list(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in value:
        if isinstance(item, dict):
            out.append(item)
    return out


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
            "buy_url": _pick_buy_url(row),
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


def _pick_buy_url(row: Dict[str, Any]) -> str:
    candidate = _pick_text(
        row,
        [
            "materialUrl",
            "material_url",
            "url",
            "itemUrl",
            "promotionUrl",
            "couponLink",
            "clickURL",
        ],
    )
    if candidate.startswith("http://") or candidate.startswith("https://"):
        return candidate
    return ""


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

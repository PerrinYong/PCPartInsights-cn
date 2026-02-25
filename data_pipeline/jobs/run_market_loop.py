import argparse
import hashlib
import json
import sqlite3
import os
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def run() -> None:
    parser = argparse.ArgumentParser(description="Run M1 market minimum closed loop")
    parser.add_argument("--day", default=datetime.now().strftime("%Y%m%d"))
    parser.add_argument("--product-sqlite", default="")
    parser.add_argument("--normalized-dir", default="")
    parser.add_argument("--mapping-threshold", type=float, default=0.85)
    parser.add_argument("--min-samples-per-product", type=int, default=2)
    parser.add_argument("--output-root", default="")
    args = parser.parse_args()

    day = args.day
    normalized_dir = (
        Path(args.normalized_dir)
        if args.normalized_dir
        else REPO_ROOT / "market_facts" / "normalized" / "jd_union" / day
    )
    product_sqlite = _resolve_product_sqlite(args.product_sqlite)

    loop_result = run_market_loop(
        day=day,
        normalized_dir=normalized_dir,
        product_sqlite=product_sqlite,
        mapping_threshold=args.mapping_threshold,
        min_samples_per_product=max(args.min_samples_per_product, 1),
        output_root=Path(args.output_root)
        if args.output_root
        else (REPO_ROOT / "market_facts"),
    )
    print(json.dumps(loop_result, ensure_ascii=False, indent=2))


def run_market_loop(
    day: str,
    normalized_dir: Path,
    product_sqlite: Path,
    mapping_threshold: float = 0.85,
    min_samples_per_product: int = 2,
    output_root: Optional[Path] = None,
    normalized_files: Optional[List[Path]] = None,
) -> Dict[str, Any]:
    if normalized_files is not None:
        files = [p for p in normalized_files if p.exists()]
    else:
        files = (
            sorted(normalized_dir.glob("*.normalized.json"))
            if normalized_dir.exists()
            else []
        )
    listings: Dict[str, Dict[str, Any]] = {}
    offers: Dict[str, Dict[str, Any]] = {}
    candidates: Dict[str, Dict[str, Any]] = {}

    for file_path in files:
        payload = _read_json(file_path)
        for listing in _as_list(payload.get("listings")):
            listing_id = str(listing.get("listing_id") or "")
            if listing_id:
                listings[listing_id] = listing
        for offer in _as_list(payload.get("offers")):
            listing_id = str(offer.get("listing_id") or "")
            if listing_id:
                offers[listing_id] = offer
        for candidate in _as_list(payload.get("candidates")):
            key = (
                str(candidate.get("channel_sku") or "")
                + "|"
                + str(candidate.get("title") or "")
            ).strip()
            if key:
                candidates[key] = candidate

    mappings, review_queue = _resolve_mappings(
        list(listings.values()), product_sqlite, mapping_threshold
    )
    accepted_mappings = [
        m
        for m in mappings
        if m.get("product_id")
        and float(m.get("confidence") or 0.0) >= mapping_threshold
    ]
    provisional_mappings = [
        m
        for m in mappings
        if m.get("product_id") and float(m.get("confidence") or 0.0) < mapping_threshold
    ]
    aggregates = _daily_aggregate(
        accepted_mappings,
        offers,
        min_samples_per_product=max(int(min_samples_per_product), 1),
    )
    candidate_result = _candidate_feedback(candidates, mappings, listings)
    report = _build_daily_report(
        day,
        mappings,
        accepted_mappings,
        provisional_mappings,
        review_queue,
        candidate_result,
        aggregates,
        mapping_threshold,
        max(int(min_samples_per_product), 1),
    )

    output_base = (
        output_root if output_root is not None else (REPO_ROOT / "market_facts")
    )
    mapping_dir = output_base / "mapping" / "jd_union" / day
    review_dir = output_base / "review_queue" / "jd_union" / day
    report_dir = output_base / "reports" / day
    promotion_dir = output_base / "promotion_candidates" / day

    mapping_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    promotion_dir.mkdir(parents=True, exist_ok=True)

    mapping_path = mapping_dir / "mapping.json"
    review_path = review_dir / "review_queue.json"
    report_path = report_dir / "daily_report.json"
    promotion_path = promotion_dir / "promotion_candidate_set.json"

    _write_json(
        mapping_path, {"day": day, "resolver_version": "m1-v1", "items": mappings}
    )
    _write_json(review_path, {"day": day, "items": review_queue})
    _write_json(report_path, report)
    _write_json(promotion_path, candidate_result)

    return {
        "day": day,
        "normalized_files": len(files),
        "listings": len(listings),
        "offers": len(offers),
        "mappings": len(mappings),
        "accepted_mappings": len(accepted_mappings),
        "provisional_mappings": len(provisional_mappings),
        "review_queue": len(review_queue),
        "report_path": str(report_path),
        "mapping_path": str(mapping_path),
        "review_path": str(review_path),
        "promotion_path": str(promotion_path),
    }


def _resolve_product_sqlite(explicit_path: str) -> Path:
    if explicit_path:
        path = Path(explicit_path)
        if path.exists():
            return path
        raise FileNotFoundError("product sqlite not found: {}".format(path))

    data_root = Path(os.getenv("PCFACTS_DATA_ROOT", str(REPO_ROOT / "var" / "pcfacts")))
    current = data_root / "CURRENT"
    if current.exists():
        release_id = current.read_text(encoding="utf-8").strip()
        candidate = data_root / "releases" / release_id / "product_facts.sqlite"
        if candidate.exists():
            return candidate

    releases_dir = data_root / "releases"
    if releases_dir.exists():
        entries = sorted(
            [p for p in releases_dir.iterdir() if p.is_dir()], reverse=True
        )
        for entry in entries:
            candidate = entry / "product_facts.sqlite"
            if candidate.exists():
                return candidate

    raise FileNotFoundError("no product_facts.sqlite found under var/pcfacts/releases")


def _resolve_mappings(
    listings: List[Dict[str, Any]],
    product_sqlite: Path,
    threshold: float,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    conn = sqlite3.connect(str(product_sqlite))
    try:
        part_number_index: Dict[str, List[str]] = {}
        category_rows = conn.execute(
            "SELECT opendb_id, category, name, manufacturer, part_numbers_json FROM parts"
        ).fetchall()

        for row in category_rows:
            opendb_id = str(row[0] or "")
            part_numbers = _parse_part_numbers(row[4])
            for pn in part_numbers:
                key = pn.lower()
                part_number_index.setdefault(key, []).append(opendb_id)

        mappings: List[Dict[str, Any]] = []
        review_queue: List[Dict[str, Any]] = []

        for listing in sorted(listings, key=lambda x: str(x.get("listing_id") or "")):
            listing_id = str(listing.get("listing_id") or "")
            channel_sku = str(listing.get("channel_sku") or "").strip()
            title = str(listing.get("title") or "").strip()
            brand = str(listing.get("brand") or "").strip()
            category_hint = str(listing.get("category_hint") or "").strip()

            matched_product_id: Optional[str] = None
            confidence = 0.0
            evidence: Dict[str, Any] = {}

            if channel_sku and channel_sku.lower() in part_number_index:
                matched_ids = part_number_index[channel_sku.lower()]
                if len(matched_ids) == 1:
                    matched_product_id = matched_ids[0]
                    confidence = 0.98
                    evidence = {
                        "match_type": "part_number_exact",
                        "channel_sku": channel_sku,
                    }
                else:
                    matched_product_id = None
                    confidence = 0.0
                    evidence = {
                        "match_type": "part_number_ambiguous",
                        "channel_sku": channel_sku,
                        "matched_candidates": matched_ids[:5],
                    }
            else:
                candidate = _title_lookup(conn, title, brand, category_hint)
                if candidate is not None:
                    matched_product_id = candidate["opendb_id"]
                    confidence = candidate["confidence"]
                    evidence = {
                        "match_type": "title_like",
                        "matched_name": candidate["name"],
                        "matched_category": candidate["category"],
                        "brand_hint": brand,
                    }

            mapping = {
                "listing_id": listing_id,
                "channel": "jd_union",
                "channel_sku": channel_sku,
                "title": title,
                "product_id": matched_product_id,
                "confidence": round(confidence, 3),
                "resolver_version": "m1-v1",
                "evidence": evidence,
            }
            mappings.append(mapping)

            if (matched_product_id is None) or (confidence < threshold):
                review_queue.append(
                    {
                        "listing_id": listing_id,
                        "priority": "P1" if confidence >= 0.5 else "P2",
                        "reason": (
                            "AMBIGUOUS_PART_NUMBER"
                            if evidence.get("match_type") == "part_number_ambiguous"
                            else (
                                "UNMAPPED"
                                if matched_product_id is None
                                else "LOW_CONFIDENCE"
                            )
                        ),
                        "confidence": round(confidence, 3),
                        "title": title,
                        "brand": brand,
                        "channel_sku": channel_sku,
                        "category_hint": category_hint,
                    }
                )

        return mappings, review_queue
    finally:
        conn.close()


def _title_lookup(
    conn: sqlite3.Connection,
    title: str,
    brand: str,
    category_hint: str,
) -> Optional[Dict[str, Any]]:
    if not title:
        return None

    title_key = _title_key(title)
    if not title_key:
        return None

    params: List[Any] = ["%{}%".format(title_key)]
    sql = (
        "SELECT opendb_id, category, name, manufacturer FROM parts "
        "WHERE LOWER(name) LIKE LOWER(?)"
    )
    if brand:
        sql += " AND LOWER(COALESCE(manufacturer,'')) LIKE LOWER(?)"
        params.append("%{}%".format(brand.strip()))
    if category_hint:
        sql += " AND LOWER(COALESCE(category,'')) LIKE LOWER(?)"
        params.append("%{}%".format(category_hint.strip()))
    sql += " ORDER BY name ASC LIMIT 5"

    rows = conn.execute(sql, params).fetchall()
    if not rows:
        return None

    best = rows[0]
    confidence = 0.72
    if brand and isinstance(best[3], str) and brand.lower() in best[3].lower():
        confidence += 0.1
    if (
        category_hint
        and isinstance(best[1], str)
        and category_hint.lower() in best[1].lower()
    ):
        confidence += 0.08
    confidence = min(confidence, 0.9)

    return {
        "opendb_id": str(best[0]),
        "category": str(best[1] or ""),
        "name": str(best[2] or ""),
        "confidence": confidence,
    }


def _daily_aggregate(
    mappings: List[Dict[str, Any]],
    offers_by_listing: Dict[str, Dict[str, Any]],
    min_samples_per_product: int,
) -> Dict[str, Any]:
    per_product: Dict[str, List[float]] = {}
    for mapping in mappings:
        product_id = mapping.get("product_id")
        listing_id = str(mapping.get("listing_id") or "")
        if not product_id or not listing_id:
            continue
        offer = offers_by_listing.get(listing_id)
        if not offer:
            continue
        price = offer.get("final_price")
        if not isinstance(price, (int, float)):
            continue
        per_product.setdefault(str(product_id), []).append(float(price))

    products = []
    below_min_samples = 0
    for product_id in sorted(per_product.keys()):
        prices = sorted(per_product[product_id])
        if len(prices) < min_samples_per_product:
            below_min_samples += 1
            continue
        products.append(
            {
                "product_id": product_id,
                "sample_size": len(prices),
                "p10": _percentile(prices, 0.1),
                "p50": _percentile(prices, 0.5),
                "p90": _percentile(prices, 0.9),
            }
        )

    return {
        "products": products,
        "products_with_prices": len(products),
        "products_below_min_samples": below_min_samples,
        "min_samples_per_product": min_samples_per_product,
    }


def _candidate_feedback(
    candidates_by_key: Dict[str, Dict[str, Any]],
    mappings: List[Dict[str, Any]],
    listings_by_id: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    mapping_by_key: Dict[str, Dict[str, Any]] = {}
    for mapping in mappings:
        sku = str(mapping.get("channel_sku") or "")
        title = str(mapping.get("title") or "")
        if sku:
            key = "{}|{}".format(sku, title)
            existing = mapping_by_key.get(key)
            if existing is None or float(mapping.get("confidence") or 0.0) > float(
                existing.get("confidence") or 0.0
            ):
                mapping_by_key[key] = mapping

    promotion_candidates: List[Dict[str, Any]] = []
    review_items: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for key in sorted(candidates_by_key.keys()):
        c = candidates_by_key[key]
        sku = str(c.get("channel_sku") or "")
        title = str(c.get("title") or "")
        brand = str(c.get("brand") or "")
        category_hint = str(c.get("category_hint") or "")
        mapped = mapping_by_key.get("{}|{}".format(sku, title))
        mapped_product_id = mapped.get("product_id") if mapped else None
        listing_id = str(mapped.get("listing_id") or "") if mapped else ""
        listing = listings_by_id.get(listing_id) if listing_id else None
        shop_name = str((listing or {}).get("shop_name") or "")
        trust_tier, trust_score = _source_trust(shop_name)

        title_score = 1.0 if len(title) >= 8 else 0.5
        brand_score = 1.0 if brand else 0.3
        mapped_score = 1.0 if mapped_product_id else 0.0
        sku_score = 1.0 if sku else 0.0
        pc_hint_score = 1.0 if _is_pc_hint(title, category_hint) else 0.0
        score_raw = (
            (title_score * 0.2)
            + (brand_score * 0.15)
            + (mapped_score * 0.35)
            + (sku_score * 0.15)
            + (pc_hint_score * 0.1)
            + (trust_score * 0.05)
        )
        score = round(score_raw, 3)

        item = {
            "candidate_id": "jd_{}".format(
                (sku or hashlib.sha256(title.encode("utf-8")).hexdigest()[:12])
            ),
            "channel_sku": sku,
            "title": title,
            "brand": brand,
            "category_hint": category_hint,
            "evidence_hash": c.get("evidence_hash"),
            "confidence_score": score,
            "mapped_product_id": mapped_product_id,
            "shop_name": shop_name,
            "source_trust_tier": trust_tier,
            "source_trust_score": trust_score,
        }

        if (
            mapped_product_id
            and score >= 0.78
            and trust_tier
            in {
                "self_operated",
                "flagship",
            }
        ):
            item["routing_decision"] = "auto_approve"
            item["decision_codes"] = ["MAPPED_HIGH_CONFIDENCE", "TRUSTED_SOURCE"]
            promotion_candidates.append(item)
        elif (
            _is_pc_hint(title, category_hint)
            and (sku or mapped_product_id)
            and score >= 0.45
        ):
            item["routing_decision"] = "needs_review"
            item["decision_codes"] = ["PC_HINT_REVIEW_REQUIRED"]
            review_items.append(item)
        else:
            item["routing_decision"] = "auto_reject"
            item["decision_codes"] = ["LOW_CONFIDENCE_OR_NON_PC"]
            rejected.append(item)

    return {
        "summary": {
            "total": len(candidates_by_key),
            "auto_approve": len(promotion_candidates),
            "needs_review": len(review_items),
            "auto_reject": len(rejected),
        },
        "promotion_candidate_set": promotion_candidates,
        "promotion_review_queue": review_items,
        "rejected": rejected,
    }


def _is_pc_hint(title: str, category_hint: str) -> bool:
    text = (title + " " + category_hint).lower()
    keywords = [
        "cpu",
        "processor",
        "ryzen",
        "core i",
        "显卡",
        "gpu",
        "rtx",
        "radeon",
        "主板",
        "motherboard",
        "内存",
        "ddr",
        "ssd",
        "nvme",
        "硬盘",
        "电源",
        "psu",
        "机箱",
        "散热",
        "风扇",
    ]
    return any(token in text for token in keywords)


def _build_daily_report(
    day: str,
    mappings: List[Dict[str, Any]],
    accepted_mappings: List[Dict[str, Any]],
    provisional_mappings: List[Dict[str, Any]],
    review_queue: List[Dict[str, Any]],
    candidate_result: Dict[str, Any],
    aggregates: Dict[str, Any],
    mapping_threshold: float,
    min_samples_per_product: int,
) -> Dict[str, Any]:
    confidence_buckets = Counter()
    for mapping in mappings:
        confidence = float(mapping.get("confidence") or 0.0)
        if confidence < 0.3:
            confidence_buckets["0.0-0.3"] += 1
        elif confidence < 0.5:
            confidence_buckets["0.3-0.5"] += 1
        elif confidence < 0.7:
            confidence_buckets["0.5-0.7"] += 1
        elif confidence < 0.85:
            confidence_buckets["0.7-0.85"] += 1
        else:
            confidence_buckets["0.85-1.0"] += 1

    mapped = [m for m in mappings if m.get("product_id")]
    report = {
        "report_date": day,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "resolver_version": "m1-v1",
        "mapping_threshold": mapping_threshold,
        "summary": {
            "listings_total": len(mappings),
            "mapped_total": len(mapped),
            "mapping_rate": round((len(mapped) / len(mappings)), 4)
            if mappings
            else 0.0,
            "accepted_mapped_total": len(accepted_mappings),
            "accepted_mapping_rate": round((len(accepted_mappings) / len(mappings)), 4)
            if mappings
            else 0.0,
            "provisional_mapped_total": len(provisional_mappings),
            "review_queue_total": len(review_queue),
            "candidate_total": int(candidate_result.get("summary", {}).get("total", 0)),
            "candidate_auto_approve": int(
                candidate_result.get("summary", {}).get("auto_approve", 0)
            ),
            "candidate_needs_review": int(
                candidate_result.get("summary", {}).get("needs_review", 0)
            ),
            "min_samples_per_product": min_samples_per_product,
            "products_below_min_samples": int(
                aggregates.get("products_below_min_samples", 0)
            ),
        },
        "confidence_distribution": {
            "0.0-0.3": confidence_buckets.get("0.0-0.3", 0),
            "0.3-0.5": confidence_buckets.get("0.3-0.5", 0),
            "0.5-0.7": confidence_buckets.get("0.5-0.7", 0),
            "0.7-0.85": confidence_buckets.get("0.7-0.85", 0),
            "0.85-1.0": confidence_buckets.get("0.85-1.0", 0),
        },
        "per_product_distribution": aggregates.get("products", []),
    }
    return report


def _percentile(sorted_values: List[float], p: float) -> Optional[float]:
    if not sorted_values:
        return None
    idx = int(round((len(sorted_values) - 1) * p))
    idx = max(0, min(idx, len(sorted_values) - 1))
    return round(float(sorted_values[idx]), 4)


def _parse_part_numbers(raw: Any) -> List[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return []
    else:
        loaded = raw
    if isinstance(loaded, list):
        out = []
        for item in loaded:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
            elif isinstance(item, (int, float)):
                out.append(str(item))
        return out
    return []


def _title_key(text: str) -> str:
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return ""
    # prefer first token with digits (common model token), fallback first 16 chars
    tokens = [t for t in cleaned.replace("/", " ").replace("-", " ").split(" ") if t]
    for token in tokens:
        has_digit = any(ch.isdigit() for ch in token)
        if has_digit and len(token) >= 3:
            return token[:24]
    return cleaned[:16]


def _source_trust(shop_name: str) -> Tuple[str, float]:
    text = shop_name.strip().lower()
    if not text:
        return "unknown", 0.5
    if "京东自营" in shop_name:
        return "self_operated", 1.0
    if "旗舰店" in shop_name:
        return "flagship", 0.85
    if "专营店" in shop_name or "专卖店" in shop_name:
        return "authorized_store", 0.7
    if "店" in shop_name:
        return "marketplace", 0.6
    return "unknown", 0.5


def _as_list(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in value:
        if isinstance(item, dict):
            out.append(item)
    return out


def _read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        loaded = json.load(f)
    if isinstance(loaded, dict):
        return loaded
    return {}


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    run()

import argparse
import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


CATEGORY_KEYWORDS: List[Tuple[str, List[str]]] = [
    ("PSU", ["psu", "power supply", "电源", "模组电源", "atx3", "atx 3"]),
    ("CPU", ["processor", "ryzen", "core i", "酷睿", "锐龙", "处理器"]),
    ("GPU", ["gpu", "graphics", "rtx", "radeon", "显卡", "图形卡"]),
    ("Motherboard", ["motherboard", "mainboard", "主板"]),
    ("RAM", ["ram", "memory", "ddr", "内存"]),
    ("Storage", ["ssd", "hdd", "nvme", "m.2", "storage", "固态", "硬盘"]),
    ("PCCase", ["case", "chassis", "机箱"]),
    ("CPUCooler", ["cooler", "heatsink", "散热", "风冷", "水冷"]),
    ("CaseFan", ["fan", "风扇"]),
    ("Monitor", ["monitor", "display", "显示器"]),
    ("Keyboard", ["keyboard", "键盘"]),
    ("Mouse", ["mouse", "鼠标"]),
    ("NetworkCard", ["network", "nic", "网卡"]),
    ("SoundCard", ["sound card", "声卡"]),
    ("Headphones", ["headphone", "耳机"]),
    ("Microphone", ["microphone", "麦克风"]),
    ("Speaker", ["speaker", "音箱"]),
    ("CaptureCard", ["capture", "采集卡"]),
    ("Webcam", ["webcam", "camera", "摄像头"]),
    ("ThermalCompound", ["thermal", "paste", "导热"]),
    ("Accessory", ["adapter", "cable", "accessory", "配件"]),
]

PC_CORE_CATEGORIES: Set[str] = {
    "CPU",
    "GPU",
    "Motherboard",
    "RAM",
    "Storage",
    "PSU",
    "PCCase",
    "CPUCooler",
    "CaseFan",
}


def run() -> None:
    parser = argparse.ArgumentParser(
        description="Promote market candidates into buildcores open-db-cn"
    )
    parser.add_argument("--day", default=datetime.now().strftime("%Y%m%d"))
    parser.add_argument("--data-root", default="")
    parser.add_argument("--release-id", default="")
    parser.add_argument("--promotion-path", default="")
    parser.add_argument("--open-db-cn-root", default="")
    parser.add_argument("--open-db-upstream-root", default="")
    parser.add_argument("--max-items", type=int, default=20)
    parser.add_argument("--allow-review-fallback", action="store_true")
    args = parser.parse_args()

    result = update_product_facts_from_market(
        day=args.day,
        data_root=Path(args.data_root) if args.data_root else _default_data_root(),
        release_id=args.release_id,
        promotion_path=Path(args.promotion_path) if args.promotion_path else None,
        open_db_cn_root=(
            Path(args.open_db_cn_root)
            if args.open_db_cn_root
            else (REPO_ROOT / "buildcores-open-db-cn" / "open-db-cn")
        ),
        open_db_upstream_root=(
            Path(args.open_db_upstream_root)
            if args.open_db_upstream_root
            else (REPO_ROOT / "buildcores-open-db-cn" / "open-db-upstream" / "open-db")
        ),
        max_items=max(args.max_items, 0),
        allow_review_fallback=args.allow_review_fallback,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def update_product_facts_from_market(
    day: str,
    data_root: Path,
    release_id: str,
    promotion_path: Optional[Path],
    open_db_cn_root: Path,
    open_db_upstream_root: Path,
    max_items: int,
    allow_review_fallback: bool,
) -> Dict[str, Any]:
    resolved_release_id = release_id or _resolve_release_id(data_root)
    resolved_promotion_path = _resolve_promotion_path(
        day=day,
        data_root=data_root,
        release_id=resolved_release_id,
        explicit_path=promotion_path,
    )

    if resolved_promotion_path is None or not resolved_promotion_path.exists():
        return {
            "day": day,
            "status": "skipped",
            "reason": "promotion_candidate_set not found",
            "promotion_path": str(resolved_promotion_path)
            if resolved_promotion_path
            else "",
        }

    payload = _read_json(resolved_promotion_path)
    auto_items = _as_list(payload.get("promotion_candidate_set"))
    review_items = _as_list(payload.get("promotion_review_queue"))

    selected_items = auto_items
    source_bucket = "promotion_candidate_set"
    if not selected_items and allow_review_fallback:
        selected_items = review_items
        source_bucket = "promotion_review_queue"

    existing_part_numbers, existing_title_keys = _build_existing_indexes(
        open_db_upstream_root=open_db_upstream_root,
        open_db_cn_root=open_db_cn_root,
    )

    schema_root = REPO_ROOT / "buildcores-open-db-cn" / "schemas"
    schema_ok, schema_errors = _validate_schema_paths(schema_root)
    inserted: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []

    for item in selected_items:
        if max_items and len(inserted) >= max_items:
            break

        title = str(item.get("title") or "").strip()
        brand = str(item.get("brand") or "").strip()
        sku = str(item.get("channel_sku") or "").strip()
        mapped_product_id = str(item.get("mapped_product_id") or "").strip()

        if not title:
            skipped.append({"reason": "missing_title", "candidate": item})
            continue

        if not sku:
            skipped.append(
                {
                    "reason": "missing_channel_sku",
                    "title": title,
                    "category_hint": str(item.get("category_hint") or ""),
                }
            )
            continue

        sku_key = sku.lower()
        if sku_key and sku_key in existing_part_numbers:
            skipped.append(
                {
                    "reason": "existing_part_number",
                    "channel_sku": sku,
                    "title": title,
                    "matched": existing_part_numbers[sku_key],
                }
            )
            continue

        title_key = _title_key(title)
        if title_key and title_key in existing_title_keys:
            skipped.append(
                {
                    "reason": "existing_title",
                    "channel_sku": sku,
                    "title": title,
                    "matched": existing_title_keys[title_key],
                }
            )
            continue

        category = _infer_category(
            category_hint=str(item.get("category_hint") or ""),
            title=title,
        )
        if category not in PC_CORE_CATEGORIES:
            skipped.append(
                {
                    "reason": "non_pc_category",
                    "channel_sku": sku,
                    "title": title,
                    "category": category,
                }
            )
            continue

        if not _passes_category_guardrails(category=category, title=title):
            skipped.append(
                {
                    "reason": "failed_category_guardrail",
                    "channel_sku": sku,
                    "title": title,
                    "category": category,
                }
            )
            continue

        if (not mapped_product_id) and float(
            item.get("confidence_score") or 0.0
        ) < 0.65:
            skipped.append(
                {
                    "reason": "low_confidence_unmapped",
                    "channel_sku": sku,
                    "title": title,
                    "confidence_score": item.get("confidence_score"),
                }
            )
            continue

        schema_file = schema_root / f"{category}.schema.json"
        if not schema_file.exists():
            skipped.append(
                {
                    "reason": "schema_missing_for_category",
                    "channel_sku": sku,
                    "title": title,
                    "category": category,
                }
            )
            continue

        opendb_id = str(uuid.uuid4())
        document: Dict[str, Any] = {
            "opendb_id": opendb_id,
            "metadata": {
                "name": title,
            },
        }
        if brand:
            document["metadata"]["manufacturer"] = brand
        if sku:
            document["metadata"]["part_numbers"] = [sku]

        category_dir = open_db_cn_root / category
        category_dir.mkdir(parents=True, exist_ok=True)
        output_path = category_dir / f"{opendb_id}.json"
        _write_json(output_path, document)

        inserted_item = {
            "opendb_id": opendb_id,
            "path": str(output_path),
            "category": category,
            "source_bucket": source_bucket,
            "channel_sku": sku,
            "title": title,
            "brand": brand,
            "confidence_score": item.get("confidence_score"),
            "evidence_hash": item.get("evidence_hash"),
        }
        inserted.append(inserted_item)

        if sku_key:
            existing_part_numbers.setdefault(sku_key, []).append(opendb_id)
        if title_key:
            existing_title_keys.setdefault(title_key, []).append(opendb_id)

    report = {
        "day": day,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "release_id": resolved_release_id,
        "promotion_path": str(resolved_promotion_path),
        "source_bucket": source_bucket,
        "summary": {
            "auto_candidates": len(auto_items),
            "review_candidates": len(review_items),
            "selected_candidates": len(selected_items),
            "inserted": len(inserted),
            "skipped": len(skipped),
            "max_items": max_items,
        },
        "schema_check": {
            "schemas_available": schema_ok,
            "errors": schema_errors,
        },
        "inserted": inserted,
        "skipped": skipped[:200],
    }

    report_path = _resolve_report_path(
        day=day,
        data_root=data_root,
        release_id=resolved_release_id,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(report_path, report)

    return {
        "status": "ok",
        "day": day,
        "release_id": resolved_release_id,
        "promotion_path": str(resolved_promotion_path),
        "report_path": str(report_path),
        "inserted": len(inserted),
        "skipped": len(skipped),
        "open_db_cn_root": str(open_db_cn_root),
    }


def _default_data_root() -> Path:
    return Path(os.getenv("PCFACTS_DATA_ROOT", str(REPO_ROOT / "var" / "pcfacts")))


def _resolve_release_id(data_root: Path) -> str:
    current_path = data_root / "CURRENT"
    if current_path.exists():
        text = current_path.read_text(encoding="utf-8").strip()
        if text:
            return text
    return ""


def _resolve_promotion_path(
    day: str,
    data_root: Path,
    release_id: str,
    explicit_path: Optional[Path],
) -> Optional[Path]:
    if explicit_path is not None:
        return explicit_path

    if release_id:
        path = (
            data_root
            / "releases"
            / release_id
            / "market_facts"
            / "promotion_candidates"
            / day
            / "promotion_candidate_set.json"
        )
        if path.exists():
            return path

    fallback = (
        REPO_ROOT
        / "market_facts"
        / "promotion_candidates"
        / day
        / "promotion_candidate_set.json"
    )
    return fallback


def _resolve_report_path(day: str, data_root: Path, release_id: str) -> Path:
    if release_id:
        return (
            data_root
            / "releases"
            / release_id
            / "market_facts"
            / "reports"
            / day
            / "product_facts_feedback_report.json"
        )
    return (
        REPO_ROOT
        / "market_facts"
        / "reports"
        / day
        / "product_facts_feedback_report.json"
    )


def _build_existing_indexes(
    open_db_upstream_root: Path,
    open_db_cn_root: Path,
) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    part_numbers: Dict[str, List[str]] = {}
    title_keys: Dict[str, List[str]] = {}

    for source in (open_db_upstream_root, open_db_cn_root):
        if not source.exists():
            continue
        for category_dir in sorted([p for p in source.iterdir() if p.is_dir()]):
            for file_path in category_dir.glob("*.json"):
                data = _read_json(file_path)
                opendb_id = str(data.get("opendb_id") or "")
                raw_metadata = data.get("metadata")
                metadata: Dict[str, Any] = (
                    raw_metadata if isinstance(raw_metadata, dict) else {}
                )
                name = str(metadata.get("name") or "").strip()
                part_list = metadata.get("part_numbers")

                if name:
                    key = _title_key(name)
                    if key:
                        title_keys.setdefault(key, []).append(opendb_id)

                if isinstance(part_list, list):
                    for part_number in part_list:
                        if isinstance(part_number, str) and part_number.strip():
                            part_numbers.setdefault(
                                part_number.strip().lower(), []
                            ).append(opendb_id)

    return part_numbers, title_keys


def _validate_schema_paths(schema_root: Path) -> Tuple[bool, List[str]]:
    if not schema_root.exists() or not schema_root.is_dir():
        return False, ["schema directory missing"]
    required = [
        "CPU.schema.json",
        "GPU.schema.json",
        "RAM.schema.json",
        "Storage.schema.json",
    ]
    missing = [name for name in required if not (schema_root / name).exists()]
    return len(missing) == 0, missing


def _infer_category(category_hint: str, title: str) -> str:
    text = (category_hint + " " + title).lower()
    for category, keywords in CATEGORY_KEYWORDS:
        for keyword in keywords:
            if _keyword_match(text, keyword.lower()):
                return category
    return "Accessory"


def _keyword_match(text: str, keyword: str) -> bool:
    if any(ord(ch) > 127 for ch in keyword):
        return keyword in text

    if " " in keyword:
        return keyword in text

    normalized = "".join(ch if ch.isalnum() else " " for ch in text)
    tokens = [tok for tok in normalized.split() if tok]
    return keyword in tokens


def _passes_category_guardrails(category: str, title: str) -> bool:
    text = title.lower()
    if category == "PSU":
        positive = ["atx", "pcie", "额定", "模组", "全模", "金牌", "白金", "电源"]
        negative = ["充电器", "适配器", "type-c", "手机", "笔记本", "车载"]
        has_positive = any(token in text for token in positive)
        has_negative = any(token in text for token in negative)
        return has_positive and (not has_negative)

    if category == "CPU":
        return any(
            token in text for token in ["ryzen", "core", "xeon", "处理器", "cpu"]
        )

    if category == "GPU":
        return any(
            token in text for token in ["rtx", "radeon", "显卡", "gpu", "graphics"]
        )

    if category == "CaseFan":
        return any(token in text for token in ["风扇", "fan"])

    return True


def _title_key(text: str) -> str:
    cleaned = " ".join(text.strip().lower().split())
    return cleaned[:80]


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
        payload = json.load(f)
    if isinstance(payload, dict):
        return payload
    return {}


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    run()

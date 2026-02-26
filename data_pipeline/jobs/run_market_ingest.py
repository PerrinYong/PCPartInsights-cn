import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sources.jd_union.ingest import (
    ingest_goods_query_to_paths,
    ingest_jingfen_multi_to_paths,
    ingest_jingfen_to_paths,
    resolve_jingfen_profile_elites,
)
from data_pipeline.jobs.run_market_loop import run_market_loop


def run() -> None:
    parser = argparse.ArgumentParser(description="Run JD Union market ingest")
    parser.add_argument("--elite-id", type=int, default=1)
    parser.add_argument(
        "--ingest-profile",
        default="",
        help="optional jingfen profile (e.g. pc_core) for multi-elite ingest",
    )
    parser.add_argument(
        "--pc-only",
        dest="pc_only",
        action="store_true",
        help="apply PC-related whitelist filter on normalized outputs",
    )
    parser.add_argument(
        "--no-pc-only",
        dest="pc_only",
        action="store_false",
        help="disable PC-related whitelist filter on normalized outputs",
    )
    parser.set_defaults(pc_only=True)
    parser.add_argument(
        "--keyword",
        default="",
        help="optional goods.query keyword; when set, use goods.query instead of jingfen",
    )
    parser.add_argument("--page-index", type=int, default=1)
    parser.add_argument("--page-size", type=int, default=50)
    parser.add_argument(
        "--max-pages",
        type=int,
        default=3,
        help="number of pages to fetch for each queried elite pool",
    )
    parser.add_argument(
        "--min-samples-per-product",
        type=int,
        default=2,
        help="minimum offers per product to include in daily aggregate distribution",
    )
    parser.add_argument(
        "--run-loop",
        action="store_true",
        help="run M1 minimum market loop after ingest",
    )
    parser.add_argument(
        "--product-sqlite", default="", help="optional product_facts.sqlite path"
    )
    args = parser.parse_args()

    repo_root = REPO_ROOT
    day = datetime.now().strftime("%Y%m%d")
    raw_dir = repo_root / "market_facts" / "raw" / "jd_union" / day
    normalized_dir = repo_root / "market_facts" / "normalized" / "jd_union" / day

    if args.keyword.strip():
        result = ingest_goods_query_to_paths(
            raw_dir=raw_dir,
            normalized_dir=normalized_dir,
            keyword=args.keyword.strip(),
            page_index=args.page_index,
            page_size=args.page_size,
        )
    elif args.ingest_profile.strip():
        elite_ids = resolve_jingfen_profile_elites(
            profile=args.ingest_profile.strip(), elite_id=args.elite_id
        )
        result = ingest_jingfen_multi_to_paths(
            raw_dir=raw_dir,
            normalized_dir=normalized_dir,
            elite_ids=elite_ids,
            page_index=args.page_index,
            page_size=args.page_size,
            pc_only=args.pc_only,
            max_pages=max(args.max_pages, 1),
        )
    else:
        result = ingest_jingfen_to_paths(
            raw_dir=raw_dir,
            normalized_dir=normalized_dir,
            elite_id=args.elite_id,
            page_index=args.page_index,
            page_size=args.page_size,
            max_pages=max(args.max_pages, 1),
        )

    if args.run_loop:
        normalized_path = result.get("normalized_path")
        normalized_files = (
            [Path(normalized_path)]
            if isinstance(normalized_path, str) and normalized_path
            else None
        )
        loop_result = run_market_loop(
            day=day,
            normalized_dir=normalized_dir,
            product_sqlite=Path(args.product_sqlite)
            if args.product_sqlite
            else _resolve_product_sqlite(),
            mapping_threshold=0.85,
            min_samples_per_product=max(args.min_samples_per_product, 1),
            normalized_files=normalized_files,
        )
        result["market_loop"] = loop_result

    print(result)


def _resolve_product_sqlite() -> Path:
    data_root = Path(os.getenv("PCFACTS_DATA_ROOT", str(REPO_ROOT / "var" / "pcfacts")))
    current = data_root / "CURRENT"
    if current.exists():
        release_id = current.read_text(encoding="utf-8").strip()
        candidate = data_root / "releases" / release_id / "product_facts.sqlite"
        if candidate.exists():
            return candidate

    releases = data_root / "releases"
    if releases.exists():
        entries = sorted([p for p in releases.iterdir() if p.is_dir()], reverse=True)
        for entry in entries:
            candidate = entry / "product_facts.sqlite"
            if candidate.exists():
                return candidate

    raise FileNotFoundError("no product_facts.sqlite found under var/pcfacts/releases")


if __name__ == "__main__":
    run()

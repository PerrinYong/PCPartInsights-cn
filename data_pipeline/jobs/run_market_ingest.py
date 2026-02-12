import argparse
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sources.jd_union.ingest import ingest_jingfen_to_paths


def run() -> None:
    parser = argparse.ArgumentParser(description="Run JD Union market ingest")
    parser.add_argument("--elite-id", type=int, default=1)
    parser.add_argument("--page-index", type=int, default=1)
    parser.add_argument("--page-size", type=int, default=50)
    args = parser.parse_args()

    repo_root = REPO_ROOT
    day = datetime.now().strftime("%Y%m%d")
    raw_dir = repo_root / "market_facts" / "raw" / "jd_union" / day
    normalized_dir = repo_root / "market_facts" / "normalized" / "jd_union" / day

    result = ingest_jingfen_to_paths(
        raw_dir=raw_dir,
        normalized_dir=normalized_dir,
        elite_id=args.elite_id,
        page_index=args.page_index,
        page_size=args.page_size,
    )
    print(result)


if __name__ == "__main__":
    run()

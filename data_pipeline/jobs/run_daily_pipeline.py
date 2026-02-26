import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from data_pipeline.jobs.build_product_facts_sqlite import build_sqlite
from data_pipeline.jobs.run_market_loop import run_market_loop
from data_pipeline.jobs.update_product_facts_from_market import (
    update_product_facts_from_market,
)
from sources.jd_union.ingest import (
    ingest_jingfen_multi_to_paths,
    ingest_jingfen_to_paths,
    resolve_jingfen_profile_elites,
)


def run() -> None:
    parser = argparse.ArgumentParser(description="Run daily offline pipeline")
    parser.add_argument("--skip-sync", action="store_true")
    parser.add_argument("--skip-market", action="store_true")
    parser.add_argument("--enable-product-feedback", action="store_true")
    parser.add_argument(
        "--market-ingest-profile",
        default="pc_core",
        help="jingfen ingest profile; empty to keep single elite-id mode",
    )
    parser.add_argument(
        "--market-elite-id",
        type=int,
        default=1,
        help="single elite id used when market-ingest-profile is empty",
    )
    parser.add_argument(
        "--market-pc-only",
        dest="market_pc_only",
        action="store_true",
        help="apply PC-only whitelist filter for profile ingest",
    )
    parser.add_argument(
        "--market-no-pc-only",
        dest="market_pc_only",
        action="store_false",
        help="disable PC-only whitelist filter for profile ingest",
    )
    parser.set_defaults(market_pc_only=True)
    parser.add_argument(
        "--market-max-pages",
        type=int,
        default=3,
        help="number of pages to fetch per elite pool during market ingest",
    )
    parser.add_argument(
        "--market-min-samples-per-product",
        type=int,
        default=2,
        help="minimum offers per product for daily aggregate distribution",
    )
    parser.add_argument("--restart-cmd", default="")
    args = parser.parse_args()

    repo_root = REPO_ROOT
    data_root = Path(os.getenv("PCFACTS_DATA_ROOT", str(repo_root / "var" / "pcfacts")))
    releases_dir = data_root / "releases"
    releases_dir.mkdir(parents=True, exist_ok=True)

    release_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    release_dir = releases_dir / release_id
    release_dir.mkdir(parents=True, exist_ok=True)

    steps: List[Dict[str, str]] = []

    if not args.skip_sync:
        _ensure_buildcores_submodule(repo_root)
        sync_script = (
            repo_root / "buildcores-open-db-cn" / "scripts" / "sync_upstream.sh"
        )
        _run_command(["bash", str(sync_script)], cwd=repo_root)
        steps.append({"step": "sync_upstream", "status": "ok"})

    build_script = (
        repo_root / "buildcores-open-db-cn" / "tools" / "build_product_facts.py"
    )
    _run_command(["python", str(build_script)], cwd=repo_root)
    steps.append({"step": "build_product_facts_json", "status": "ok"})

    index_json = (
        repo_root / "buildcores-open-db-cn" / "dist" / "product_facts" / "index.json"
    )
    product_sqlite = release_dir / "product_facts.sqlite"
    product_stats = build_sqlite(index_json_path=index_json, sqlite_path=product_sqlite)
    steps.append({"step": "build_product_facts_sqlite", "status": "ok"})

    market_result = None
    market_loop_result = None
    market_feedback_result = None
    if not args.skip_market:
        day = datetime.now().strftime("%Y%m%d")
        raw_dir = repo_root / "market_facts" / "raw" / "jd_union" / day
        normalized_dir = repo_root / "market_facts" / "normalized" / "jd_union" / day
        normalized_path_for_loop: Path = normalized_dir

        try:
            if args.market_ingest_profile.strip():
                elite_ids = resolve_jingfen_profile_elites(
                    profile=args.market_ingest_profile.strip(),
                    elite_id=args.market_elite_id,
                )
                market_result = ingest_jingfen_multi_to_paths(
                    raw_dir=raw_dir,
                    normalized_dir=normalized_dir,
                    elite_ids=elite_ids,
                    page_index=1,
                    page_size=50,
                    pc_only=args.market_pc_only,
                    max_pages=max(args.market_max_pages, 1),
                )
                normalized_path_text = market_result.get("normalized_path")
                if isinstance(normalized_path_text, str) and normalized_path_text:
                    normalized_path_for_loop = Path(normalized_path_text)
            else:
                market_result = ingest_jingfen_to_paths(
                    raw_dir=raw_dir,
                    normalized_dir=normalized_dir,
                    elite_id=args.market_elite_id,
                    page_index=1,
                    page_size=50,
                    max_pages=max(args.market_max_pages, 1),
                )
            steps.append({"step": "market_ingest_jingfen", "status": "ok"})
        except Exception as e:
            steps.append({"step": "market_ingest_jingfen", "status": f"skipped: {e}"})

        if market_result is not None:
            try:
                market_loop_result = run_market_loop(
                    day=day,
                    normalized_dir=normalized_dir,
                    product_sqlite=product_sqlite,
                    mapping_threshold=0.85,
                    min_samples_per_product=max(
                        args.market_min_samples_per_product,
                        1,
                    ),
                    output_root=release_dir / "market_facts",
                    normalized_files=[normalized_path_for_loop]
                    if normalized_path_for_loop.suffix == ".json"
                    else None,
                )
                steps.append({"step": "market_loop_minimum", "status": "ok"})
            except Exception as e:
                steps.append({"step": "market_loop_minimum", "status": f"skipped: {e}"})

            if args.enable_product_feedback and market_loop_result is not None:
                try:
                    market_feedback_result = update_product_facts_from_market(
                        day=day,
                        data_root=data_root,
                        release_id=release_id,
                        promotion_path=None,
                        open_db_cn_root=(
                            repo_root / "buildcores-open-db-cn" / "open-db-cn"
                        ),
                        open_db_upstream_root=(
                            repo_root
                            / "buildcores-open-db-cn"
                            / "open-db-upstream"
                            / "open-db"
                        ),
                        max_items=20,
                        allow_review_fallback=False,
                    )
                    steps.append({"step": "product_feedback_promote", "status": "ok"})

                    feedback_inserted = int(market_feedback_result.get("inserted", 0))
                    if feedback_inserted > 0:
                        _run_command(["python", str(build_script)], cwd=repo_root)
                        steps.append(
                            {
                                "step": "build_product_facts_json_post_feedback",
                                "status": "ok",
                            }
                        )

                        product_stats = build_sqlite(
                            index_json_path=index_json,
                            sqlite_path=product_sqlite,
                        )
                        steps.append(
                            {
                                "step": "build_product_facts_sqlite_post_feedback",
                                "status": "ok",
                            }
                        )
                except Exception as e:
                    steps.append(
                        {"step": "product_feedback_promote", "status": f"skipped: {e}"}
                    )

    manifest = {
        "release_id": release_id,
        "built_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "product_facts": {
            "sqlite_path": "product_facts.sqlite",
            "records": product_stats.get("records", 0),
        },
        "market": market_result,
        "market_loop": market_loop_result,
        "market_feedback": market_feedback_result,
        "steps": steps,
    }
    with (release_dir / "manifest.json").open("w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    _switch_current(data_root, release_id)

    if args.restart_cmd:
        _run_command(args.restart_cmd.split(" "), cwd=repo_root)

    print("release switched:", release_id)


def _switch_current(data_root: Path, release_id: str) -> None:
    current_path = data_root / "CURRENT"
    temp_path = data_root / "CURRENT.tmp"
    with temp_path.open("w", encoding="utf-8") as f:
        f.write(release_id)
    temp_path.replace(current_path)


def _ensure_buildcores_submodule(repo_root: Path) -> None:
    _run_command(
        ["git", "submodule", "sync", "--recursive"],
        cwd=repo_root,
        timeout_sec=180,
    )
    update_cmd = [
        "git",
        "submodule",
        "update",
        "--init",
        "--recursive",
        "--jobs",
        "4",
        "buildcores-open-db-cn",
    ]
    try:
        _run_command(update_cmd, cwd=repo_root, timeout_sec=600)
    except RuntimeError:
        _run_command(
            ["git", "submodule", "deinit", "-f", "--", "buildcores-open-db-cn"],
            cwd=repo_root,
            timeout_sec=180,
        )
        module_dir = repo_root / "buildcores-open-db-cn"
        if module_dir.exists():
            if module_dir.is_dir():
                import shutil

                shutil.rmtree(module_dir, ignore_errors=True)
            else:
                module_dir.unlink(missing_ok=True)

        git_module_meta = repo_root / ".git" / "modules" / "buildcores-open-db-cn"
        if git_module_meta.exists():
            import shutil

            shutil.rmtree(git_module_meta, ignore_errors=True)

        _run_command(
            ["git", "submodule", "sync", "--recursive"],
            cwd=repo_root,
            timeout_sec=180,
        )
        _run_command(update_cmd, cwd=repo_root, timeout_sec=600)


def _run_command(command: List[str], cwd: Path, timeout_sec: int = 900) -> None:
    env = dict(os.environ)
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd),
            check=False,
            env=env,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(
            "command timeout after {}s: {}".format(timeout_sec, " ".join(command))
        ) from e
    if proc.returncode != 0:
        raise RuntimeError("command failed: {}".format(" ".join(command)))


if __name__ == "__main__":
    run()

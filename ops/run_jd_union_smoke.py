#!/usr/bin/env python3
"""JD Union smoke test for M0.1 step-1.

Usage (PowerShell):
  $env:JD_UNION_APP_KEY="..."
  $env:JD_UNION_APP_SECRET="..."
  python ops/run_jd_union_smoke.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sources.jd_union.apis import category_goods_get, goods_jingfen_query
from sources.jd_union.client import JdUnionClient, JdUnionConfig


def main() -> int:
    config = JdUnionConfig.from_env()
    client = JdUnionClient(config)

    print("[smoke] calling category API...")
    category_resp = category_goods_get(client, parent_id=0)
    print(json.dumps(category_resp, ensure_ascii=False)[:500])

    print("[smoke] calling jingfen API...")
    jingfen_resp = goods_jingfen_query(client, elite_id=1, page_index=1, page_size=10)
    print(json.dumps(jingfen_resp, ensure_ascii=False)[:500])

    print("[smoke] success")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# sources

数据源接入与口径说明。

- 合规优先：优先官方开放平台、联盟/合作渠道。
- 每个 source 必须明确：口径（券后/含税/含运费）、限频、覆盖范围、失败降级策略。

## JD Union（M0.1 Step-1 已落地）

目录：`sources/jd_union/`

- `client.py`：签名、请求、重试、网关错误处理
- `apis.py`：`category.goods.get`、`goods.jingfen.query`、`goods.query` 封装
- `ingest.py`：离线采集落盘（raw/normalized）与候选提取

环境变量：

- `JD_UNION_APP_KEY`（必填）
- `JD_UNION_APP_SECRET`（必填）
- `JD_UNION_ACCESS_TOKEN`（授权接口时必填）
- `JD_UNION_TIMEOUT_SECONDS`（可选，默认20）
- `JD_UNION_MAX_RETRIES`（可选，默认3）
- `JD_UNION_RETRY_BASE_SECONDS`（可选，默认1.0）

快速连通性测试：

```bash
python ops/run_jd_union_smoke.py
```

离线采集（建议生产使用，不走 App API 触发）：

```bash
python data_pipeline/jobs/run_market_ingest.py --elite-id 1 --page-index 1 --page-size 50
```

运行最小闭环（采集后直接做 mapping/review/report）：

```bash
python data_pipeline/jobs/run_market_ingest.py --elite-id 1 --page-index 1 --page-size 50 --run-loop
```

注意：

- 密钥禁止入库。
- 产品事实与市场事实分层，JD接口返回的价格/佣金字段不得直接写入 `open-db-cn`。

# 京东联盟接入与 M1 最小闭环实现说明

本文档说明当前仓库内已落地的京东联盟接入能力与 M1 最小闭环执行方式。

## 1. 安全约束

- `JD_UNION_APP_KEY`、`JD_UNION_APP_SECRET`、`JD_UNION_ACCESS_TOKEN` 只能通过环境变量注入。
- 禁止写入仓库文件、提交到 Git。

示例（Linux）：

```bash
export JD_UNION_APP_KEY="<your_app_key>"
export JD_UNION_APP_SECRET="<your_app_secret>"
export JD_UNION_ACCESS_TOKEN="<your_access_token>"  # 仅授权接口需要
```

## 2. 已实现能力

### 2.1 京东联盟调用层

- `sources/jd_union/client.py`
  - `routerjson` 调用
  - `MD5(secret + sorted(kv) + secret)` 签名
  - GMT+8 时间戳
  - 基础重试与网关错误抛出
- `sources/jd_union/apis.py`
  - `category.goods.get`（非授权）
  - `goods.jingfen.query`（非授权）
  - `goods.query`（授权）

### 2.2 采集与规范化

- `sources/jd_union/ingest.py`
  - raw 快照写入
  - normalized 产出包含：`listings`、`offers`、`candidates`
  - `channel_sku` 抽取补充：`itemId`、`spuid`
- `data_pipeline/jobs/run_market_ingest.py`
  - 支持 `--run-loop`，采集后直接执行 M1 最小闭环
  - 支持 `--keyword` 走 `goods.query` 路径（注意该路径依赖授权 token 有效性）

### 2.3 M1 最小闭环（新增）

- `data_pipeline/jobs/run_market_loop.py`
  - 读取 normalized 输入
  - 计算 `listing -> product_id` 最小映射（带 confidence/evidence）
  - 低置信度与未映射进入 review queue
  - 产出机器日报（mapping 率、置信度分布、按产品价格分位）
  - 产出 product candidate 反馈集（promotion candidate set）

输出路径：

- `market_facts/mapping/jd_union/<YYYYMMDD>/mapping.json`
- `market_facts/review_queue/jd_union/<YYYYMMDD>/review_queue.json`
- `market_facts/reports/<YYYYMMDD>/daily_report.json`
- `market_facts/promotion_candidates/<YYYYMMDD>/promotion_candidate_set.json`

### 2.4 每日流水线串联

- `data_pipeline/jobs/run_daily_pipeline.py`
  - 在 market ingest 后自动执行 `run_market_loop`
  - `manifest.json` 新增 `market_loop` 字段
  - 可选串联 `update_product_facts_from_market`（`--enable-product-feedback`）

### 2.5 市场反哺产品事实（新增）

- `data_pipeline/jobs/update_product_facts_from_market.py`
  - 读取 `promotion_candidate_set.json`
  - 执行门禁：
    - `channel_sku` 必须存在
    - 品类守卫通过（例如 PSU 过滤充电器/适配器）
    - 目标 schema 文件存在
  - 写入 `buildcores-open-db-cn/open-db-cn/<Category>/<uuid>.json`
  - 产出审计报告：`product_facts_feedback_report.json`

## 3. 后端查询接口（新增）

- `GET /api/v1/market/mapping?day=YYYYMMDD`
- `GET /api/v1/market/review-queue?day=YYYYMMDD`
- `GET /api/v1/market/daily-report?day=YYYYMMDD`

对应代码：

- `PCCorner/backend/app/api/v1/market.py`
- `PCCorner/backend/app/services/market_loop_service.py`

## 4. 运行方式

仅跑市场采集 + 最小闭环：

```bash
python data_pipeline/jobs/run_market_ingest.py --elite-id 1 --page-index 1 --page-size 50 --run-loop
```

跑每日全链路：

```bash
python data_pipeline/jobs/run_daily_pipeline.py
```

## 5. 当前边界

- 已完成：最小可执行闭环 + 最小可执行产品写回。
- 待加强：
  - 映射精度与召回（目前为规则起步版）
  - 价格可信分层与异常检测
  - candidate 晋升规则与自动门禁细化

## 6. 最新真实执行结果（本地）

- 已完成真实链路：`run_market_ingest --elite-id 15 --run-loop`。
- 已完成真实写回：`update_product_facts_from_market --day 20260226 ...`。
- 写回结果：新增 `open-db-cn/PSU` 2 条（通过门禁），并输出反馈审计报告。
- 已重建并集索引：`buildcores-open-db-cn/tools/build_product_facts.py` 成功执行。

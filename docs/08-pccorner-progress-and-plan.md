# PCCorner 研发进度、上线判断与后续计划

本文档基于当前仓库代码与脚本现状，给出：

1. 当前功能清单
2. 数据来源与链路
3. 是否达到可线上部署
4. 下一阶段计划（按步骤/检查点）

---

## 1. 当前功能清单（按实现成熟度）

### 1.1 已实现（可运行）

- 后端 FastAPI 基础服务：
  - `GET /health`
  - `GET /api/v1/parts`
  - `GET /api/v1/parts/{product_id}`
  - `POST /api/v1/builds`
  - `GET /api/v1/builds/{build_id}`
  - `POST /api/v1/builds/{build_id}/items`
- 前端 Next.js 页面：
  - `/`
  - `/builder`
  - `/pick/[category]`
  - `/build/[id]`
  - `/build/[id]/prices`
  - `/policy/privacy`、`/policy/terms`、`/about/contact`
- 离线数据流水线：
  - 产品事实构建与 SQLite 快照发布
  - `CURRENT` 指针原子切换
  - 京东联盟离线采集（raw + normalized 输出）
- 运维脚本：
  - `deploy/pccorner_bootstrap.sh`
  - `deploy/pccorner_deploy.sh`
  - `deploy/pccorner_oneclick.sh`（本次新增统一入口）

### 1.2 骨架已在、能力未完成

- `compatibility`：当前返回骨架结构，尚未接入真实规则引擎。
- `prices`：当前返回占位行项目，尚未接入真实商家聚合价格。
- `build` 存储：当前为进程内内存态，不具备持久化能力。
- 市场事实中台：已实现 ingest + normalize + 最小 mapping/review_queue/daily_report。
- 市场反哺产品事实：已实现最小可执行写回（带审计报告），但仍需加强 candidate 质量门禁与品类聚焦。

---

## 2. 数据来源与链路

### 2.1 产品事实来源

- 上游基础层：`buildcores-open-db-cn/open-db-upstream/open-db/`
- 中国增量层：`buildcores-open-db-cn/open-db-cn/`

处理链路：

1. `buildcores-open-db-cn/tools/build_product_facts.py` 生成 `dist/product_facts/index.json`
2. `data_pipeline/jobs/build_product_facts_sqlite.py` 转为 `product_facts.sqlite`
3. `data_pipeline/jobs/run_daily_pipeline.py` 发布到 `releases/<release_id>/`
4. 更新 `${PCFACTS_DATA_ROOT}/CURRENT`

### 2.2 市场事实来源

- 当前主来源：京东联盟 API（`sources/jd_union/`）

处理链路：

1. `data_pipeline/jobs/run_market_ingest.py` 或 `run_daily_pipeline.py`
2. raw 输出到 `market_facts/raw/jd_union/<YYYYMMDD>/`
3. normalized 输出到 `market_facts/normalized/jd_union/<YYYYMMDD>/`
4. `run_market_loop.py` 产出 mapping/review/report/promotion_candidates
5. `update_product_facts_from_market.py` 可将门禁通过的候选写入 `open-db-cn`

---

## 3. 是否可部署到线上

结论分两层：

### 3.1 可上线（MVP 运行层）

可以。当前已具备：

- 后端、前端、systemd、nginx、离线流水线、健康检查的完整部署路径
- 一键脚本可执行首次部署和日常发布

适合上线场景：

- 产品事实浏览与选件流程
- 基础配置单交互演示
- 数据快照驱动的稳定读取服务

### 3.2 尚未达到“功能完备上线”

尚未达到。当前不应对外承诺：

- 真实兼容性判定
- 真实商家价格对比
- 稳定可用的市场洞察日报

---

## 4. 后续计划（按当前进度对齐）

### P1：MVP 可靠性补齐（当前优先）

1. Build 持久化（PostgreSQL）
2. 基础兼容性规则接入（先 CPU/主板/内存）
3. prices API 接入 normalized 市场数据

完成标志：

- 服务重启后 build 可恢复
- 兼容性接口可返回真实问题集
- 价格页可返回可追溯来源的商家报价

### P2：M1 市场事实最小闭环

1. 建立 `listing -> product_id` 最小映射规则
2. 低置信度记录进入待审队列
3. 产出机器可读日报（JSON）

完成标志：

- 连续多日可产出日报
- 报表字段可追溯到 raw/normalized 与规则版本

当前状态（本轮实现后）：

- 已在 `data_pipeline/jobs/run_market_loop.py` 落地最小闭环实现。
- 已在 `run_daily_pipeline.py` 默认串联该闭环步骤。
- 已落地 `update_product_facts_from_market.py`，并完成真实 run 的写回与审计报告。
- 仍需补强：映射召回/精度、异常检测、渠道可信分层、自动晋升误判控制。

### 4.1 最新执行快照（本地真实 run）

- 已执行真实市场采集（jingfen pool）并产出日报。
- 已执行市场反哺写回并更新 `open-db-cn/PSU`（筛选后新增 2 条）。
- 已重建产品并集索引（`build_product_facts.py` 成功）。
- 审计报告可追溯插入与跳过原因（含 `missing_channel_sku`、`non_pc_category`、`failed_category_guardrail`）。

### P3：M2 分布口径与异常检测

1. 引入 P10/P50/P90 + 样本量约束
2. 增加可信分层口径
3. 接入异常检测（暴涨/跳水/疑似错误价）

完成标志：

- 报表可区分“趋势”与“噪声”
- 异常告警具备可解释依据

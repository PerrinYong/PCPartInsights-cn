# 当前工程完整框架与数据流程

本文件描述当前仓库的真实工程框架与端到端流程，覆盖：

- open-db 内容与更新方式
- 京东联盟数据获取方式
- 京东联盟数据输出路径
- App 后端数据获取方式
- App 后端与京东联盟的关系

---

## 1. 工程总体结构

当前工程为单仓多模块结构，核心目录如下：

- `buildcores-open-db-cn/`：产品事实主仓（子仓）
- `sources/`：外部数据源集成（当前已接 JD Union）
- `PCCorner/backend/`：FastAPI 后端
- `PCCorner/frontend/`：Next.js 前端
- `data_pipeline/`：离线数据采集与发布流水线
- `market_facts/`：市场事实数据目录（raw/normalized 等）
- `docs/`：架构、计划、流程文档

---

## 2. open-db 内容与更新方式

### 2.1 open-db 双层内容

`buildcores-open-db-cn` 采用双层产品事实模型：

1) 上游基础层

- 路径：`buildcores-open-db-cn/open-db-upstream/open-db/`
- 来源：`buildcores/buildcores-open-db`（通过 nested submodule 接入）
- 含义：全球基础产品事实（多品类 JSON）

2) 中国增量层

- 路径：`buildcores-open-db-cn/open-db-cn/`
- 来源：中国市场增量补充（人工审核/后续自动晋升）
- 含义：面向中国大陆的缺失型号、命名口径、本地化补齐

并集语义：

- 中国视角产品事实 = `open-db-upstream/open-db` + `open-db-cn`

### 2.2 open-db 更新方式

更新脚本：`buildcores-open-db-cn/scripts/sync_upstream.sh`

- 执行 `git submodule sync -- open-db-upstream`
- 执行 `git submodule update --init --remote open-db-upstream`
- 更新的是子模块指针，不再 merge upstream 到 main

CI 校验：`buildcores-open-db-cn/.github/workflows/sync-upstream.yml`

- 检查 `.gitmodules` 中 `open-db-upstream` 是否存在
- 初始化并递归更新子模块
- 校验 `open-db-upstream/open-db` 路径存在

### 2.3 索引构建

构建脚本：`buildcores-open-db-cn/tools/build_product_facts.py`

- 扫描来源：
  - `open-db-upstream/open-db/*/*.json`
  - `open-db-cn/*/*.json`
- 输出：`buildcores-open-db-cn/dist/product_facts/`
  - `index.json`
  - `index.csv`
  - `stats.json`

---

## 3. 京东联盟数据获取方式

### 3.1 SDK/接口层

代码路径：

- `sources/jd_union/client.py`
- `sources/jd_union/apis.py`

能力：

- `routerjson` 网关调用封装
- MD5 签名、系统参数拼装
- 基础重试与错误处理
- API 封装：
  - `jd.union.open.category.goods.get`
  - `jd.union.open.goods.jingfen.query`
  - `jd.union.open.goods.query`

### 3.2 运行入口（后端）

后端不再提供采集触发接口。

京东联盟采集入口迁移为离线作业：

- `data_pipeline/jobs/run_market_ingest.py`
- `data_pipeline/jobs/run_daily_pipeline.py`
- `sources/jd_union/ingest.py`

请求参数：

- `elite_id`
- `page_index`
- `page_size`

环境变量（必需）：

- `JD_UNION_APP_KEY`
- `JD_UNION_APP_SECRET`
- `JD_UNION_ACCESS_TOKEN`（仅授权接口需要）

---

## 4. 京东联盟数据输出路径

当前 ingest 落盘分两层：

1) 原始快照

- 路径：`market_facts/raw/jd_union/<YYYYMMDD>/`
- 文件示例：`jingfen_e1_p1_YYYYMMDD_HHMMSS.json`
- 内容：完整 API 原始响应

2) 规范化结果

- 路径：`market_facts/normalized/jd_union/<YYYYMMDD>/`
- 文件示例：`jingfen_e1_p1_YYYYMMDD_HHMMSS.normalized.json`
- 内容：
  - source/method/采集时间
  - 提取候选 `candidates`
  - 候选字段（当前）：`channel_sku/title/brand/category_hint/evidence_hash`

3) M1 闭环产物（新增）

- `market_facts/mapping/jd_union/<YYYYMMDD>/mapping.json`
- `market_facts/review_queue/jd_union/<YYYYMMDD>/review_queue.json`
- `market_facts/reports/<YYYYMMDD>/daily_report.json`
- `market_facts/promotion_candidates/<YYYYMMDD>/promotion_candidate_set.json`

4) release 作用域产物（每日流水线）

- `${PCFACTS_DATA_ROOT}/releases/<release_id>/market_facts/...`
- 后端市场查询接口优先读取 `CURRENT` 对应 release 的市场产物

---

## 5. App 后端数据获取方式

后端代码根：`PCCorner/backend/app/`

### 5.1 产品数据读取

服务：`PCCorner/backend/app/services/product_catalog_service.py`

- 默认从发布快照读取 SQLite（只读，不全量入内存）
- 读取定位：
  - `${PCFACTS_DATA_ROOT}/CURRENT`
  - `${PCFACTS_DATA_ROOT}/releases/<release_id>/product_facts.sqlite`
- 提供分页、按类目过滤、关键词过滤
- API：
  - `GET /api/v1/parts`
  - `GET /api/v1/parts/{product_id}`

### 5.2 配置单数据

服务：`PCCorner/backend/app/services/build_service.py`

- 当前为内存态存储（MVP 阶段）
- API：
  - `POST /api/v1/builds`
  - `GET /api/v1/builds/{build_id}`
  - `POST /api/v1/builds/{build_id}/items`
  - `GET /api/v1/builds/{build_id}/compatibility`
  - `GET /api/v1/builds/{build_id}/prices`

说明：

- 兼容性与价格当前为骨架接口（有结构，后续接真实规则与报价）

---

## 6. App 后端与京东联盟关系

当前关系是“解耦但可联动”：

1) 产品事实链路（稳定）

- 来源于 open-db 双层模型
- 用于前端选件、配置单主键、兼容性规则锚点

2) 市场事实链路（高频）

- 来源于 JD Union ingest
- 先进入 `market_facts/raw|normalized`
- 再进入候选抽取/对齐/晋升流程（M0.1）

3) 后端联动方式

- 后端 `parts` API：面向产品事实
- 后端 `market` API：面向 market loop 产物查询
- 京东采集不走后端请求路径，改为离线 pipeline 作业
- 两条链路通过 `product_candidate`/`identity` 规则在中间层对齐，不直接混写

新增市场查询接口：

- `GET /api/v1/market/mapping?day=YYYYMMDD`
- `GET /api/v1/market/review-queue?day=YYYYMMDD`
- `GET /api/v1/market/daily-report?day=YYYYMMDD`

关键原则：

- 京东联盟返回的价格、券、佣金等字段不直接写入 `open-db-cn`
- 产品事实与市场事实语义隔离

---

## 7. 当前端到端流程（MVP 真实状态）

流程 A：产品浏览与选件

1. `build_product_facts.py` 生成 `dist/product_facts/index.json`
2. 后端 `product_catalog_service` 加载 index
3. 前端 `/pick/[category]` 调 `/api/v1/parts`
4. 用户点击 Add，前端调 `/api/v1/builds/{id}/items`
5. 返回 `/builder` 展示已选 `product_id`

流程 B：京东联盟市场采集

1. 定时任务运行 `data_pipeline/jobs/run_market_ingest.py` 或 `run_daily_pipeline.py`
2. 离线作业调用 `sources/jd_union` 获取响应
3. 写入 `market_facts/raw/jd_union/*.json`
4. 抽取候选并写入 `market_facts/normalized/jd_union/*.normalized.json`
5. 候选后续进入 M0.1 的对齐与晋升门禁

流程 B-2：市场反哺产品事实（新增）

1. 使用 `update_product_facts_from_market.py` 读取 promotion candidates
2. 通过门禁（SKU 必须存在、品类守卫、schema 文件存在）
3. 写入 `buildcores-open-db-cn/open-db-cn/<Category>/<uuid>.json`
4. 生成 `product_facts_feedback_report.json` 审计报告
5. 重建 `buildcores-open-db-cn/dist/product_facts/index.json`

流程 C：每日发布与 App 重启

1. 定时任务运行 `data_pipeline/jobs/run_daily_pipeline.py`
2. 构建 `${PCFACTS_DATA_ROOT}/releases/<release_id>/product_facts.sqlite`
3. 写 `manifest.json`
4. 原子更新 `${PCFACTS_DATA_ROOT}/CURRENT`
5. 触发 App 每日重启，加载新快照

---

## 8. 后续演进点（与当前框架一致）

- 为 `build_service` 接 PostgreSQL 持久化
- 为 `compatibility` 接真实规则引擎
- 为 `prices` 接报价聚合与商家视图
- 将 normalized candidates 接入 `contracts/product-candidates.md` 定义的晋升流程

# 项目手册（新会话快速上手）

本手册是本项目的单点入口。

目标：在新会话里，先读这一份文档，就能快速理解项目架构、目录边界、当前状态、推进方式，不需要先通读整个工程。

---

## 1. 项目一句话定义

这是一个面向中国大陆的 PC 零件产品与市场认知系统：

- 用装机场景建立可持续的市场信息监控机制。
- 用三层事实体系把“产品是什么”“今天多少钱”“为什么变化”分开管理。
- 用每日报告训练价格敏锐度与决策能力。

---

## 2. 三层事实架构（必须严格隔离）

### 2.1 产品事实层（Product Facts）

回答：产品是什么、规格是什么、兼容边界是什么。

- 基础层目录：`buildcores-open-db-cn/open-db-upstream/open-db/`
- 事实来源：BuildCores OpenDB 上游同步（基础事实）
- 约束：不写入零售价格、促销等高噪声市场信息

### 2.2 市场事实层（Market Facts）

回答：今天哪些可售条目在什么价位。

- 目录：`market_facts/`
- 核心对象：`listing`、`offer`、`daily_distribution`
- 约束：必须可对齐到 `product_id`，或进入待审池

### 2.3 行业解释层（Industry Context）

回答：涨跌背后可能的结构性原因。

- 目录：`industry_context/`
- 核心对象：`signal`、`event`
- 约束：用于解释，不替代市场事实

---

## 3. 中国大陆产品事实双层模型（本项目核心约束）

为避免污染基础仓库，本项目采用“同格式、双目录、并集视图”：

1) 基础层（上游事实）

- 目录：`buildcores-open-db-cn/open-db-upstream/open-db/`
- 含义：来自 buildcores-open-db 的同步与其本身社区事实

2) 中国增量层（本地补充）

- 目录：`buildcores-open-db-cn/open-db-cn/`
- 含义：优先来自中国大陆市场（优先京东联盟）的自动补充 + 人工审核后的事实
- 约束：目录结构与基础层保持相近格式，便于规则和工具复用

3) 并集视图

- 语义：`buildcores-open-db-cn/open-db-upstream/open-db/` + `buildcores-open-db-cn/open-db-cn/`
- 目标：形成中国大陆视角的完整产品事实覆盖
- 要求：不同来源的同一真实产品必须归并到同一 `product_id`

---

## 4. 身份与对齐闭环

统一身份链路：

- `channel_sku`（平台侧标识）
- `listing_id`（渠道条目标识）
- `canonical_sku_id`（系统内变体标识）
- `product_id`（系统内产品主键）

规则：

- 市场数据进入主报表前，必须有可靠映射。
- 低置信度映射进入 `review_queue`，不得污染主口径。

合同见：

- `contracts/identity.md`
- `contracts/market-facts.md`
- `contracts/product-candidates.md`

---

## 5. 目录导航（会话最小阅读路径）

新会话建议按顺序阅读：

1. `docs/05-project-handbook.md`（本文件）
2. `docs/00-PLAN.md`（完整计划与当前进度，最高优先级）
3. `contracts/00-overview.md`（数据边界）
4. `README.md`（快速入口与运行方式）

按需再读：

- 架构细节：`docs/02-optimized-framework.md`
- 执行拆解：`docs/03-execution-plan.md`
- 低人工审核策略：`docs/04-minimize-human-review.md`
- Web 前后端研发计划：`docs/06-web-fullstack-rnd-plan.md`
- 当前工程框架与数据流程：`docs/07-current-architecture-and-dataflow.md`

---

## 6. 更新规则（文档与工程保持同步）

当出现以下明显改动时，必须更新本手册和主计划文档：

- 新增或调整核心目录边界
- 新增或调整数据合同
- 里程碑状态变化（例如 M1 从未开始变为进行中）
- 采集源策略变化（例如新增主渠道或改变优先级）

文档更新要求：

- 只描述当前有效状态，不保留过时路径
- 计划只使用“阶段/步骤”描述，不与现实日历绑定

---

## 7. 当前实现状态（简表）

- `M0` 产品事实闭环：已完成
- `M0` 架构清理：已完成（移除重复 `open-db`，仅保留双层模型）
- `M0.1` 市场反哺产品事实：进行中（已落地 JD Union 客户端 + Web 初始框架 + 离线流水线）
- `M1` 市场事实最小闭环：未开始
- `M2-M4`：未开始

以 `docs/00-PLAN.md` 为唯一进度基准。

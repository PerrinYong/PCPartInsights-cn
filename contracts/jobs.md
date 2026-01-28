# Jobs Contract

把系统拆成可观测、可重跑的作业（jobs），每个 job 产出明确输出并记录版本。

## 必选 jobs（最小闭环）

- product_sync
  - 输入：OpenDB 上游
  - 输出：OpenDB-cn 变更摘要 + 产品事实快照版本
- market_ingest
  - 输入：数据源（API/联盟/合作渠道）
  - 输出：raw_record + ingest_metadata
- market_normalize
  - 输入：raw_record
  - 输出：listing + offer（统一结构）
- identity_resolve
  - 输入：listing + 产品事实快照
  - 输出：mapping + review_queue
- product_candidate_extract
  - 输入：listing + raw_record（可选）
  - 输出：product_candidate + candidate_fact + promotion_candidate_set（可选）
- daily_aggregate
  - 输入：offer + mapping
  - 输出：daily_distribution + deltas
- daily_report
  - 输入：聚合结果 + 行业信号/事件（可选）
  - 输出：人读日报 + 机读日报

## job 运行元数据（建议）

- run_id, start/end time
- inputs（快照版本/源范围）
- outputs（产物路径/版本）
- stats（样本数、成功率）
- errors（可定位到源/connector）

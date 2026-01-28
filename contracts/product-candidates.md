# Product Candidates Contract

目的：允许“市场事实反哺产品事实”，但不污染主产品库。

## product_candidate（候选产品）

- 来源：市场事实（优先官方 API 返回的商品信息）+ 社区事实。
- 定义：系统从 listing 中抽取出的“疑似真实产品实体”。
- 特征：
  - candidate_id（系统内唯一）
  - extracted_model（型号/料号/关键 token）
  - extracted_brand（品牌/子品牌/厂牌）
  - category_hint（平台类目/品类推断）
  - attributes（可解释属性：容量/频率/接口/功耗等）
  - evidence（至少 1 条，可多条）：平台返回字段、链接、截图/原始响应哈希、采集时间
  - confidence（置信度）

## candidate_fact（候选事实）

- 定义：对某个候选产品的某条规格事实（例如“容量=16GB”）。
- 要求：必须绑定 evidence，并标注事实等级（厂商/标准/市场/社区）。

## promotion（晋升规则：candidate -> product facts）

候选产品/候选事实满足条件后，才能写入 OpenDB-cn（作为 PR 或变更集）：

- 多源一致性：同型号 token 在 2+ 独立来源一致（例如：京东自营 + 天猫旗舰）。
- 关键属性自洽：品类约束校验通过（例如 DDR5 频率范围、接口形态不冲突）。
- 风险门禁：营销词/套装词/兼容替代词命中黑名单则禁止自动晋升。

输出：

- `promotion_candidate_set`：可自动生成的产品库增量（带证据链接/摘要）。
- `promotion_review_queue`：仍需人工确认的少量高风险项。

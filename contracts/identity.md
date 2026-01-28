# Identity Contract

## 1) product_id（产品事实层唯一身份）

- 定义：系统内对“真实产品”的稳定标识。
- 来源：产品事实层（OpenDB / OpenDB-cn）。
- 要求：
  - 稳定：同物同 ID；同 ID 同物。
  - 可版本化：产品事实变更有版本/变更摘要。
  - 可追溯：关键规格事实能链接到证据来源。

## 2) listing_id（市场事实层渠道条目身份）

- 定义：某平台/某店铺/某链接/SKU 的规范化标识。
- 用途：让同一条目跨时间聚合、去重、追踪口径变化。

## 2.1) channel_sku（平台侧商品/变体标识）

- 定义：平台返回的商品/变体标识（不同平台命名不同，如 sku_id、item_id、num_iid、goods_id 等）。
- 要求：必须和 source/platform 一起使用，避免“跨平台撞号”。

## 3) mapping（listing -> product）

- 定义：把市场条目对齐到产品事实层的结果。
- 字段（概念）：
  - listing_id
  - canonical_sku_id（系统内可售变体标识，可选）
  - product_id（或 candidate_product_ids）
  - confidence（置信度）
  - evidence（标题/规格/图片/历史审核等证据摘要）
  - resolver_version（对齐规则/模型版本）

## 3.1) canonical_sku_id（系统内可售变体标识）

- 定义：同一 product_id 下“影响价格/库存的变体”的内部标识。
- 例：盒装/散片、单条/套条、容量/频率、是否带散热马甲、版本/套装。
- 目的：让跨平台的不同 channel_sku 映射到同一可售变体，从而可比较价格与库存。

## 4) review_queue（待审核池）

- 定义：对齐不确定、冲突、或高风险条目的隔离区。
- 约束：待审条目不得进入“主口径合理区间”的计算。

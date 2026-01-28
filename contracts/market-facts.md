# Market Facts Contract

市场事实层只存“交易观测”，不存“产品定义”。

## listing（可售条目）

- identity: listing_id
- attribution: source/platform/shop
- product_hint: 标题/规格片段（用于对齐，不作为产品事实）
- channel identifiers: channel_sku（sku_id/item_id/num_iid/goods_id 等）
- spu hint（可选）: 平台侧 SPU/商品聚合 id（若平台返回）

## offer（报价样本）

- 绑定：offer 必须绑定 listing_id
- 时间：采样时间戳（统一时区）
- 价格构成：
  - base_price（标价）
  - discount_breakdown（券/满减/返现等拆分）
  - final_price（到手价口径，必须注明规则）
  - shipping/tax（如适用）
- 可得性：库存/预售/地区限制等
- 可信分层：渠道类型、店铺类型等
- 口径元数据：final_price 的计算规则（是否券后、是否含税/含运费）

## daily_distribution（按天聚合的价格分布）

- 绑定：product_id + day + channel/credibility_bucket
- 指标：P10/P50/P90、样本数、去极值规则版本

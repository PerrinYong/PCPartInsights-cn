# Reporting Contract

日报输出建议分为“人读”与“机读”两份，同一结论两种承载。

## Human Report（Markdown/HTML）

- 市场温度：上涨/下跌占比、最活跃品类
- 代表产品涨跌：幅度 + 样本量 + 可信口径
- 价格锚点：相对近 7/30 天分位位置
- 渠道差异：价差显著项
- 异常/机会/风险：可操作提示
- 一句话解释：归因候选（允许不确定）+ 引用的信号/事件

## Machine Report（JSON）

- report_date
- resolver_version / rule_versions
- per_category aggregates
- per_product distribution + deltas
- anomalies list
- explanations list（引用到 signal/event id）

# PCComponentsMarket

PC 零件产品库与市场行情认知系统（中国大陆优先，面向可扩展）。

## 快速开始

### 浏览产品数据 (Product Facts Viewer)

```bash
cd buildcores-open-db-cn
python -m http.server 8000
# 打开浏览器访问: http://localhost:8000/viewer/
```

**当前数据**: 42,312个PC零件产品，23个品类，来自BuildCores OpenDB

### 构建产品索引

```bash
cd buildcores-open-db-cn
python tools/build_product_facts.py
# 生成: dist/product_facts/index.json (13MB), stats.json, index.csv
```

## 项目结构

```
PCComponentsMarket/
├── docs/                           # 系统设计文档
│   ├── 00-PLAN.md                  # 主计划(最高优先级)
│   ├── 00-index.md
│   ├── 01-system-concept-original.md
│   ├── 02-optimized-framework.md   # 核心架构设计
│   ├── 03-execution-plan.md        # 分阶段执行计划
│   ├── 04-minimize-human-review.md
│   └── 05-project-handbook.md      # 新会话快速上手
├── contracts/                      # 数据合同/接口定义
│   └── 00-overview.md
├── buildcores-open-db-cn/         # OpenDB Fork (产品事实层数据源)
│   ├── open-db-upstream/          # upstream子模块(来源: buildcores-open-db)
│   ├── open-db-cn/                # 中国增量产品事实
│   ├── schemas/                   # JSON Schema定义
│   ├── tools/build_product_facts.py
│   ├── viewer/                    # Web查看器
│   └── dist/product_facts/        # 构建输出(index.json等)
├── product_facts/                 # 产品事实层实现
├── market_facts/                  # 市场事实层(未来)
└── industry_context/              # 产业上下文层(未来)
```

## 入口文档

### 系统设计

- `docs/00-PLAN.md` - **主计划**(最高优先级)
- `docs/00-index.md` - 文档索引
- `docs/01-system-concept-original.md` - 原始构思(原封不动)
- `docs/02-optimized-framework.md` - **系统框架实现方案**(优化版)
- `docs/03-execution-plan.md` - **执行步骤与事件计划**(无时间表)
- `docs/04-minimize-human-review.md` - 尽可能少人工审核：设计与操作清单
- `docs/05-project-handbook.md` - **项目手册**(新会话快速上手)

### 接口合同

- `contracts/00-overview.md` - 数据合同总览

### 实现层文档

- `product_facts/README.md` - **产品事实层**使用指南
- `buildcores-open-db-cn/viewer/README.md` - Product Viewer详细文档

## 进度概览

### M0: Product Facts闭环 ✅ (已完成)

- [x] Fork BuildCores OpenDB仓库
- [x] 配置upstream子模块接入 (`open-db-upstream`)
- [x] 创建产品索引构建脚本 (42,312产品 → 13MB JSON)
- [x] Web Viewer (实时搜索/筛选)
- [x] 文档完善

**可交付成果**:
- 可浏览的42K产品目录
- 可编程调用的产品索引API
- 自动更新机制

### M1: Market Facts对接 (下一步)

- [ ] 实现SKU对齐算法 (电商SKU → OpenDB ID)
- [ ] 接入京东/淘宝/拼多多商品API
- [ ] 构建market_facts数据表
- [ ] 多源价格一致性验证

### M0.1: 市场反哺产品事实 (已定义，待实现)

- [ ] 建立 `product_candidate` 抽取与晋升门禁
- [ ] 将中国市场增量事实写入 `buildcores-open-db-cn/open-db-cn/`
- [ ] 与基础层归并到统一 `product_id`

### M2-M4: 完整系统 (规划中)

详见 `docs/00-PLAN.md`

## 核心概念

### 三层架构

1. **Product Facts** (产品事实层)
   - 稳定的产品身份 (`opendb_id`)
   - 规格参数、兼容性边界
   - 来源: OpenDB + 人工补充

2. **Market Facts** (市场事实层)
   - 实时价格、库存、促销
   - 多渠道数据 (京东/淘宝/拼多多)
   - 通过SKU对齐到产品ID

3. **Industry Context** (产业上下文层)
   - 成本信号、供应链事件
   - 需求趋势、技术迭代
   - 用于解释市场异常

### SKU标准化

```
channel_sku (电商平台SKU) → 
  ↓ (part_numbers匹配/名称模糊匹配)
canonical_sku_id (内部规范SKU) → 
  ↓ (多SKU聚合)
product_id (OpenDB ID)
```

### 中国大陆双层产品事实

1. 基础层：`buildcores-open-db-cn/open-db-upstream/open-db/`（上游来源）
2. 增量层：`buildcores-open-db-cn/open-db-cn/`（中国市场自动补充+人工审核）
3. 并集：两层合并后构成中国大陆视角产品事实全集

## 快速链接

- **查看产品**: http://localhost:8000/viewer/ (需先启动HTTP服务器)
- **OpenDB Fork**: https://github.com/PerrinYong/buildcores-open-db-cn
- **Upstream源**: https://github.com/buildcores/buildcores-open-db
- **BuildCores官网**: https://buildcores.com/products

## 贡献指南

### 添加缺失产品

1. 在 `buildcores-open-db-cn/open-db-cn/{Category}/` 创建新JSON文件
2. 使用 `uuidgen` 生成新UUID作为文件名和 `opendb_id`
3. 遵循对应品类的JSON Schema (`schemas/{Category}.schema.json`)
4. 提交PR到我们的fork (不提交到upstream)

### 改进SKU对齐算法

详见 `docs/04-minimize-human-review.md` 中的自动化策略

### 报告问题

- 数据质量问题: 提issue到我们的OpenDB fork
- 系统设计建议: 提issue到本仓库

---

**最后更新**: 2026-01-28  
**当前数据规模**: 42,312个产品，23个品类  
**下一个里程碑**: M1 - Market Facts对接 (SKU对齐)

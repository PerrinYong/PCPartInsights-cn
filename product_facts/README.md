# Product Facts Layer

**产品事实层**：PC零件的规范化产品目录，作为市场行情系统的基础数据源。

- **目标**: 稳定的产品身份（product_id）+ 可追溯规格与兼容边界
- **约束**: 不写入零售价格/促销等市场高噪声信息

## 快速开始

### 1. 查看产品数据

```bash
cd ../buildcores-open-db-cn
python -m http.server 8000
# 访问 http://localhost:8000/viewer/
```

Web Viewer提供：
- 42,312个产品的实时搜索
- 按品类/制造商筛选
- 查看完整元数据

### 2. 构建产品索引

```bash
cd ../buildcores-open-db-cn
python tools/build_product_facts.py
```

生成：
- `dist/product_facts/index.json` - 程序调用接口
- `dist/product_facts/stats.json` - 统计信息
- `dist/product_facts/index.csv` - 表格分析

## 数据来源

**BuildCores OpenDB Fork**: `git@github.com:PerrinYong/buildcores-open-db-cn.git`

**中国增量层目录**: `../buildcores-open-db-cn/open-db-cn/`

- **当前规模**: 42,312个产品，23个品类
- **主要品类**: RAM(4,475), GPU(3,744), Motherboard(3,578), Storage(3,497), CPU(773)
- **更新策略**: 通过 `open-db-upstream` 子模块更新上游，可手动扩展国产产品

### 双层事实模型（中国大陆视角）

1. 基础层：`../buildcores-open-db-cn/open-db-upstream/open-db/`
2. 增量层：`../buildcores-open-db-cn/open-db-cn/`
3. 并集视图：两层合并后作为中国大陆产品事实全集

约束：

- 增量层与基础层目录分离，避免污染基础仓库。
- 同一真实产品必须归并到同一 `product_id`。

## 核心概念

### OpenDB ID (产品主键)

每个产品有唯一的UUID v4标识 (`opendb_id`)，用于：
1. 关联市场价格数据 (market_facts表外键)
2. 去重电商平台的不同SKU
3. 追溯产品详细规格

### SKU对齐 (M1阶段目标)

```
电商SKU → part_numbers匹配 → opendb_id → 规范化产品
```

对齐方法:
- **精确匹配**: part_numbers数组包含电商SKU
- **模糊匹配**: 名称相似度 + 制造商一致性
- **多源验证**: 京东/淘宝/拼多多一致性检查

## 进度

- [x] **M0.1-0.4**: Fork OpenDB, 构建索引脚本, Web Viewer, 自动同步
- [ ] **M1**: SKU对齐算法实现
- [ ] **M2**: 产品候选发现管道 (从电商挖掘缺失产品)
- [ ] **M3**: 本地化扩展 (国产品牌补充)

## 相关文档

- **详细说明**: 本目录内容将迁移到 `../buildcores-open-db-cn/`
- **系统设计**: `../docs/02-optimized-framework.md`
- **执行计划**: `../docs/03-execution-plan.md`
- **Viewer使用**: `../buildcores-open-db-cn/viewer/README.md`

---

**注**: 实际数据与工具位于 `../buildcores-open-db-cn/` 子模块中。

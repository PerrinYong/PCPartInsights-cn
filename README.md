# PCComponentsMarket

StoneHeart's PCCorner（简称 PCCorner）工程仓库。

PC 零件产品库与市场行情系统（中国大陆优先）。

本 README 面向两类读者：

- 产品/研发：了解完整数据获取、处理、展示链路
- 运维：按步骤执行每日更新，不需要会写代码

---

## 1. 一句话说明当前架构

系统已经改成**离线流水线更新数据 + App 只读快照服务**：

1) 每日离线任务更新产品事实和市场事实
2) 更新完成后发布到快照目录（生产推荐：`/var/lib/pccorner/data/releases/<release_id>/`）
3) 原子切换当前指针（生产推荐：`/var/lib/pccorner/data/CURRENT`）
4) App 每日重启一次，读取最新快照

App 运行时不再触发京东采集。

---

## 2. 完整数据获取、处理、显示流程

## A) 产品事实层（Product Facts）

### 数据来源

- 上游基础层：`buildcores-open-db-cn/open-db-upstream/open-db/`
- 中国增量层：`buildcores-open-db-cn/open-db-cn/`

### 更新方式

离线脚本：`buildcores-open-db-cn/scripts/sync_upstream.sh`

- 更新 `open-db-upstream` 子模块指针
- 不再 merge 上游到本仓 main

### 处理方式

构建脚本：`buildcores-open-db-cn/tools/build_product_facts.py`

- 扫描基础层 + 中国增量层
- 输出 `buildcores-open-db-cn/dist/product_facts/index.json`

离线转换脚本：`data_pipeline/jobs/build_product_facts_sqlite.py`

- 把 `index.json` 转成 `product_facts.sqlite`
- 建立查询索引（category/name/manufacturer）

### 发布产物

- `${PCFACTS_DATA_ROOT}/releases/<release_id>/product_facts.sqlite`
- `${PCFACTS_DATA_ROOT}/releases/<release_id>/manifest.json`
- `${PCFACTS_DATA_ROOT}/CURRENT`（当前生效版本指针）

---

## B) 市场事实层（Market Facts, 京东联盟）

### 数据来源

- 京东联盟 API（通过 `sources/jd_union/` 封装）

### 获取方式（离线，不走 App API）

离线脚本：`data_pipeline/jobs/run_market_ingest.py`

- 调用 `sources/jd_union/ingest.py`
- 当前默认采集 `jingfen`（精选池）

### 输出路径

按天分区：

- 原始快照：`market_facts/raw/jd_union/<YYYYMMDD>/`
- 规范化结果：`market_facts/normalized/jd_union/<YYYYMMDD>/`

规范化文件中包含候选字段：

- `channel_sku`
- `title`
- `brand`
- `category_hint`
- `evidence_hash`

---

## C) PCCorner 后端如何读取数据

后端目录：`PCCorner/backend/`

- `parts` 查询来自 `product_facts.sqlite`（只读）
- 定位方式：读取 `var/pcfacts/CURRENT` -> 找到对应 release
- 不再整库 JSON 全量加载到内存

关键服务文件：

- `PCCorner/backend/app/services/product_catalog_service.py`
- `PCCorner/backend/app/core/config.py`

---

## D) PCCorner 前端如何显示

前端目录：`PCCorner/frontend/`

- `/builder`：配置表 + 兼容性状态
- `/pick/[category]`：品类选件并加入 build
- `/build/[id]/prices`：价格页骨架

前端调用后端 API，不直接读数据文件。

---

## 3. 目录总览（当前有效）

```text
PCComponentsMarket/
├── PCCorner/
│   ├── backend/                      # FastAPI 服务（只读快照）
│   └── frontend/                     # Next.js 前端
├── data_pipeline/                    # 离线采集/处理/发布
│   └── jobs/
│       ├── run_daily_pipeline.py
│       ├── run_market_ingest.py
│       └── build_product_facts_sqlite.py
├── buildcores-open-db-cn/            # 产品事实主仓（子仓）
│   ├── open-db-upstream/open-db/
│   ├── open-db-cn/
│   ├── tools/build_product_facts.py
│   └── scripts/sync_upstream.sh
├── sources/jd_union/                 # 京东联盟调用与采集封装
├── market_facts/                     # 市场事实落盘目录
├── /var/lib/pccorner/data/           # 生产运行时数据目录（仓库外）
└── docs/                             # 计划、架构、流程文档
```

---

## 4. 运维人员每日操作步骤（不懂代码版）

下面是“每天一次”的标准操作。请严格按顺序执行。

假设服务器系统是 Linux：

- 项目路径：`/opt/PCCorner`
- 数据目录：`/var/lib/pccorner/data`

## 第 0 步：登录服务器

```bash
ssh <你的服务器用户名>@110.40.141.246
```

## 第 1 步：进入项目目录

```bash
cd /opt/PCCorner
```

## 第 2 步：更新项目代码（可选但建议）

```bash
git pull
```

预期：看到 `Already up to date.` 或有正常拉取日志。

## 第 3 步：执行每日离线流水线（核心步骤）

```bash
PCFACTS_DATA_ROOT=/var/lib/pccorner/data python data_pipeline/jobs/run_daily_pipeline.py
```

这个命令会自动做以下事情：

1. 更新上游产品数据子模块
2. 重建产品索引 JSON
3. 生成 `product_facts.sqlite`
4. 尝试采集京东联盟市场数据（若密钥已配置）
5. 生成新 release 的 `manifest.json`
6. 切换 `var/pcfacts/CURRENT` 指向最新 release

预期：最后输出 `release switched: <时间戳>`。

## 第 4 步：检查是否生成新版本

```bash
cat /var/lib/pccorner/data/CURRENT
ls -la /var/lib/pccorner/data/releases/$(cat /var/lib/pccorner/data/CURRENT)
```

预期：目录下至少有：

- `product_facts.sqlite`
- `manifest.json`

## 第 5 步：重启后端服务（每日一次）

按你的服务管理方式执行其一：

### 方案 A：systemd

```bash
sudo systemctl restart pccorner-backend
sudo systemctl status pccorner-backend --no-pager
```

### 方案 B：supervisor

```bash
sudo supervisorctl restart pccorner-backend
sudo supervisorctl status pccorner-backend
```

预期：服务状态为 `active/running`。

## 第 6 步：健康检查

```bash
curl http://127.0.0.1:8080/health
```

预期返回：

```json
{"status":"ok","env":"..."}
```

## 第 7 步：前端抽查

在浏览器访问：

- `https://pcfacts.cn/`
- `https://pcfacts.cn/builder`

确认页面可以打开，选件页面可进入。

---

## 5. 运维异常处理（一步一步）

## 情况 A：第 3 步失败（流水线报错）

1. 不要重启服务（保持旧版本在线）
2. 先查看当前在线版本：

```bash
cat var/pcfacts/CURRENT
```

3. 记录报错并联系研发

说明：未切换 `CURRENT` 时，线上仍使用旧版本，不会因采集失败中断服务。

## 情况 B：重启后后端起不来

1. 回退到上一个版本（需要知道上一个 release_id）
2. 手动写回 `CURRENT` 后重启

示例：

```bash
echo <上一个release_id> > /var/lib/pccorner/data/CURRENT
sudo systemctl restart pccorner-backend
```

3. 再做健康检查

```bash
curl http://127.0.0.1:8080/health
```

## 情况 C：京东联盟采集失败

常见原因：`JD_UNION_APP_KEY / JD_UNION_APP_SECRET` 未配置或失效。

处理：

1. 产品事实发布仍可成功，不影响基础选件功能
2. 检查环境变量配置
3. 联系研发更新密钥

---

## 6. 首次部署时需要研发/运维共同确认

1. Python 版本与依赖安装完成
2. 后端服务管理（systemd 或 supervisor）已配置
3. `/var/lib/pccorner/data` 目录有写权限
4. 京东联盟密钥仅保存在服务器环境变量（不要写入仓库）
5. HTTPS 与域名 `pcfacts.cn` 正常

---

## 7. 常用命令速查

```bash
# 每日离线更新
PCFACTS_DATA_ROOT=/var/lib/pccorner/data python data_pipeline/jobs/run_daily_pipeline.py

# 仅跑京东采集
python data_pipeline/jobs/run_market_ingest.py --elite-id 1 --page-index 1 --page-size 50

# 后端本地启动（研发）
cd PCCorner/backend && uvicorn app.main:app --reload --port 8080

# 前端本地启动（研发）
cd PCCorner/frontend && npm run dev
```

### 云服务器一键部署（推荐）

```bash
cd /opt/PCCorner
bash deploy/pccorner_deploy.sh
```

该脚本已内置衔接顺序：

1. 拉取最新代码
2. 构建 PCCorner backend/frontend
3. 执行 `run_daily_pipeline.py` 生成新快照数据库
4. 重启 `pccorner-backend` 与 `pccorner-frontend`
5. 健康检查

---

## 8. 关键文档入口

- `docs/00-PLAN.md`：主计划（最高优先级）
- `docs/06-web-fullstack-rnd-plan.md`：Web 前后端研发计划
- `docs/07-current-architecture-and-dataflow.md`：当前框架与数据流程（技术详版）
- `docs/05-project-handbook.md`：新会话快速上手

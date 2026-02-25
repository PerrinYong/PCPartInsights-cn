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

## 4. 部署环境要求

### 系统要求

- **操作系统**：Linux（Ubuntu 20.04+、CentOS 7+、Debian 10+ 或其他主流发行版）
- **架构**：x86_64 / amd64

### 软件依赖

| 软件 | 最低版本 | 推荐版本 | 用途 |
|------|---------|---------|------|
| **Python** | 3.9 | 3.11+ | 后端服务与数据流水线 |
| **Node.js** | 18.x | 20.x LTS | 前端构建与运行 |
| **Git** | 2.x | 最新稳定版 | 代码管理与子模块更新 |
| **Nginx** | 1.18+ | 最新稳定版 | 反向代理与 HTTPS 终止 |

### 系统服务

- **systemd**：用于服务管理（`pccorner-backend`、`pccorner-frontend`、定时任务）
- **curl**：用于健康检查和部署脚本验证

### 网络与域名

- **公网 IP**：需要绑定到服务器（示例：`110.40.141.246`）
- **域名**：需要配置 A 记录指向服务器 IP（示例：`pcfacts.cn`）
- **SSL 证书**：HTTPS 部署需要有效证书文件
  - 证书路径：`/etc/ssl/pem/pcfacts.cn.pem`（证书链）
  - 私钥路径：`/etc/ssl/pem/pcfacts.cn.key`（私钥）

### 权限要求

- **sudo 权限**：部署脚本需要 sudo 权限以操作 systemd、nginx 配置
- **服务用户**：自动检测 `www-data`（Debian/Ubuntu）、`nginx`（CentOS）、`nobody` 或当前用户
- **数据目录写权限**：服务用户需要对 `/var/lib/pccorner/data` 有读写权限

### 存储空间

| 目录 | 用途 | 预估空间 |
|------|------|---------|
| 项目目录 | 代码仓库（含子模块、依赖） | 500 MB - 1 GB |
| `/var/lib/pccorner/data` | 运行时数据（SQLite 快照、市场数据） | 5 GB - 20 GB（随数据量增长） |

### 环境变量（可选）

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `PROJECT_DIR` | （自动检测） | 项目安装路径，脚本会自动从执行位置推导 |
| `PCFACTS_DATA_ROOT` | `/var/lib/pccorner/data` | 运行时数据目录 |
| `APP_USER` | （自动检测） | systemd 服务运行用户 |
| `JD_UNION_APP_KEY` | （无） | 京东联盟 API 密钥（市场数据采集） |
| `JD_UNION_APP_SECRET` | （无） | 京东联盟 API 密钥（市场数据采集） |

### 首次部署检查清单

在运行部署脚本前，请确认：

- [ ] Python 3.9+ 已安装：`python --version` 或 `python3 --version`
- [ ] Node.js 18+ 已安装：`node --version`
- [ ] Git 已安装且可访问 GitHub：`git --version`
- [ ] Nginx 已安装：`nginx -v`
- [ ] 项目已克隆到服务器：`git clone <仓库地址>`
- [ ] SSL 证书已放置到 `/etc/ssl/pem/` 目录（HTTPS 部署必需）
- [ ] 当前用户有 sudo 权限：`sudo -v`
- [ ] 数据目录可创建：`sudo mkdir -p /var/lib/pccorner/data`

---

## 5. 运维人员每日操作步骤（不懂代码版）

下面是"每天一次"的标准操作。请严格按顺序执行。

**注意**：项目路径和数据目录会由部署脚本自动检测和配置，以下示例路径仅供参考。

## 第 0 步：登录服务器

```bash
ssh <你的服务器用户名>@110.40.141.246
```

## 第 1 步：进入项目目录

```bash
cd /opt/PCCorner  # 替换为你实际的项目路径（如 /root/PCPartInsights-cn）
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
6. 切换 `/var/lib/pccorner/data/CURRENT` 指向最新 release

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

## 6. 首次部署步骤（完整版）

首次部署时，请按照以下顺序操作：

### 第 1 步：检查环境要求

参考 **第 4 节 - 部署环境要求**，确保所有软件依赖已安装。

### 第 2 步：克隆项目到服务器

```bash
cd /root  # 或其他你希望放置项目的目录
git clone https://github.com/PerrinYong/PCPartInsights-cn.git
cd PCPartInsights-cn
git submodule update --init --recursive
```

### 第 3 步：准备 SSL 证书（HTTPS 必需）

将证书文件放置到服务器：

```bash
sudo mkdir -p /etc/ssl/pem
sudo cp pcfacts.cn.pem /etc/ssl/pem/
sudo cp pcfacts.cn.key /etc/ssl/pem/
sudo chmod 600 /etc/ssl/pem/pcfacts.cn.key
```

### 第 4 步：运行引导脚本（一次性）

```bash
cd /root/PCPartInsights-cn  # 替换为你实际的项目路径
bash deploy/pccorner_bootstrap.sh
```

该脚本会：
- 自动检测项目路径
- 检测或创建服务运行用户（`www-data`、`nginx`、`nobody` 等）
- 创建数据目录 `/var/lib/pccorner/data`
- 安装并启用 systemd 服务单元

### 第 5 步：安装 Nginx 配置

```bash
sudo cp deploy/nginx/pccorner.conf /etc/nginx/conf.d/pccorner.conf
sudo nginx -t  # 检查配置语法
sudo systemctl reload nginx
```

### 第 6 步：配置环境变量（可选）

如果需要京东联盟市场数据采集，配置密钥：

```bash
# 方式 1：在 systemd 服务文件中添加（推荐）
sudo systemctl edit pccorner-backend
# 在编辑器中添加：
# [Service]
# Environment="JD_UNION_APP_KEY=你的密钥"
# Environment="JD_UNION_APP_SECRET=你的密钥"

# 方式 2：在 shell 配置中添加（适用于手动执行）
echo 'export JD_UNION_APP_KEY="你的密钥"' >> ~/.bashrc
echo 'export JD_UNION_APP_SECRET="你的密钥"' >> ~/.bashrc
source ~/.bashrc
```

**注意**：绝对不要将密钥提交到 Git 仓库。

### 第 7 步：首次构建与部署

```bash
cd /root/PCPartInsights-cn  # 替换为你实际的项目路径
bash deploy/pccorner_deploy.sh
```

该脚本会：
1. 拉取最新代码
2. 构建后端 Python 虚拟环境与依赖
3. 构建前端生产包
4. 运行每日流水线生成首个数据快照
5. 重启后端/前端服务
6. 执行健康检查

### 第 8 步：验证部署

```bash
# 检查服务状态
sudo systemctl status pccorner-backend --no-pager
sudo systemctl status pccorner-frontend --no-pager

# 健康检查
curl http://127.0.0.1:8080/health
curl -I http://127.0.0.1:3000

# 浏览器访问
# https://pcfacts.cn/
```

---

## 7. 运维异常处理（一步一步）

## 情况 A：第 3 步失败（流水线报错）

1. 不要重启服务（保持旧版本在线）
2. 先查看当前在线版本：

```bash
cat /var/lib/pccorner/data/CURRENT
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

## 8. 常用命令速查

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
cd /root/PCPartInsights-cn  # 替换为你实际的项目路径
bash deploy/pccorner_deploy.sh
```

该脚本已内置衔接顺序：

1. 拉取最新代码
2. 构建 PCCorner backend/frontend
3. 执行 `run_daily_pipeline.py` 生成新快照数据库
4. 重启 `pccorner-backend` 与 `pccorner-frontend`
5. 健康检查

---

## 9. 关键文档入口

- `docs/00-PLAN.md`：主计划（最高优先级）
- `docs/06-web-fullstack-rnd-plan.md`：Web 前后端研发计划
- `docs/07-current-architecture-and-dataflow.md`：当前框架与数据流程（技术详版）
- `docs/08-pccorner-progress-and-plan.md`：PCCorner 研发进度、上线判断与后续计划
- `docs/09-jd-union-m1-implementation.md`：京东联盟接入与 M1 最小闭环实现说明
- `docs/05-project-handbook.md`：新会话快速上手

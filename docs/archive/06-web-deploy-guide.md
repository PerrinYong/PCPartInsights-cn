# Web 页面部署指南（MVP）

本文档用于把仓库根目录的展示页（`index.html` + `styles.css`）快速部署上线。

## 1. 本地预览

在仓库根目录执行：

```bash
python -m http.server 8080
```

打开：`http://localhost:8080/`

## 2. 推荐部署方式

### 方案 A：Vercel（最快）

1. 登录 Vercel 并导入仓库。
2. Framework Preset 选择 `Other`。
3. Build Command 留空。
4. Output Directory 留空（直接使用仓库根目录静态文件）。
5. 点击 Deploy。

部署成功后，访问分配到的域名即可。

### 方案 B：Netlify（静态站）

1. 登录 Netlify 并选择 `Add new site` -> `Import an existing project`。
2. 连接此仓库。
3. Build command 留空。
4. Publish directory 设置为 `.`。
5. 点击 Deploy site。

### 方案 C：GitHub Pages

如果你希望直接用 GitHub Pages，可以在仓库 `Settings -> Pages`：

- Source: `Deploy from a branch`
- Branch: `main`
- Folder: `/ (root)`

保存后等待 Pages 构建完成。

## 3. 上线前检查清单

- 首页可以正常访问（状态码 200）。
- 页面中的文档链接可以打开：
- `docs/archive/05-current-positioning-and-progress.md`
- `docs/archive/03-execution-plan.md`
- 页面可在手机端正常阅读（卡片自动纵向排列）。

## 4. 当前用途边界

该页面当前目标是“可部署、可展示、可作为应用接入入口”。

后续可以在不破坏部署结构的前提下迭代：

1. 增加 API 接入状态面板（京东联盟、淘宝、拼多多）。
2. 增加鉴权后管理页（仅内部使用）。
3. 增加日报摘要卡片与数据更新时间。

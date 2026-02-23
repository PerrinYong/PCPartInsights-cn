# PCCorner 一键部署说明

本目录新增统一入口脚本：`deploy/pccorner_oneclick.sh`。

目标：

- 首次部署：一次命令完成 bootstrap + deploy（可选安装 nginx 配置）
- 日常发布：一次命令完成 redeploy

---

## 1. 首次部署（推荐）

```bash
cd /root/PCPartInsights-cn
bash deploy/pccorner_oneclick.sh --install-nginx
```

脚本顺序：

1. 运行 `deploy/pccorner_bootstrap.sh`
2. （可选）安装并重载 nginx 配置
3. 运行 `deploy/pccorner_deploy.sh`

---

## 2. 日常更新部署

```bash
cd /root/PCPartInsights-cn
bash deploy/pccorner_oneclick.sh --skip-bootstrap
```

适用于 systemd 和目录结构已初始化完成后的常规发布。

---

## 3. 仅初始化，不发布

```bash
cd /root/PCPartInsights-cn
bash deploy/pccorner_oneclick.sh --bootstrap-only
```

适用于先做系统初始化、稍后再执行发布的场景。

---

## 4. 常用环境变量

- `PROJECT_DIR`：项目根目录（默认自动推导）
- `PCFACTS_DATA_ROOT`：运行时数据目录（默认 `/var/lib/pccorner/data`）
- `APP_USER`：服务运行用户（bootstrap 阶段自动检测或手动指定）
- `BACKEND_SERVICE`：后端 systemd 服务名
- `FRONTEND_SERVICE`：前端 systemd 服务名

---

## 5. 快速验证

```bash
curl -fsS http://127.0.0.1:8080/health
curl -I -fsS http://127.0.0.1:3000
sudo systemctl status pccorner-backend --no-pager
sudo systemctl status pccorner-frontend --no-pager
```

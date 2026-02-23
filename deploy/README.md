# PCCorner Deployment

StoneHeart's PCCorner deployment scripts for cloud server `110.40.141.246` with domain `pcfacts.cn`.

## Directory assumptions

- Project path: `/opt/PCCorner`
- Runtime data path: `/var/lib/pccorner/data`

## One-time bootstrap

```bash
cd /opt/PCCorner
bash deploy/pccorner_bootstrap.sh
```

If your server does not use `www-data` (for example CentOS often uses `nginx`), pass app user explicitly:

```bash
cd /opt/PCCorner
APP_USER=nginx bash deploy/pccorner_bootstrap.sh
```

Install Nginx site config (HTTPS with SSL certificates):

```bash
sudo cp deploy/nginx/pccorner.conf /etc/nginx/conf.d/pccorner.conf
sudo nginx -t
sudo systemctl reload nginx
```

**Prerequisites:**
- SSL certificates must be present at:
  - `/etc/ssl/pem/pcfacts.cn.pem` (certificate)
  - `/etc/ssl/pem/pcfacts.cn.key` (private key)
- The nginx config will:
  - Redirect HTTP (port 80) to HTTPS
  - Serve HTTPS (port 443) with TLS 1.2/1.3
  - Apply modern security headers (HSTS, X-Frame-Options, etc.)

## One-click build + deploy

```bash
cd /opt/PCCorner
bash deploy/pccorner_deploy.sh
```

Unified one-click entry (first deploy + daily deploy):

```bash
cd /opt/PCCorner
bash deploy/pccorner_oneclick.sh
```

More examples: `deploy/ONE_CLICK.md`

This script will:

1. `git pull`
2. Build backend virtual env and dependencies
3. Build frontend production bundle
4. Run daily offline pipeline
5. Restart backend/frontend services
6. Run health checks

## Daily pipeline scheduling

Enabled by `pccorner-daily-pipeline.timer`.

Check status:

```bash
systemctl status pccorner-daily-pipeline.timer --no-pager
```

## Runtime data files

- `PCFACTS_DATA_ROOT=/var/lib/pccorner/data`
- `CURRENT` pointer: `/var/lib/pccorner/data/CURRENT`
- release snapshots: `/var/lib/pccorner/data/releases/<release_id>/product_facts.sqlite`

This location is intentionally outside repository for safe deploy/rollback and to avoid accidental git pollution.

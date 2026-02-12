#!/usr/bin/env bash
set -euo pipefail

# Initial bootstrap for StoneHeart's PCCorner on Linux server.

PROJECT_DIR="${PROJECT_DIR:-/opt/PCCorner}"
DATA_ROOT="${PCFACTS_DATA_ROOT:-/var/lib/pccorner/data}"
APP_USER="${APP_USER:-}"

if [[ -z "$APP_USER" ]]; then
  if id -u www-data >/dev/null 2>&1; then
    APP_USER="www-data"
  elif id -u nginx >/dev/null 2>&1; then
    APP_USER="nginx"
  elif id -u nobody >/dev/null 2>&1; then
    APP_USER="nobody"
  else
    APP_USER="$(id -un)"
  fi
fi

echo "Using app user: $APP_USER"

echo "Create runtime directories"
sudo mkdir -p "$PROJECT_DIR"
sudo mkdir -p "$DATA_ROOT/releases"
sudo chown -R "$APP_USER":"$APP_USER" "$DATA_ROOT"

echo "Install systemd unit templates"

install_rendered_unit() {
  local src="$1"
  local dst="$2"
  sudo sed "s/^User=.*/User=$APP_USER/" "$src" > "$dst"
}

install_rendered_unit deploy/systemd/pccorner-backend.service /etc/systemd/system/pccorner-backend.service
install_rendered_unit deploy/systemd/pccorner-frontend.service /etc/systemd/system/pccorner-frontend.service
install_rendered_unit deploy/systemd/pccorner-daily-pipeline.service /etc/systemd/system/pccorner-daily-pipeline.service
sudo cp deploy/systemd/pccorner-daily-pipeline.timer /etc/systemd/system/

echo "Reload and enable services"
sudo systemctl daemon-reload
sudo systemctl enable pccorner-backend
sudo systemctl enable pccorner-frontend
sudo systemctl enable pccorner-daily-pipeline.timer

echo "Bootstrap finished. Run deploy/pccorner_deploy.sh next."

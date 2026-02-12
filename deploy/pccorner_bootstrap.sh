#!/usr/bin/env bash
set -euo pipefail

# Initial bootstrap for StoneHeart's PCCorner on Linux server.

PROJECT_DIR="${PROJECT_DIR:-/opt/PCCorner}"
DATA_ROOT="${PCFACTS_DATA_ROOT:-/var/lib/pccorner/data}"
APP_USER="${APP_USER:-www-data}"

echo "Create runtime directories"
sudo mkdir -p "$PROJECT_DIR"
sudo mkdir -p "$DATA_ROOT/releases"
sudo chown -R "$APP_USER":"$APP_USER" "$DATA_ROOT"

echo "Install systemd unit templates"
sudo cp deploy/systemd/pccorner-backend.service /etc/systemd/system/
sudo cp deploy/systemd/pccorner-frontend.service /etc/systemd/system/
sudo cp deploy/systemd/pccorner-daily-pipeline.service /etc/systemd/system/
sudo cp deploy/systemd/pccorner-daily-pipeline.timer /etc/systemd/system/

echo "Reload and enable services"
sudo systemctl daemon-reload
sudo systemctl enable pccorner-backend
sudo systemctl enable pccorner-frontend
sudo systemctl enable pccorner-daily-pipeline.timer

echo "Bootstrap finished. Run deploy/pccorner_deploy.sh next."

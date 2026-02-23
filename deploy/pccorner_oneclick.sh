#!/usr/bin/env bash
set -euo pipefail

# One entrypoint for first deployment and routine redeploy.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${PROJECT_DIR:-$(dirname "$SCRIPT_DIR")}"

DO_BOOTSTRAP=1
BOOTSTRAP_ONLY=0
INSTALL_NGINX=0

usage() {
  cat <<'EOF'
Usage:
  bash deploy/pccorner_oneclick.sh [options]

Options:
  --skip-bootstrap   Skip bootstrap and run deploy only
  --bootstrap-only   Run bootstrap only and exit
  --install-nginx    Install/reload nginx config from deploy/nginx/pccorner.conf
  -h, --help         Show this help

Environment variables:
  PROJECT_DIR            Project root (auto-detected by default)
  PCFACTS_DATA_ROOT      Runtime data root (default in bootstrap/deploy scripts)
  APP_USER               Runtime service user for bootstrap
  BACKEND_SERVICE        Backend systemd service name (default: pccorner-backend)
  FRONTEND_SERVICE       Frontend systemd service name (default: pccorner-frontend)
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-bootstrap)
      DO_BOOTSTRAP=0
      shift
      ;;
    --bootstrap-only)
      BOOTSTRAP_ONLY=1
      shift
      ;;
    --install-nginx)
      INSTALL_NGINX=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      usage
      exit 1
      ;;
  esac
done

echo "[pccorner-oneclick] project dir: $PROJECT_DIR"
cd "$PROJECT_DIR"

if [[ "$DO_BOOTSTRAP" -eq 1 ]]; then
  echo "[pccorner-oneclick] running bootstrap"
  bash "$SCRIPT_DIR/pccorner_bootstrap.sh"
fi

if [[ "$INSTALL_NGINX" -eq 1 ]]; then
  echo "[pccorner-oneclick] installing nginx config"
  sudo cp "$SCRIPT_DIR/nginx/pccorner.conf" /etc/nginx/conf.d/pccorner.conf
  sudo nginx -t
  sudo systemctl reload nginx
fi

if [[ "$BOOTSTRAP_ONLY" -eq 1 ]]; then
  echo "[pccorner-oneclick] bootstrap-only completed"
  exit 0
fi

echo "[pccorner-oneclick] running deploy"
bash "$SCRIPT_DIR/pccorner_deploy.sh"

echo "[pccorner-oneclick] done"

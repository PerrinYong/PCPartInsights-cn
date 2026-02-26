#!/usr/bin/env bash
set -euo pipefail

# One-click build + deploy for StoneHeart's PCCorner
# Target host example: 110.40.141.246

# Detect project directory from script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${PROJECT_DIR:-$(dirname "$SCRIPT_DIR")}"
DATA_ROOT="${PCFACTS_DATA_ROOT:-/var/lib/pccorner/data}"
BACKEND_SERVICE="${BACKEND_SERVICE:-pccorner-backend}"
FRONTEND_SERVICE="${FRONTEND_SERVICE:-pccorner-frontend}"
SKIP_DAILY_PIPELINE=0

echo "[1/8] Using project directory: $PROJECT_DIR"
cd "$PROJECT_DIR"

echo "[2/8] Pull latest code"
git pull

echo "[2.1/8] Ensure submodules are initialized (non-interactive)"
git submodule sync --recursive
if ! timeout 180s env GIT_TERMINAL_PROMPT=0 git submodule update --init --recursive --jobs 4; then
  echo "[2.1/8] Submodule update failed, running repair and retry"
  git submodule deinit -f -- buildcores-open-db-cn || true
  rm -rf buildcores-open-db-cn .git/modules/buildcores-open-db-cn
  git submodule sync --recursive
  if ! timeout 180s env GIT_TERMINAL_PROMPT=0 git submodule update --init --recursive --jobs 4; then
    if [[ -f "buildcores-open-db-cn/tools/build_product_facts.py" ]]; then
      echo "[2.1/8] WARNING: submodule refresh timed out; continuing with existing local submodule checkout"
    else
      echo "[2.1/8] WARNING: submodule unavailable and local checkout missing; skip daily pipeline refresh for this deploy"
      SKIP_DAILY_PIPELINE=1
    fi
  fi
fi

echo "[3/8] Prepare backend env"
python -m venv "PCCorner/backend/.venv"
source "PCCorner/backend/.venv/bin/activate"
pip install --upgrade pip
pip install -e "PCCorner/backend"
deactivate

echo "[4/8] Build frontend"
cd "PCCorner/frontend"
npm ci
npm run build
cd "$PROJECT_DIR"

echo "[5/8] Ensure data root exists"
mkdir -p "$DATA_ROOT/releases"

echo "[6/8] Run daily pipeline to publish fresh snapshot"
if [[ "$SKIP_DAILY_PIPELINE" -eq 1 ]]; then
  echo "[6/8] Skipped daily pipeline (no usable submodule checkout). Keeping previous CURRENT snapshot."
else
  PCFACTS_DATA_ROOT="$DATA_ROOT" python data_pipeline/jobs/run_daily_pipeline.py --skip-sync
fi

echo "[7/8] Restart backend/frontend services"
sudo systemctl restart "$BACKEND_SERVICE"
sudo systemctl restart "$FRONTEND_SERVICE"

echo "[8/8] Health checks"
for i in {1..12}; do
  if curl -fsS http://127.0.0.1:8080/health >/dev/null; then
    break
  fi
  sleep 2
done
curl -fsS http://127.0.0.1:8080/health

for i in {1..12}; do
  if curl -I -fsS http://127.0.0.1:3000 >/dev/null; then
    break
  fi
  sleep 2
done
curl -I -fsS http://127.0.0.1:3000

echo "Deploy completed."

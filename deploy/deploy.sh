#!/usr/bin/env bash

set -euo pipefail

TARGET="${TARGET:-pi@raspberrypi.local}"
REMOTE_DIR="${REMOTE_DIR:-/opt/auto-doser}"

echo "Deploying Auto Doser to $TARGET..."

echo "Building frontend..."

(
    cd frontend
    npm ci
    npm run build
)

rsync -av --delete \
    --exclude '.git/' \
    --exclude '.venv/' \
    --exclude '__pycache__/' \
    --exclude '.pytest_cache/' \
    --exclude '.ruff_cache/' \
    --exclude 'frontend/node_modules/' \
    ./ \
    "$TARGET:$REMOTE_DIR/"

echo "Syncing Python environment..."

ssh "$TARGET" \
    "cd '$REMOTE_DIR' && ~/.local/bin/uv sync --locked"

    echo "Restarting Auto Doser service..."
    ssh -t "$TARGET" \
        "sudo systemctl restart auto-doser"
    echo "Auto Doser service restarted."

echo "Deployment complete."

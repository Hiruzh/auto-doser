#!/usr/bin/env bash

set -euo pipefail

echo "Installing system dependencies..."

sudo apt update
sudo apt install -y \
    build-essential \
    swig \
    liblgpio-dev

echo "Ensuring application directory exists..."

sudo mkdir -p /opt/auto-doser
sudo chown -R "$USER:$USER" /opt/auto-doser

echo "Ensuring service user exists..."

if ! id auto-doser >/dev/null 2>&1; then
    sudo useradd \
        --system \
        --home /var/lib/auto-doser \
        --create-home \
        --shell /usr/sbin/nologin \
        auto-doser
fi

echo "Target setup complete."
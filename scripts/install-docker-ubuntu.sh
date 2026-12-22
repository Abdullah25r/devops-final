#!/usr/bin/env bash
# Run on Ubuntu 24.04: sudo bash scripts/install-docker-ubuntu.sh
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo "Run this script with sudo." >&2; exit 1; fi
. /etc/os-release
if [ "$ID" != ubuntu ]; then echo "This installer targets Ubuntu. See Docker's official instructions for your OS." >&2; exit 1; fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl python3
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
docker_codename="${UBUNTU_CODENAME:-$VERSION_CODENAME}"
printf 'deb [arch=%s signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu %s stable\n' "$(dpkg --print-architecture)" "$docker_codename" > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ]; then
    usermod -aG docker "$SUDO_USER"
    echo "Docker installed. Sign out and reconnect before running Docker as $SUDO_USER."
fi
docker --version
docker compose version

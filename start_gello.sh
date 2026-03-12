#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f .env ]; then
    set -a
    source .env
    set +a
fi

CONTAINER_NAME=${CONTAINER_NAME:-gello_${RIG_ID:-000}}

# Verify submodule is cloned
if [ ! -f "${SCRIPT_DIR}/gello_software/ros2/src/franka_gello_state_publisher/setup.py" ]; then
    echo "Initializing submodules..."
    git submodule update --init --recursive
fi

if ! docker image inspect gello_jazzy:latest >/dev/null 2>&1; then
    echo "Building GELLO docker image..."
    docker compose --env-file .env build
fi

docker stop "${CONTAINER_NAME}" 2>/dev/null || true
docker rm -f "${CONTAINER_NAME}" 2>/dev/null || true

echo "Starting GELLO container: ${CONTAINER_NAME}"
echo "  CONFIG_FILE    : ${CONFIG_FILE:-ur_gello.yaml}"
echo "  ROS_DOMAIN_ID  : ${ROS_DOMAIN_ID:-25}"

docker compose --env-file .env up -d gello

echo "GELLO started. Logs: docker logs -f ${CONTAINER_NAME}"

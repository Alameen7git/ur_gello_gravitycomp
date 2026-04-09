#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

ENV_FILE="${1:-.env}"
if [ -f "$ENV_FILE" ]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

CONTAINER_NAME=${CONTAINER_NAME:-gello_${RIG_ID:-000}}

# Resolve CONFIG_PATH (the host path to the YAML mounted into the container):
#   1. CONFIG_YAML in env  → resolve relative to the env file's directory (external configs)
#   2. CONFIG_FILE in env  → resolve relative to this repo's config/ dir (legacy local configs)
#   3. Neither set          → fall back to config/ur_gello.yaml
if [[ -n "${CONFIG_YAML:-}" ]]; then
    ENV_DIR="$(cd "$(dirname "$(readlink -f "$ENV_FILE")")" && pwd)"
    export CONFIG_PATH="${ENV_DIR}/${CONFIG_YAML}"
elif [[ -n "${CONFIG_FILE:-}" ]]; then
    export CONFIG_PATH="${SCRIPT_DIR}/config/${CONFIG_FILE}"
fi
CONFIG_PATH="${CONFIG_PATH:-${SCRIPT_DIR}/config/ur_gello.yaml}"
export CONFIG_PATH

if [[ ! -f "$CONFIG_PATH" ]]; then
    echo "ERROR: Config file not found: $CONFIG_PATH"
    exit 1
fi

# Verify submodule is cloned
if [ ! -f "${SCRIPT_DIR}/gello_software/ros2/src/franka_gello_state_publisher/setup.py" ]; then
    echo "Initializing submodules..."
    git submodule update --init --recursive
fi

if ! docker image inspect gello_jazzy:latest >/dev/null 2>&1; then
    echo "Building GELLO docker image..."
    docker compose build
fi

docker stop "${CONTAINER_NAME}" 2>/dev/null || true
docker rm -f "${CONTAINER_NAME}" 2>/dev/null || true

echo "Starting GELLO container: ${CONTAINER_NAME}"
echo "  CONFIG_PATH    : ${CONFIG_PATH}"
echo "  ROS_DOMAIN_ID  : ${ROS_DOMAIN_ID:-0}"

docker compose up -d gello

echo "GELLO started. Logs: docker logs -f ${CONTAINER_NAME}"

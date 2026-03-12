#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

"${SCRIPT_DIR}/stop_gello.sh"
"${SCRIPT_DIR}/start_gello.sh"

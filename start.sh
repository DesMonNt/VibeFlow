#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $# -eq 0 ]]; then
    echo "Usage: $0 <path-to-project>" >&2
    echo "Example: $0 ~/projects/my-repo" >&2
    exit 1
fi

PROJECT_PATH="$(cd "$1" && pwd)"

if [[ ! -d "$PROJECT_PATH" ]]; then
    echo "Error: '$PROJECT_PATH' is not a directory" >&2
    exit 1
fi

echo "PROJECT_PATH=$PROJECT_PATH" > "$SCRIPT_DIR/.env"

echo "Project : $PROJECT_PATH"
echo "Starting container..."

docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d --build

echo ""
echo "Container is up."
echo "  VS Code: 'Dev Containers: Reopen in Container'"
echo "  Terminal: docker compose exec ds-agent bash"

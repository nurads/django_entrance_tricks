#!/usr/bin/env bash
# One-time server bootstrap (packages, PgBouncer install, nginx, app service).
#
# Usage:
#   ./scripts/setup-production.sh              # full bootstrap
#   ./scripts/setup-production.sh pgbouncer   # only PgBouncer tasks
#   ./scripts/setup-production.sh nginx
#   ./scripts/setup-production.sh installation
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
ANSIBLE_DIR="$REPO_ROOT/config/ansible"

cd "$REPO_ROOT"

if ! command -v ansible-playbook &>/dev/null; then
  echo "Error: ansible-playbook not found. Install Ansible first."
  exit 1
fi

TAGS="${1:-}"

export ANSIBLE_CONFIG="$ANSIBLE_DIR/ansible.cfg"

if [[ -n "$TAGS" ]]; then
  echo "==> Bootstrapping — tags: $TAGS"
  ansible-playbook -i "$ANSIBLE_DIR/in.yml" "$ANSIBLE_DIR/ubuntu.yml" \
    --ask-pass --ask-become-pass \
    --tags "$TAGS"
else
  echo "==> Full bootstrap"
  ansible-playbook -i "$ANSIBLE_DIR/in.yml" "$ANSIBLE_DIR/ubuntu.yml" \
    --ask-pass --ask-become-pass
fi

echo "==> Bootstrap finished."

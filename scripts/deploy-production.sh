#!/usr/bin/env bash
# Deploy the latest code to production (Ansible).
#
# Usage:
#   ./scripts/deploy-production.sh              # full deploy (migrate + collectstatic + reload)
#   ./scripts/deploy-production.sh migrate      # only migrations
#   ./scripts/deploy-production.sh collectstatic
#   ./scripts/deploy-production.sh pgbouncer
#   ./scripts/deploy-production.sh nginx
#   ./scripts/deploy-production.sh restart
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
  echo "==> Deploying — tags: $TAGS"
  ansible-playbook -i "$ANSIBLE_DIR/in.yml" "$ANSIBLE_DIR/deploy.yml" \
    --ask-pass --ask-become-pass \
    --tags "$TAGS"
else
  echo "==> Full deploy"
  ansible-playbook -i "$ANSIBLE_DIR/in.yml" "$ANSIBLE_DIR/deploy.yml" \
    --ask-pass --ask-become-pass
fi

echo "==> Deployment finished."

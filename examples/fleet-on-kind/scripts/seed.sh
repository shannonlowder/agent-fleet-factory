#!/usr/bin/env bash
# Create the three Forgejo accounts and their tokens, store each token in its own Secret, load the fleet code,
# then run the seed step (repository + first issue). Passwords are random and never printed.
set -euo pipefail
ctx=(--context "kind-${CLUSTER:-fleet-on-kind}")
here=$(cd "$(dirname "$0")/.." && pwd)
k() { kubectl "${ctx[@]}" "$@"; }
forgejo() { k exec deploy/forgejo -- forgejo "$@"; }

for user in factory implementer reviewer; do
  admin=(); [ "$user" = factory ] && admin=(--admin)
  forgejo admin user create "${admin[@]}" --username "$user" --email "$user@fleet.example" \
    --password "$(head -c 24 /dev/urandom | base64 | tr -d '/+=')" --must-change-password=false >/dev/null
  token=$(forgejo admin user generate-access-token --username "$user" --token-name fleet --raw \
    --scopes write:repository,write:issue,write:user)
  k create secret generic "token-$user" --from-literal=token="$token" --dry-run=client -o yaml | k apply -f - >/dev/null
  echo "account $user ready"
done

k create configmap fleet-code --from-file="$here/fleet/agent.py" --from-file="$here/fleet/model.py" \
  --dry-run=client -o yaml | k apply -f - >/dev/null
k create configmap fleet-model --from-literal=MODEL="${MODEL:-stub}" \
  ${MODEL_BASE_URL:+--from-literal=MODEL_BASE_URL="$MODEL_BASE_URL"} \
  ${MODEL_NAME:+--from-literal=MODEL_NAME="$MODEL_NAME"} \
  --dry-run=client -o yaml | k apply -f - >/dev/null
if [ -n "${MODEL_API_KEY:-}" ]; then
  k create secret generic fleet-model-key --from-literal=key="$MODEL_API_KEY" --dry-run=client -o yaml | k apply -f - >/dev/null
fi

"$here/scripts/job.sh" seed factory

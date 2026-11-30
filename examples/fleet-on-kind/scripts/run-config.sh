#!/usr/bin/env bash
# Write the run's settings into the fleet-run ConfigMap the Jobs read:
#   MODEL (stub | harness), GOOSE_MODEL and OLLAMA_HOST (harness), FAULT (negative run), ISSUE (which run to grade)
set -euo pipefail
args=(--from-literal=MODEL="${MODEL:-stub}")
for v in GOOSE_MODEL OLLAMA_HOST FAULT ISSUE; do
  [ -n "${!v:-}" ] && args+=(--from-literal="$v=${!v}")
done
kubectl --context "kind-${CLUSTER:-fleet-on-kind}" create configmap fleet-run "${args[@]}" --dry-run=client -o yaml \
  | kubectl --context "kind-${CLUSTER:-fleet-on-kind}" apply -f - >/dev/null

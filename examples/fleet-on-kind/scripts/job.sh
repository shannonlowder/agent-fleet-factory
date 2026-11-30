#!/usr/bin/env bash
# Run one fleet step as a Job and wait for it: scripts/job.sh ROLE IDENTITY
# Prints the Job's log and exits with its result.
set -euo pipefail
role=$1 identity=$2
ctx=(--context "kind-${CLUSTER:-fleet-on-kind}")
here=$(cd "$(dirname "$0")/.." && pwd)
kubectl "${ctx[@]}" delete job "fleet-$role" --ignore-not-found --wait=true >/dev/null
sed -e "s/__ROLE__/$role/g" -e "s/__IDENTITY__/$identity/g" "$here/manifests/agent-job.yaml" \
  | kubectl "${ctx[@]}" apply -f - >/dev/null
# Wait for either outcome; whichever condition comes first ends the wait.
for _ in $(seq 1 150); do
  done_=$(kubectl "${ctx[@]}" get job "fleet-$role" -o jsonpath='{.status.succeeded}{"/"}{.status.failed}')
  case "$done_" in 1/*) ok=1; break ;; */1) ok=0; break ;; esac
  sleep 2
done
kubectl "${ctx[@]}" logs "job/fleet-$role" || true
[ "${ok:-0}" = 1 ] || { echo "step $role failed" >&2; exit 1; }

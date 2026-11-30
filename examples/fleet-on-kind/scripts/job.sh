#!/usr/bin/env bash
# Run one fleet step as a Job and wait for it: scripts/job.sh ROLE IDENTITY
# The implementer's edit container comes from manifests/edit-$MODEL.yaml (stub by default).
# Prints the Job's log and exits with its result.
set -euo pipefail
role=$1 identity=$2
ctx=(--context "kind-${CLUSTER:-fleet-on-kind}")
here=$(cd "$(dirname "$0")/.." && pwd)
kubectl "${ctx[@]}" delete job "fleet-$role" --ignore-not-found --wait=true >/dev/null
if [ "$role" = implementer ]; then
  edit="$here/manifests/edit-${MODEL:-stub}.yaml"
  [ -f "$edit" ] || { echo "no edit step for MODEL=${MODEL:-}" >&2; exit 2; }
  awk -v f="$edit" '/^__EDIT__$/ { while ((getline l < f) > 0) print l; next } { print }' \
    "$here/manifests/implementer-job.yaml"
else
  sed -e "s/__ROLE__/$role/g" -e "s/__IDENTITY__/$identity/g" "$here/manifests/agent-job.yaml"
fi | kubectl "${ctx[@]}" apply -f - >/dev/null
for _ in $(seq 1 900); do
  state=$(kubectl "${ctx[@]}" get job "fleet-$role" -o jsonpath='{.status.succeeded}{"/"}{.status.failed}')
  case "$state" in 1/*) ok=1; break ;; */1) ok=0; break ;; esac
  sleep 2
done
kubectl "${ctx[@]}" logs "job/fleet-$role" --all-containers --prefix=false || true
[ "${ok:-0}" = 1 ] || { echo "step $role failed" >&2; exit 1; }

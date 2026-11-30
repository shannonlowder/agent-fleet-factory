CLUSTER := fleet-on-kind
CONFIG  := kind-config.yaml
KUBECTL := kubectl --context kind-$(CLUSTER)
export CLUSTER

.PHONY: up forge seed run check down demo smoke test

## up: create the kind cluster (no-op if it exists)
up:
	@if kind get clusters 2>/dev/null | grep -qx '$(CLUSTER)'; then \
		echo "cluster $(CLUSTER) already exists"; \
	else \
		kind create cluster --config $(CONFIG); \
	fi

## forge: start Forgejo in the cluster and wait until it answers
forge:
	$(KUBECTL) apply -f manifests/forgejo.yaml
	$(KUBECTL) rollout status deploy/forgejo --timeout=180s

## seed: accounts, tokens, the repository and the first issue
seed:
	scripts/seed.sh

## run: the implementer turns the issue into a pull request, then the reviewer reviews it
run:
	scripts/job.sh implementer implementer
	scripts/job.sh reviewer reviewer

## check: grade the run record's intended outcome; fails unless it was achieved
check:
	scripts/job.sh check factory

## demo: everything, and leave the cluster up to look around
demo: up forge seed run check

## down: delete the cluster
down:
	@if kind get clusters 2>/dev/null | grep -qx '$(CLUSTER)'; then \
		kind delete cluster --name $(CLUSTER); \
	else \
		echo "cluster $(CLUSTER) not present"; \
	fi

## smoke: the demo, then delete the cluster whatever happened; exits non-zero if any step failed
smoke:
	@rc=0; $(MAKE) demo || rc=$$?; $(MAKE) down; exit $$rc

## test: unit tests for the fleet's rules (no cluster needed)
test:
	cd fleet && python3 -m unittest -v

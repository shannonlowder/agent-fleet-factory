CLUSTER := fleet-on-kind
CONFIG  := kind-config.yaml
KUBECTL := kubectl --context kind-$(CLUSTER)
MODEL   ?= stub
export CLUSTER MODEL GOOSE_MODEL OLLAMA_HOST

.PHONY: up forge seed run check negative demo demo-real down smoke test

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

## seed: accounts, tokens, the repository and issue #1
seed:
	scripts/seed.sh

## run: the implementer turns the oldest open issue into a pull request, then the reviewer reviews it
run:
	scripts/run-config.sh
	scripts/job.sh implementer implementer
	scripts/job.sh reviewer reviewer

## check: grade issue #1's run record; fails unless it was achieved
check:
	ISSUE=1 scripts/run-config.sh
	scripts/job.sh check factory

## negative: a run that must fail. A second issue gets a change with a file it doesn't name (FAULT=stray-file);
## the reviewer must request changes, and the check must grade the latest run record not_achieved.
## (Forgejo numbers issues and pull requests in one sequence, so the check takes the latest record, not a number.)
negative:
	scripts/job.sh issue factory
	MODEL=stub FAULT=stray-file scripts/run-config.sh
	scripts/job.sh implementer implementer
	scripts/job.sh reviewer reviewer | tee /dev/stderr | grep -q 'REQUEST_CHANGES'
	scripts/run-config.sh
	@if scripts/job.sh check factory > .negative.log 2>&1; then \
		cat .negative.log; echo "the check passed a run it should have failed" >&2; rm -f .negative.log; exit 1; \
	fi; cat .negative.log; grep -q '"grade": "not_achieved"' .negative.log; rc=$$?; rm -f .negative.log; exit $$rc

## demo: everything with the stub, leaving the cluster up to look around
demo: up forge seed run check

## demo-real: the same with goose and a local model, e.g.
##   make demo-real GOOSE_MODEL=qwen2.5-coder:7b OLLAMA_HOST=http://host.docker.internal:11434
demo-real:
	@[ -n "$(GOOSE_MODEL)" ] && [ -n "$(OLLAMA_HOST)" ] || { echo "set GOOSE_MODEL and OLLAMA_HOST" >&2; exit 2; }
	$(MAKE) up forge seed run check MODEL=harness

## down: delete the cluster
down:
	@if kind get clusters 2>/dev/null | grep -qx '$(CLUSTER)'; then \
		kind delete cluster --name $(CLUSTER); \
	else \
		echo "cluster $(CLUSTER) not present"; \
	fi

## smoke: demo and negative, then delete the cluster whatever happened; exits non-zero if any step failed
smoke:
	@rc=0; $(MAKE) demo negative || rc=$$?; $(MAKE) down; exit $$rc

## test: unit tests for the fleet's rules (no cluster needed)
test:
	cd fleet && python3 -m unittest -v

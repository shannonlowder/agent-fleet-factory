# fleet-on-kind

A small agent fleet on your laptop that turns one issue into one reviewed pull request. It runs on a [kind](https://kind.sigs.k8s.io/) cluster, so everything stays in Docker on your machine. You don't need to know Kubernetes. Chapter 2 walks through it.

## Prerequisites

- Docker (running)
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- make, bash, python3 (only for `make test`)

## Run it

```bash
make demo      # create the cluster, start Forgejo, seed it, run the fleet, grade the outcome
make down      # delete the cluster when you're done
```

`make smoke` does the same as `demo` and then deletes the cluster. CI runs it on every change to this directory.

## What happens

1. **A forge.** `make forge` starts one [Forgejo](https://forgejo.org/) in the cluster.
2. **Three identities.** `make seed` creates three accounts: `factory` (owns the repository and grades the run), `implementer` and `reviewer`. Each gets its own token in its own Secret. It then creates the repository `factory/app` and opens issue #1: *Append this line to `README.md`: Hello from the fleet.*
3. **The implementer.** One pod, three containers:
   - **prepare** (code) claims the oldest unassigned issue, checks the repository out, and writes the task;
   - **edit** changes the files, and that's all it can do: it gets no forge token;
   - **publish** (code) pushes the changes to a branch, opens a pull request that says `Closes #1`, and writes a **run record** on the issue with the outcome it intends.
4. **The reviewer.** It reviews each open pull request it didn't write, against fixed rules:
   - the pull request names its issue;
   - the author claimed that issue;
   - the change stays in the files the issue names;
   - a reviewer never reviews its own work.

   If every rule holds, it approves; otherwise it requests changes.
5. **The check.** It grades the run record. A run is *achieved* only when one identity turned the issue into a pull request that a different identity approved. `make check` exits non-zero otherwise.
6. **The failing run.** `make negative` opens a second issue and injects a fault: the edit step also writes a file the issue doesn't name. The reviewer must request changes, and the check must grade the run *not_achieved*. CI runs it, so a check that passes everything would fail the build.

The code decides what happens next; the edit step only changes files.

## The edit step

| `MODEL` | What edits the files |
|---|---|
| `stub` (default) | Not a model. It applies the change the issue spells out. CI uses it, so the run proves the fleet's control flow without an API key, a bill, or a model's day-to-day variation. |
| `harness` | [goose](HARNESS.md), an off-the-shelf coding agent, against a local model in Ollama. Run it with `make demo-real GOOSE_MODEL=<model> OLLAMA_HOST=http://host.docker.internal:11434`. The model needs tool calling. **Not run in CI.** HARNESS.md says why goose and what else was compared. |

## Targets

| Target | What it does |
|---|---|
| `make up` / `make down` | Create or delete the `fleet-on-kind` cluster. |
| `make forge` | Start Forgejo and wait until it's ready. |
| `make seed` | Accounts, tokens, the repository and issue #1. |
| `make run` | The implementer step, then the reviewer step. |
| `make negative` | The failing run: a second issue with an injected stray file; passes only if the reviewer and the check catch it. |
| `make demo-real` | `demo` with goose and a local model (`GOOSE_MODEL`, `OLLAMA_HOST`). |
| `make check` | Grade the outcome; exits non-zero unless it was achieved. |
| `make demo` | `up forge seed run check`, leaving the cluster up. |
| `make smoke` | `demo` and `negative`, then `down` whatever happened. CI runs this. |
| `make test` | Unit tests for the claim, review, workspace and grading rules (no cluster). |

## Files

- `kind-config.yaml`: the cluster.
- `manifests/forgejo.yaml`: the forge (image pinned by digest, data deleted with the cluster).
- `manifests/implementer-job.yaml`: the implementer's three-container pod. Its edit container comes from `manifests/edit-stub.yaml` or `manifests/edit-harness.yaml`.
- `manifests/agent-job.yaml`: the Job every other step runs in.
- `fleet/agent.py`: the steps and their rules. `fleet/model.py`: the stub and the task text. Both are stdlib Python.
- `scripts/seed.sh`, `scripts/job.sh`, `scripts/run-config.sh`: the glue `make` calls.
- `HARNESS.md`: why goose, and what it was compared with.

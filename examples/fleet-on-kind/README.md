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
3. **The implementer.** A Job running as `implementer`:
   - claims the oldest unassigned issue by assigning it to itself;
   - asks the model for the change, and pushes it to a branch;
   - opens a pull request that says `Closes #1`;
   - writes a **run record** on the issue, with the outcome it intends.
4. **The reviewer.** A Job running as `reviewer` reviews each open pull request it didn't write, against fixed rules:
   - the pull request names its issue;
   - the author claimed that issue;
   - the change stays in the files the issue names;
   - a reviewer never reviews its own work.

   If every rule holds, it approves; otherwise it requests changes.
5. **The check.** A Job running as `factory` grades the run record's intended outcome. The run is *achieved* only when one identity turned the issue into a pull request that a different identity approved. `make check` exits non-zero otherwise.

The code decides what happens next. The model only writes the change. Each Job mounts only its own token, so one identity can't act as another.

## The model

| `MODEL` | What it is |
|---|---|
| `stub` (default) | Not a model. It applies the change the issue spells out. CI uses it, so the run proves the fleet's control flow without an API key, a bill, or a model's day-to-day variation. |
| `openai` | Any OpenAI-compatible chat endpoint, such as a local Ollama: `MODEL=openai MODEL_BASE_URL=http://host.docker.internal:11434/v1 MODEL_NAME=<model> make demo`. Set `MODEL_API_KEY` for a hosted one; it goes into a Secret. **Not run in CI.** |

## Targets

| Target | What it does |
|---|---|
| `make up` / `make down` | Create or delete the `fleet-on-kind` cluster. |
| `make forge` | Start Forgejo and wait until it's ready. |
| `make seed` | Accounts, tokens, the repository and issue #1. |
| `make run` | The implementer step, then the reviewer step. |
| `make check` | Grade the outcome; exits non-zero unless it was achieved. |
| `make demo` | `up forge seed run check`, leaving the cluster up. |
| `make smoke` | `demo`, then `down` whatever happened. |
| `make test` | Unit tests for the claim, review and grading rules (no cluster). |

## Files

- `kind-config.yaml`: the cluster.
- `manifests/forgejo.yaml`: the forge (image pinned by digest, data deleted with the cluster).
- `manifests/agent-job.yaml`: the Job template every fleet step runs in.
- `fleet/agent.py`: the steps and their rules. `fleet/model.py`: the model choice. Both are stdlib Python.
- `scripts/seed.sh`, `scripts/job.sh`: the glue `make` calls.

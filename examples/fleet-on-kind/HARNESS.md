# Which coding agent the implementer runs

**Chosen: [goose](https://github.com/aaif-goose/goose) 1.61.1**, pinned by digest in `manifests/edit-harness.yaml`.

**Read 2026-11-30.** Each figure below comes from the project's own repository, its latest release and its docs on that date (*observed*). The field moves monthly, so recheck before you copy the choice.

## What the example needs from a harness

1. **Headless.** It takes a task, edits files, and exits, with no prompt waiting for a person.
2. **Runs in a container.** It's published as an image or installs into one.
3. **A local model.** It works against Ollama or another OpenAI-compatible endpoint, so a reader needs no account.
4. **Settings from the environment.** Then the Job spec is the whole configuration.
5. **An open licence**, and a release in the last few months.

## The candidates

| Harness | Licence | Latest release | Headless | Local model | Container image |
|---|---|---|---|---|---|
| goose | Apache-2.0 | v1.61.1, 2026-11-26 | `goose run --no-session -t "<task>"`, `GOOSE_MODE=auto` | Ollama provider (`OLLAMA_HOST`); OpenAI-compatible via `OPENAI_HOST` | `ghcr.io/aaif-goose/goose`, has git, runs as a non-root user |
| OpenCode | MIT | v1.19.6, 2026-11-17 | `opencode run "<prompt>"` | Ollama; a custom OpenAI-compatible provider is declared in a JSON config file | not checked |
| Codex CLI | Apache-2.0 | rust-v0.172.0, 2026-11-24 | `codex exec` | not checked | not checked |
| OpenHands | MIT | v1.47.0, 2026-11-29 | a platform: local, Docker, VM or hosted agent backends | not checked | not checked |
| Aider | Apache-2.0 | v0.86.0, 2025-08-09 | not checked | not checked | not checked |

## Why goose

- **It meets all five needs with nothing to template.** Every setting is an environment variable, and the published image runs as-is.
- **OpenCode** came close. A custom endpoint needs a JSON config file, and I didn't confirm a published image.
- **Codex CLI** is built by a model vendor. A vendor-neutral harness fits a book about fleets across many providers better. *Inferred*: that's a judgement, not a measurement.
- **OpenHands** is a platform with its own agent servers. That's more than one step in a Job needs.
- **Aider** has had no release in over 15 months.

## How the example limits it

goose runs as the implementer's middle container, between two steps that are plain code (`fleet/agent.py`):

- **prepare** claims the issue, checks out the repository into `/work/repo`, and writes the task.
- **edit** is goose. It gets no forge token, so the only thing it can affect is the files it leaves in `/work/repo`.
- **publish** pushes those changes, opens the pull request, and writes the run record.

The reviewer then judges the result by the same rules it applies to the stub. Changing the harness changes one container; the fleet's control flow stays the same.

## Proven once, by hand (2026-11-30, *observed*)

`make demo-real GOOSE_MODEL=qwen3-coder-32k:latest OLLAMA_HOST=http://host.docker.internal:11434`, run on an Apple-silicon Mac with kind 0.33.0 (node image `kindest/node:v1.37.0`) and Ollama serving qwen3-coder-32k (a 30.5B model, Q4_K_M, digest `9d3c06066e8d`):

- goose listed the files, read `README.md`, and appended the line with its `edit` tool;
- `publish` pushed one file and opened pull request #2, and the reviewer approved it;
- the check graded the run `achieved`: "pull request #2 by implementer, approved by reviewer".

The implementer's pod took 35 seconds, and the whole `make demo-real` took 91 seconds, cluster creation included. One run proves the path works; it isn't evidence of how often a model gets the change right.

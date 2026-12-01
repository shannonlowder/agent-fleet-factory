# prerequisites

Appendix B's check. It answers one question: is this machine ready to run the book's examples?

```bash
examples/prerequisites/check.sh
```

It prints one line per prerequisite and exits non-zero if any is missing, naming each one:

- Docker, installed **and running** (kind starts its nodes as containers)
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- make, bash, git
- python3, 3.8 or later (the fleet's unit tests)

CI runs it on a clean GitHub-hosted runner after installing only kind, so the list stays honest: a prerequisite the examples need but this list forgets fails the fleet job, not this one. CI also runs it with a command that can't exist (`PREREQS=no-such-command-for-this-check`) and fails the build unless the check fails, so a check that passes everything can't slip through.

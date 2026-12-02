#!/usr/bin/env bash
# Appendix B's check: is this machine ready to run the book's examples?
# Prints one line per prerequisite and exits non-zero if any is missing, naming each one.
# PREREQS overrides the command list (CI uses it to prove the check can fail).
set -uo pipefail

prereqs=${PREREQS:-"docker kind kubectl make bash python3 git"}
missing=()

for cmd in $prereqs; do
	if path=$(command -v "$cmd" 2>/dev/null); then
		printf 'ok       %-8s %s\n' "$cmd" "$path"
	else
		printf 'MISSING  %s\n' "$cmd"
		missing+=("$cmd")
	fi
done

# Docker has to be running, not just installed: kind starts its nodes as containers.
if [[ " $prereqs " == *" docker "* ]] && command -v docker >/dev/null 2>&1; then
	if docker info >/dev/null 2>&1; then
		echo "ok       docker daemon is running"
	else
		echo "MISSING  a running docker daemon (start Docker Desktop, colima or dockerd)"
		missing+=("docker-daemon")
	fi
fi

# The fleet's unit tests need Python 3.8 or later.
if [[ " $prereqs " == *" python3 "* ]] && command -v python3 >/dev/null 2>&1; then
	if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'; then
		echo "ok       python3 is $(python3 -c 'import platform; print(platform.python_version())')"
	else
		echo "MISSING  python3 3.8 or later"
		missing+=("python3>=3.8")
	fi
fi

if ((${#missing[@]})); then
	echo "not ready: ${missing[*]}" >&2
	exit 1
fi
echo "ready: every prerequisite is present"

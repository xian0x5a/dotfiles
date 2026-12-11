#!/usr/bin/env bash

set -euo pipefail

# Check the install location as well as PATH: a shell started before the
# install does not have ~/.elan/bin on PATH yet.
if command -v elan >/dev/null 2>&1 || [ -x "$HOME/.elan/bin/elan" ]; then
    printf '%s\n' 'elan is installed' >&2
    exit 100
fi

printf '%s\n' 'elan is missing; install needed' >&2
exit 0

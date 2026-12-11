#!/usr/bin/env bash

set -euo pipefail

installer_script_path=$(mktemp "${TMPDIR:-/tmp}/elan-init.XXXXXX")
trap 'rm -f "$installer_script_path"' EXIT

curl --proto '=https' --tlsv1.2 -sSf https://elan.lean-lang.org/elan-init.sh -o "$installer_script_path"

# --default-toolchain none: projects pin their toolchain in `lean-toolchain`,
# and elan never deletes toolchains itself, so a default `stable` would keep
# every release it resolves to (~580 MB compressed each).
# --no-modify-path: the shell package puts ~/.elan/bin on PATH.
sh "$installer_script_path" -y --no-modify-path --default-toolchain none

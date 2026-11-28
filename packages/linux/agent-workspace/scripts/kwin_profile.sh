#!/bin/sh
# Keeps one saved profile in sync with the repo copy. profiles.json also holds profiles
# agents save through profile_put, so the file itself stays live-local.
set -eu

action=${1:-}
profile_json="$DOTMAN_PACKAGE_ROOT/files/profiles/kwin.json"
# The npm binary, not the ~/.local/bin wrapper: profile commands never start KWin.
workspace_bin="$HOME/.npm/bin/agent-workspace-linux"

case "$action" in
probe)
    # A first push installs the binary later in the same run.
    [ -x "$workspace_bin" ] || exit 0
    saved=$("$workspace_bin" profile get kwin 2>/dev/null) || exit 0
    node -e '
const { readFileSync } = require("node:fs");
const { isDeepStrictEqual } = require("node:util");
const saved = JSON.parse(process.argv[1]);
const wanted = JSON.parse(readFileSync(process.argv[2], "utf8"));
process.exit(isDeepStrictEqual(saved, wanted) ? 100 : 0);
' "$saved" "$profile_json"
    ;;
apply)
    "$workspace_bin" profile put --json "$profile_json" --replace >/dev/null
    ;;
*)
    printf 'usage: %s probe|apply\n' "${0##*/}" >&2
    exit 64
    ;;
esac

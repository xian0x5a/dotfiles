#!/bin/sh

set -eu

usage() {
    printf 'usage: %s --name <name> [--link-command] [--exec-prefix <prefix>]\n' "${0##*/}" >&2
    exit 64
}

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$script_dir/appimage_paths.sh"
parse_appimage_args "$@"
[ -z "$url" ] && [ "$url_command" = false ] || usage
set_appimage_paths

desktop_entry=""
[ ! -f "$record_path" ] || desktop_entry=$(head -n 1 "$record_path")
integrated_stat=""
[ ! -f "$integrated_stat_path" ] || integrated_stat=$(cat "$integrated_stat_path")

desktop_exec_matches() {
    EXPECTED="$1" awk '
        BEGIN { expected = ENVIRON["EXPECTED"] }
        /^Exec=/ {
            val = substr($0, 6)
            if (val == expected || index(val, expected " ") == 1) found = 1
            exit
        }
        END { exit(found ? 0 : 1) }
    ' "$2"
}

missing=""
if [ ! -x "$appimage_path" ]; then
    missing="$missing AppImage"
# The app replaces its AppImage when it updates, and the new build may bundle
# a different desktop entry or icons.
elif [ "$(appimage_stat)" != "$integrated_stat" ]; then
    missing="$missing current-integration"
fi
if [ ! -f "$desktop_entry" ]; then
    missing="$missing desktop-entry"
elif ! desktop_exec_matches "$(expected_desktop_exec)" "$desktop_entry"; then
    missing="$missing desktop-exec"
fi
if [ "$link_command" = true ]; then
    if [ -n "$exec_prefix" ]; then
        if [ -L "$command_path" ] || [ ! -x "$command_path" ] || [ "$(cat -- "$command_path" 2>/dev/null || true)" != "$(expected_command_wrapper)" ]; then
            missing="$missing command-wrapper"
        fi
    elif [ "$(readlink -- "$command_path" || true)" != "$appimage_path" ]; then
        missing="$missing command-link"
    fi
fi

if [ -z "$missing" ]; then
    printf 'AppImage already installed: %s\n' "$appimage_path" >&2
    exit 100
fi

printf 'AppImage %s missing:%s\n' "$name" "$missing" >&2
exit 0

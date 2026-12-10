#!/bin/sh

# Installs an AppImage that updates itself at ~/Applications/<name>.AppImage and
# adds its desktop entry and icons. Only the first download is ours: afterwards
# the app replaces that file in place, so an existing AppImage is never
# re-downloaded, only re-integrated, which the probe asks for once the file
# changes.

set -eu

usage() {
    printf 'usage: %s --name <name> [--link-command] [--drop-mime-types] [--drop-no-sandbox] [--exec-prefix <prefix>] (--url <url> | --url-command <command> [<arg>...])\n' "${0##*/}" >&2
    exit 64
}

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$script_dir/appimage_paths.sh"
parse_appimage_args "$@"
shift "$option_count"
# Exactly one URL source: a fixed --url, or --url-command to look it up.
[ -n "$url" ] || [ "$url_command" = true ] || usage
[ -z "$url" ] || [ "$url_command" = false ] || usage
set_appimage_paths

download_appimage() {
    mkdir -p "$appimage_dir"
    curl -fL --retry 3 -o "$appimage_path.part" "$url"
    chmod 755 "$appimage_path.part"
    mv "$appimage_path.part" "$appimage_path"
}

# Extracts only metadata; the runtime handles --appimage-extract before the
# app starts, so this works for apps that treat arguments as CLI commands.
extract_metadata() {
    (
        cd "$extract_dir"
        "$appimage_path" --appimage-extract '*.desktop' >/dev/null
        "$appimage_path" --appimage-extract 'usr/share/icons/*' >/dev/null
        # The runtime's * stops at /, so these extract only root-level icons.
        "$appimage_path" --appimage-extract '*.png' >/dev/null
        "$appimage_path" --appimage-extract '*.svg' >/dev/null
    )
}

# Sets $source_entry and $icon_files (relative to $icon_root), failing before
# anything installed is touched.
locate_metadata() {
    squashfs_root=$extract_dir/squashfs-root
    source_entry=$(find "$squashfs_root" -maxdepth 1 -name '*.desktop')
    if [ "$(printf '%s\n' "$source_entry" | grep -c .)" -ne 1 ]; then
        printf 'error: expected one top-level desktop entry in %s\n' "$appimage_path" >&2
        exit 65
    fi

    icon_name=$(sed -n 's/^Icon=//p' "$source_entry" | head -n 1)
    icon_root=$squashfs_root/usr/share/icons
    icon_files=""
    if [ -n "$icon_name" ] && [ -d "$icon_root" ]; then
        icon_files=$(cd "$icon_root" && find . -path "*/apps/$icon_name.*")
    fi
    # electron-builder always ships the icon tree; AppImages built otherwise,
    # such as Alma's, may ship only the root icon the AppImage format requires.
    [ -n "$icon_files" ] || stage_root_icon
}

# Size directories the hicolor theme lists. Icon loaders skip unlisted ones,
# so an icon placed in, say, 1024x1024 would never show.
hicolor_png_sizes='16x16 22x22 24x24 32x32 36x36 48x48 64x64 72x72 96x96 128x128 192x192 256x256 512x512'

# Prints a PNG's <width>x<height>, which its IHDR chunk stores at byte 16 as
# two big-endian 32-bit integers.
png_size() {
    od -An -tu1 -j16 -N8 -- "$1" | {
        read -r w1 w2 w3 w4 h1 h2 h3 h4
        printf '%sx%s\n' \
            "$(((w1 << 24) | (w2 << 16) | (w3 << 8) | w4))" \
            "$(((h1 << 24) | (h2 << 16) | (h3 << 8) | h4))"
    }
}

# Copies the root <Icon>.png (or .svg when there is no PNG) into a hicolor
# tree of its own, so install_icons handles it like a shipped tree. PNG comes
# first because Qt shells render SVG icons without their CSS.
stage_root_icon() {
    root_icon=$squashfs_root/$icon_name
    if [ -n "$icon_name" ] && [ -f "$root_icon.png" ]; then
        root_icon=$root_icon.png
        icon_size=$(png_size "$root_icon")
        case " $hicolor_png_sizes " in
            *" $icon_size "*) ;;
            *)
                printf 'error: root icon %s.png in %s is %s, not a hicolor size\n' "$icon_name" "$appimage_path" "$icon_size" >&2
                exit 65
                ;;
        esac
        icon_file=hicolor/$icon_size/apps/$icon_name.png
    elif [ -n "$icon_name" ] && [ -f "$root_icon.svg" ]; then
        root_icon=$root_icon.svg
        icon_file=hicolor/scalable/apps/$icon_name.svg
    else
        printf 'error: no usr/share/icons/*/apps/%s.* or root %s.png/.svg in %s\n' "$icon_name" "$icon_name" "$appimage_path" >&2
        exit 65
    fi
    icon_root=$extract_dir/root-icon
    mkdir -p "$icon_root/${icon_file%/*}"
    cp -L "$root_icon" "$icon_root/$icon_file"
    icon_files=./$icon_file
}

# Removes what the previous integration recorded, so an upstream rename of the
# desktop entry or icon leaves nothing stale behind.
remove_recorded_files() {
    [ -f "$record_path" ] || return 0
    while IFS= read -r recorded_file; do
        rm -f -- "$recorded_file"
    done <"$record_path"
}

install_desktop_entry() {
    desktop_entry=$applications_dir/${source_entry##*/}
    # Apps that register their own hidden URL-handler entry at runtime would
    # otherwise appear twice in "Open with" choosers for their schemes.
    drop_mime_types_script=
    [ "$drop_mime_types" = false ] || drop_mime_types_script='/^MimeType=/d'
    # electron-builder's legacy AppImage runtime writes --no-sandbox into Exec,
    # which turns Chromium's sandbox off even where the kernel supports it.
    drop_no_sandbox_script=
    # Loops so a repeated flag goes too.
    [ "$drop_no_sandbox" = false ] || drop_no_sandbox_script='/^Exec=/{:a;s/ --no-sandbox\( \|$\)/\1/;ta;}'
    # Point Exec at the stable AppImage path (with optional prefix), keeping upstream arguments.
    exec_replacement=$(expected_desktop_exec | sed 's/[&|\\]/\\&/g')
    mkdir -p "$applications_dir"
    sed \
        -e "s|^Exec=[^ ]*|Exec=$exec_replacement|" \
        -e "s|^TryExec=.*|TryExec=$appimage_path|" \
        -e "$drop_mime_types_script" \
        -e "$drop_no_sandbox_script" \
        "$source_entry" >"$desktop_entry"
    printf '%s\n' "$desktop_entry" >>"$record_path.part"
}

install_icons() {
    mkdir -p "$icons_dir"
    (cd "$icon_root" && printf '%s\n' "$icon_files" | xargs cp -L --parents -t "$icons_dir")
    printf '%s\n' "$icon_files" | sed "s|^\./|$icons_dir/|" >>"$record_path.part"
}

if [ ! -x "$appimage_path" ]; then
    # Looked up only when downloading, so re-integrating after the app updates
    # itself needs no network.
    if [ "$url_command" = true ]; then
        url=$("$@")
    fi
    download_appimage
fi
# Taken before extracting, so an update landing mid-integration leaves a
# mismatch and the next push re-integrates.
integrated_stat=$(appimage_stat)

extract_dir=$(mktemp -d)
trap 'rm -rf "$extract_dir"' EXIT
extract_metadata
locate_metadata

mkdir -p "$record_dir"
: >"$record_path.part"
remove_recorded_files
install_desktop_entry
install_icons
mv "$record_path.part" "$record_path"

# Registers MimeType handlers such as x-scheme-handler links.
update-desktop-database "$applications_dir"

if [ "$link_command" = true ]; then
    mkdir -p "$command_dir"
    if [ -n "$exec_prefix" ]; then
        expected_command_wrapper >"$command_path.part"
        chmod 755 "$command_path.part"
        mv -f "$command_path.part" "$command_path"
    else
        ln -sfn "$appimage_path" "$command_path"
    fi
fi

# Written last, so a failed integration keeps the old stat and the probe retries.
printf '%s\n' "$integrated_stat" >"$integrated_stat_path"

printf 'AppImage installed: %s\n' "$appimage_path" >&2

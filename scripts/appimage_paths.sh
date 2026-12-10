# Shared by AppImage helpers; sourced, not executed. Callers define usage().

appimage_dir=$HOME/Applications
applications_dir=${XDG_DATA_HOME:-$HOME/.local/share}/applications
icons_dir=${XDG_DATA_HOME:-$HOME/.local/share}/icons
command_dir=$HOME/.local/bin
# Per-AppImage records: <name>.files lists the installed desktop entry (first
# line) and icons, so probes and re-integration never scan the shared
# applications/icons dirs; <name>.stat holds the AppImage's size and mtime at
# its last integration.
record_dir=${XDG_STATE_HOME:-$HOME/.local/state}/appimages

# Sets $name, $url, $url_command, $link_command, $drop_mime_types,
# $drop_no_sandbox, and $exec_prefix from --name, --url, --url-command,
# --link-command, --drop-mime-types, --drop-no-sandbox, --exec-prefix.
# --url-command takes the remaining arguments as the command, so it comes last;
# the caller shifts $option_count arguments to leave that command in "$@".
parse_appimage_args() {
  name=""
  url=""
  url_command=false
  link_command=false
  drop_mime_types=false
  drop_no_sandbox=false
  exec_prefix=""
  option_count=$#
  while [ "$#" -gt 0 ]; do
    case $1 in
      --name)
        [ "$#" -ge 2 ] || usage
        name=$2
        shift 2
        ;;
      --url)
        [ "$#" -ge 2 ] || usage
        url=$2
        shift 2
        ;;
      --url-command)
        [ "$#" -ge 2 ] || usage
        url_command=true
        shift
        break
        ;;
      --link-command)
        link_command=true
        shift
        ;;
      --drop-mime-types)
        drop_mime_types=true
        shift
        ;;
      --drop-no-sandbox)
        drop_no_sandbox=true
        shift
        ;;
      --exec-prefix)
        [ "$#" -ge 2 ] || usage
        exec_prefix=$2
        shift 2
        ;;
      *)
        usage
        ;;
    esac
  done
  option_count=$((option_count - $#))
}

# Sets $appimage_path, $command_path, $record_path, and $integrated_stat_path
# for $name.
set_appimage_paths() {
  case $name in
    "" | *[!A-Za-z0-9._-]*)
      printf 'invalid AppImage name (use A-Z a-z 0-9 . _ -): %s\n' "$name" >&2
      exit 64
      ;;
  esac
  case $exec_prefix in
    *"
"*)
      printf 'invalid --exec-prefix (must be single-line)\n' >&2
      exit 64
      ;;
  esac
  appimage_path=$appimage_dir/$name.AppImage
  # The file keeps upstream's capitalization, which some apps look up by name;
  # the command stays lowercase like other CLIs.
  command_path=$command_dir/$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]')
  record_path=$record_dir/$name.files
  integrated_stat_path=$record_dir/$name.stat
}

expected_desktop_exec() {
  if [ -n "$exec_prefix" ]; then
    printf '%s "%s"' "$exec_prefix" "$appimage_path"
  else
    printf '"%s"' "$appimage_path"
  fi
}

expected_command_wrapper() {
  printf '#!/bin/sh\nexec %s "%s" "$@"\n' "$exec_prefix" "$appimage_path"
}

# Prints the AppImage's size and mtime, which change whenever the app replaces
# the file with an update. -L follows a symlinked AppImage to the file the
# updater replaces.
appimage_stat() {
  stat -L -c '%s %Y' -- "$appimage_path"
}

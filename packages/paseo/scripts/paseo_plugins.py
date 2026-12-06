#!/usr/bin/env python3
"""Keep Paseo's plugin set in step with the repo's plugins.lock.toml.

capture  print the lock for the live plugin set (pull)
guard    exit 100 with the reason when plugins are pending but the CLI cannot reach a daemon
check    probe: exit 0 when the live set needs changes, 100 when it matches
apply    install, enable or disable plugins through the `paseo` CLI (push)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib
from typing import Any
from urllib.parse import urlsplit, urlunsplit

PROBE_ACTION_NEEDED = 0
PROBE_CURRENT = 100
GUARD_ADMIT = 0
GUARD_SKIP = 100
LINUX_BOOT_ID_PATH = Path("/proc/sys/kernel/random/boot_id")

LOCK_HEADER = """\
# Generated on pull from ~/.paseo/config.json and ~/.paseo/plugins/sources.json.
# Push installs missing plugins with `paseo plugin install` and applies `enabled`.
# Installed plugins keep their version; update them in Paseo. Pull replaces this
# file with the pulling machine's plugin set.
"""


class PluginLockError(Exception):
    pass


@dataclass(frozen=True)
class PluginState:
    source: str
    enabled: bool


def paseo_home() -> Path:
    return Path(os.environ.get("PASEO_HOME") or Path.home() / ".paseo")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def collapse_home(path: Path) -> str:
    home = Path.home()
    return f"~/{path.relative_to(home)}" if path.is_relative_to(home) else str(path)


def redact_remote_credentials(remote: str) -> str:
    """Drops credentials from a URL remote before it goes into the public lock.

    Upstream drops the whole user info, but only for display. The lock is
    installed from, so an `ssh://git@host/...` remote keeps its user name;
    an http(s) user name can be a token, so it goes too.
    """
    if not re.match(r"(?:https?|ssh|git|file)://", remote):
        return remote
    parts = urlsplit(remote)
    user_info, separator, host = parts.netloc.rpartition("@")
    if not separator:
        return remote
    user = "" if parts.scheme in ("http", "https") else user_info.partition(":")[0]
    return urlunsplit(parts._replace(netloc=f"{user}@{host}" if user else host))


def managed_source(plugin_id: str, record: dict[str, Any], install_parts: tuple[str, ...]) -> str:
    """Returns the `paseo plugin install` source that reproduces a managed install.

    Mirrors upstream's ManagedPluginSources.locate and formatPluginIdentity. Paseo
    installs Git plugins at plugins/<id>/<install-id>/checkout[/<plugin-path>] and
    npm plugins at plugins/<id>/<install-id>/node_modules/<package>[/<plugin-path>];
    sources.json records neither the package name nor the plugin path.
    """
    registry = record.get("registry")
    if registry:
        return f"{urlsplit(registry['url']).netloc}/{registry['id']}"
    if record["kind"] == "git" and install_parts[1:2] == ("checkout",):
        source, plugin_path = redact_remote_credentials(record["remote"]), install_parts[2:]
    elif record["kind"] == "npm" and install_parts[1:2] == ("node_modules",) and len(install_parts) > 2:
        package_part_count = 2 if install_parts[2].startswith("@") else 1
        source = "npm:" + "/".join(install_parts[2 : 2 + package_part_count])
        plugin_path = install_parts[2 + package_part_count :]
    else:
        raise PluginLockError(f"{plugin_id}: unrecognized {record['kind']} install layout {'/'.join(install_parts)}")
    return f"{source}:{'/'.join(plugin_path)}" if plugin_path else source


def read_live_plugins(home: Path) -> dict[str, PluginState]:
    configured = read_json(home / "config.json").get("plugins", {})
    managed_records = read_json(home / "plugins" / "sources.json")
    live: dict[str, PluginState] = {}
    for plugin_id, entry in configured.items():
        plugin_path = Path(entry["path"])
        record = managed_records.get(plugin_id)
        if record is None:
            source = collapse_home(plugin_path)
        else:
            install_parts = plugin_path.relative_to(home / "plugins" / plugin_id).parts
            source = managed_source(plugin_id, record, install_parts)
        live[plugin_id] = PluginState(source=source, enabled=bool(entry.get("enabled", True)))
    return live


def read_lock(lock_path: Path) -> dict[str, PluginState]:
    plugins = tomllib.loads(lock_path.read_text(encoding="utf-8")).get("plugins", {})
    return {
        plugin_id: PluginState(source=str(entry["source"]), enabled=bool(entry.get("enabled", True)))
        for plugin_id, entry in plugins.items()
    }


def render_lock(plugins: dict[str, PluginState]) -> str:
    sections = [
        f"[plugins.{json.dumps(plugin_id)}]\n"
        f"source = {json.dumps(plugins[plugin_id].source)}\n"
        f"enabled = {'true' if plugins[plugin_id].enabled else 'false'}\n"
        for plugin_id in sorted(plugins)
    ]
    return LOCK_HEADER + "".join("\n" + section for section in sections)


def is_local_only(state: PluginState, shared_plugins_dir: Path) -> bool:
    """A directory plugin outside the repo-managed folder exists only on this machine."""
    if not state.source.startswith(("/", "~")):
        return False
    return not Path(state.source).expanduser().is_relative_to(shared_plugins_dir)


def plan_commands(locked: dict[str, PluginState], live: dict[str, PluginState]) -> list[list[str]]:
    commands: list[list[str]] = []
    for plugin_id in sorted(locked):
        wanted = locked[plugin_id]
        current = live.get(plugin_id)
        if current is None:
            # Directory sources are stored as `~/...`; the CLI wants a real path.
            source = os.path.expanduser(wanted.source)
            commands.append(["paseo", "plugin", "install", source, "--id", plugin_id])
            if not wanted.enabled:
                commands.append(["paseo", "plugin", "disable", plugin_id])
            continue
        if current.source != wanted.source:
            raise PluginLockError(
                f"{plugin_id} comes from {current.source} here but {wanted.source} in the lock; "
                f"run `paseo plugin remove {plugin_id}` and push again"
            )
        if current.enabled != wanted.enabled:
            commands.append(["paseo", "plugin", "enable" if wanted.enabled else "disable", plugin_id])
    return commands


def daemon_running(home: Path) -> bool:
    """Reads the daemon's pid file the way upstream's isPidLockOwnerRunning does.

    The file outlives a crash or a reboot, and a reboot hands its PID to any
    process, so on Linux the lock's boot ID must match the current boot. An empty
    or half-written file belongs to no running daemon.
    """
    pid_file = home / "paseo.pid"
    try:
        lock = json.loads(pid_file.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    if LINUX_BOOT_ID_PATH.exists() and lock.get("bootId"):
        if lock["bootId"] != LINUX_BOOT_ID_PATH.read_text(encoding="utf-8").strip():
            return False
    try:
        os.kill(lock["pid"], 0)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def missing_cli_requirement(home: Path) -> str | None:
    """Returns why the `paseo` CLI cannot change plugins now, with the remedy."""
    # Install, enable and disable go through the daemon. Asking `paseo daemon
    # status` instead would, with no daemon, reach the AppImage on Linux, which
    # prints app logs before the JSON and may open a window.
    if shutil.which("paseo") is None:
        # On a fresh Linux machine `linux/paseo` installs it later in the same push.
        return "no `paseo` command on PATH; push again once it is installed"
    if not daemon_running(home):
        return "the Paseo daemon is not running; open the Paseo app and push again"
    return None


def run_capture(args: argparse.Namespace) -> int:
    # Read the home dotman compares against, not PASEO_HOME, so pulling with
    # PASEO_HOME pointed at a test daemon still captures this machine's plugins.
    shared_plugins_dir = Path(args.shared_plugins_dir).expanduser()
    live = read_live_plugins(Path(args.config_path).parent)
    local_only = sorted(plugin_id for plugin_id, state in live.items() if is_local_only(state, shared_plugins_dir))
    if local_only:
        print(f"paseo plugins: left out of the lock, local to this machine: {', '.join(local_only)}", file=sys.stderr)
    sys.stdout.write(render_lock({plugin_id: live[plugin_id] for plugin_id in live.keys() - set(local_only)}))
    return 0


def run_guard(args: argparse.Namespace) -> int:
    # Skips only when plugins are pending, so a push with Paseo closed and
    # nothing to install shows no skip. dotman shows the first stderr line as
    # the reason.
    home = paseo_home()
    missing = missing_cli_requirement(home)
    if missing and plan_commands(read_lock(Path(args.lock)), read_live_plugins(home)):
        print(missing, file=sys.stderr)
        return GUARD_SKIP
    return GUARD_ADMIT


def run_check(args: argparse.Namespace) -> int:
    commands = plan_commands(read_lock(Path(args.lock)), read_live_plugins(paseo_home()))
    return PROBE_ACTION_NEEDED if commands else PROBE_CURRENT


def run_apply(args: argparse.Namespace) -> int:
    home = paseo_home()
    locked = read_lock(Path(args.lock))
    live = read_live_plugins(home)
    unlocked = sorted(live.keys() - locked.keys())
    if unlocked:
        print(f"paseo plugins: not in the lock, left alone: {', '.join(unlocked)}", file=sys.stderr)
    commands = plan_commands(locked, live)
    if not commands:
        return 0
    # The guard admitted this push at planning time; the daemon may have stopped since.
    missing = missing_cli_requirement(home)
    if missing:
        raise PluginLockError(missing)
    for command in commands:
        print("+ " + " ".join(command), file=sys.stderr)
        subprocess.run(command, check=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subcommands = parser.add_subparsers(dest="command", required=True)
    capture = subcommands.add_parser("capture", help="print the lock for the live plugin set")
    capture.add_argument("config_path", help="live config.json in the Paseo home to read")
    capture.add_argument(
        "--shared-plugins-dir",
        required=True,
        help="directory plugins the repo ships; directory plugins elsewhere stay out of the lock",
    )
    capture.set_defaults(run=run_capture)
    for name, run in (("guard", run_guard), ("check", run_check), ("apply", run_apply)):
        subcommand = subcommands.add_parser(name)
        subcommand.add_argument("lock", help="repo plugins.lock.toml")
        subcommand.set_defaults(run=run)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (PluginLockError, subprocess.CalledProcessError) as error:
        print(f"paseo plugins: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

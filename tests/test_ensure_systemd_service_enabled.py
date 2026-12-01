from __future__ import annotations

import os
from pathlib import Path
import subprocess


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts/ensure_systemd_service_enabled.sh"

# Fake systemctl; every call is appended to $FAKE_LOG. Behavior is driven by env:
# - $FAKE_ENABLED_STATUS: exit status of `is-enabled` (0 enabled, 1 disabled, 4 no such unit file).
# - $FAKE_CHROOT=1: online-only verbs print "Running in chroot" on stderr and exit 0 with no stdout.
# - $FAKE_BINDS_TO / $FAKE_ACTIVE_UNITS: BindsTo= units, and which of them are active.
FAKE_SYSTEMCTL = """#!/usr/bin/env bash
echo "$*" >> "$FAKE_LOG"
args=" $* "
if [ "$FAKE_CHROOT" = 1 ]; then
  case "$args" in
    *" show "*|*" daemon-reload "*|*" start "*|*" is-active "*)
      echo "Running in chroot, ignoring command" >&2; exit 0 ;;
  esac
fi
case "$args" in
  *" is-enabled "*) exit "$FAKE_ENABLED_STATUS" ;;
  *" --property=BindsTo "*) echo "$FAKE_BINDS_TO"; exit 0 ;;
  *" is-active "*)
    for unit in $FAKE_ACTIVE_UNITS; do
      [ "$unit" = "${@: -1}" ] && exit 0
    done
    exit 3 ;;
esac
exit 0
"""

# Keeps the system scope from ever reaching the real sudo.
FAKE_SUDO = """#!/usr/bin/env bash
exec "$@"
"""


def run_ensure(
    tmp_path: Path,
    *,
    scope: str = "user",
    unit: str = "niri-shell.service",
    systemd_running: bool = True,
    enabled_status: int = 0,
    chroot: bool = False,
    binds_to: str = "",
    active_units: str = "",
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("systemctl", FAKE_SYSTEMCTL), ("sudo", FAKE_SUDO)):
        fake = bin_dir / name
        fake.write_text(body)
        fake.chmod(0o755)
    log = tmp_path / "systemctl.log"
    log.touch()
    # The script treats an existing run dir as "systemd is running in this root".
    run_dir = tmp_path / "run-systemd-system"
    if systemd_running:
        run_dir.mkdir()

    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "SYSTEMD_RUN_DIR": str(run_dir),
        "FAKE_LOG": str(log),
        "FAKE_ENABLED_STATUS": str(enabled_status),
        "FAKE_CHROOT": "1" if chroot else "0",
        "FAKE_BINDS_TO": binds_to,
        "FAKE_ACTIVE_UNITS": active_units,
    }
    completed = subprocess.run(
        ["bash", str(SCRIPT_PATH), scope, unit],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return completed, log.read_text().splitlines()


def started(calls: list[str]) -> bool:
    return "--user start niri-shell.service" in calls


def test_does_not_start_unit_bound_to_an_inactive_unit(tmp_path: Path) -> None:
    # Starting it would pull niri.service in under another compositor's session.
    completed, calls = run_ensure(tmp_path, binds_to="niri.service", active_units="")

    assert completed.returncode == 0
    assert not started(calls)
    assert "niri.service" in completed.stderr


def test_starts_unit_when_its_bound_unit_is_active(tmp_path: Path) -> None:
    completed, calls = run_ensure(tmp_path, binds_to="niri.service", active_units="niri.service")

    assert completed.returncode == 0
    assert started(calls)


def test_starts_unit_without_bindings(tmp_path: Path) -> None:
    completed, calls = run_ensure(tmp_path, binds_to="", active_units="")

    assert completed.returncode == 0
    assert started(calls)


def test_system_unit_is_enabled_but_not_started_in_offline_root(tmp_path: Path) -> None:
    # In a chroot systemctl silently ignores show/daemon-reload/start, so only `enable` is meaningful.
    completed, calls = run_ensure(
        tmp_path,
        scope="system",
        unit="systemd-resolved.service",
        systemd_running=False,
        enabled_status=1,
        chroot=True,
    )

    assert completed.returncode == 0
    assert "enable systemd-resolved.service" in calls
    assert not any(verb in call.split() for call in calls for verb in ("daemon-reload", "start"))
    assert "not available" not in completed.stderr


def test_system_unit_without_unit_file_is_skipped(tmp_path: Path) -> None:
    completed, calls = run_ensure(
        tmp_path,
        scope="system",
        unit="missing.service",
        enabled_status=4,  # systemctl is-enabled: "not-found"
    )

    assert completed.returncode == 0
    assert not any("enable" in call.split() for call in calls)
    assert "missing.service" in completed.stderr

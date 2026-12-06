from __future__ import annotations

import os
import subprocess
import textwrap
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL_APPIMAGE = REPO_ROOT / "scripts/install_appimage.sh"
PROBE_APPIMAGE = REPO_ROOT / "scripts/probe_appimage_installed.sh"
SH = Path("/bin/sh")

APP_NAME = "example"
PROBE_ACTION_NEEDED = 0
PROBE_CURRENT = 100
NEWER_BUILD_OFFSET_SECONDS = 60
SUBPROCESS_TIMEOUT_SECONDS = 30


def write_executable(path: Path, content: str) -> None:
    path.write_text(textwrap.dedent(content).lstrip())
    path.chmod(0o755)


def fake_appimage_source(display_name: str) -> str:
    # Mimics the AppImage runtime's --appimage-extract for the two patterns the installer uses.
    return textwrap.dedent(
        f"""\
        #!/bin/sh
        case "$2" in
          '*.desktop')
            mkdir -p squashfs-root
            printf '[Desktop Entry]\\nName={display_name}\\nExec=example --no-sandbox %%U\\nIcon=example\\n' > squashfs-root/example.desktop
            ;;
          'usr/share/icons/*')
            mkdir -p squashfs-root/usr/share/icons/hicolor/256x256/apps
            printf 'png' > squashfs-root/usr/share/icons/hicolor/256x256/apps/example.png
            ;;
        esac
        """
    )


class AppImageSandbox:
    def __init__(self, tmp_path: Path) -> None:
        self.home = tmp_path / "home"
        self.data_home = tmp_path / "data"
        self.state_home = tmp_path / "state"
        fake_bin = self.fake_bin = tmp_path / "bin"
        fake_bin.mkdir()
        write_executable(fake_bin / "update-desktop-database", "#!/bin/sh\nexit 0\n")
        self.appimage_path = self.home / "Applications" / f"{APP_NAME}.AppImage"
        self.appimage_path.parent.mkdir(parents=True)
        self.desktop_entry = self.data_home / "applications" / "example.desktop"
        self.env = os.environ.copy()
        self.env.update(
            {
                "HOME": str(self.home),
                "XDG_DATA_HOME": str(self.data_home),
                "XDG_STATE_HOME": str(self.state_home),
                "PATH": f"{fake_bin}:{os.environ['PATH']}",
            }
        )

    def place_build(self, display_name: str) -> None:
        write_executable(self.appimage_path, fake_appimage_source(display_name))

    def replace_build_like_self_updater(self, display_name: str) -> None:
        previous_mtime = self.appimage_path.stat().st_mtime
        staged = self.appimage_path.with_name(f"{APP_NAME}.AppImage.new")
        write_executable(staged, fake_appimage_source(display_name))
        newer_mtime = previous_mtime + NEWER_BUILD_OFFSET_SECONDS
        os.utime(staged, (newer_mtime, newer_mtime))
        os.replace(staged, self.appimage_path)

    def run_install(self, *source_args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(SH), str(INSTALL_APPIMAGE), "--name", APP_NAME, *source_args],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT_SECONDS,
            check=False,
        )

    def install(self) -> None:
        result = self.run_install("--url", "http://invalid.example/unused")
        assert result.returncode == 0, result.stderr

    def probe(self) -> int:
        return subprocess.run(
            [str(SH), str(PROBE_APPIMAGE), "--name", APP_NAME],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT_SECONDS,
            check=False,
        ).returncode


def test_replaced_appimage_is_reintegrated_from_the_new_build(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build("Example (Alpha)")
    sandbox.install()
    assert sandbox.probe() == PROBE_CURRENT

    sandbox.replace_build_like_self_updater("Example (Beta)")

    assert sandbox.probe() == PROBE_ACTION_NEEDED

    sandbox.install()
    entry = sandbox.desktop_entry.read_text()
    assert "Name=Example (Beta)" in entry
    assert f'Exec="{sandbox.appimage_path}"' in entry
    assert sandbox.probe() == PROBE_CURRENT


def test_reintegration_never_runs_the_url_command(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build("Example")
    invocation_log = tmp_path / "lookup-invocations.log"
    lookup = tmp_path / "lookup.sh"
    # Fails like an offline lookup would.
    write_executable(lookup, f'#!/bin/sh\necho "$@" >> "{invocation_log}"\nexit 1\n')

    result = sandbox.run_install("--url-command", str(SH), str(lookup), "x86_64")

    assert result.returncode == 0, result.stderr
    assert sandbox.desktop_entry.is_file()
    assert not invocation_log.exists()


def test_fresh_install_downloads_from_the_url_the_command_prints(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    printed_url = "https://downloads.example/example-1.2.3.AppImage"
    lookup_args_log = tmp_path / "lookup-args.log"
    curl_args_log = tmp_path / "curl-args.log"
    downloadable_build = tmp_path / "downloadable.AppImage"
    write_executable(downloadable_build, fake_appimage_source("Example"))
    lookup = tmp_path / "lookup.sh"
    write_executable(lookup, f'#!/bin/sh\necho "$@" > "{lookup_args_log}"\necho "{printed_url}"\n')
    # Stands in for curl: records its arguments and writes the fake AppImage to the -o target.
    write_executable(
        sandbox.fake_bin / "curl",
        f"""\
        #!/bin/sh
        echo "$@" > "{curl_args_log}"
        while [ "$#" -gt 0 ]; do
          if [ "$1" = -o ]; then output=$2; fi
          shift
        done
        cp "{downloadable_build}" "$output"
        """,
    )

    result = sandbox.run_install("--url-command", str(SH), str(lookup), "x86_64")

    assert result.returncode == 0, result.stderr
    assert lookup_args_log.read_text().split() == ["x86_64"]
    assert curl_args_log.read_text().split()[-1] == printed_url
    assert sandbox.appimage_path.is_file()
    assert sandbox.desktop_entry.is_file()

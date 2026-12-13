from __future__ import annotations

import os
import subprocess
import struct
import sys
import textwrap
import zlib
from dataclasses import dataclass
from pathlib import Path

import pytest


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


def png_bytes(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    rows = (b"\x00" + b"\x80" * (width * 3)) * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


@dataclass(frozen=True)
class Symlink:
    target: str


Files = dict[str, "bytes | Symlink"]


def desktop_entry_bytes(display_name: str) -> bytes:
    return (
        f"[Desktop Entry]\nName={display_name}\nExec=example --no-sandbox %U\nIcon={APP_NAME}\n"
    ).encode()


def default_files(display_name: str) -> Files:
    return {
        f"{APP_NAME}.desktop": desktop_entry_bytes(display_name),
        f"usr/share/icons/hicolor/256x256/apps/{APP_NAME}.png": png_bytes(256, 256),
    }


def write_fixture_tree(root: Path, files: Files) -> None:
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, Symlink):
            path.symlink_to(content.target)
        else:
            path.write_bytes(content)


# Runs as the fake AppImage. Emulates the type2-runtime --appimage-extract rule:
# fnmatch(pattern, path, FNM_FILE_NAME | FNM_LEADING_DIR) over every squashfs path.
FAKE_RUNTIME = """\
import os, re, shutil, sys

FIXTURE = {fixture!r}


def translate(pattern):
    # FNM_FILE_NAME: wildcards never match "/".
    return re.compile("".join(
        "[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c) for c in pattern
    ))


def matches(regex, path):
    # FNM_LEADING_DIR: a leading directory prefix matching also matches the path.
    parts = path.split("/")
    return any(regex.fullmatch("/".join(parts[:n])) for n in range(1, len(parts) + 1))


def squashfs_paths():
    for directory, subdirs, names in os.walk(FIXTURE):
        for name in subdirs + names:
            yield os.path.relpath(os.path.join(directory, name), FIXTURE)


if sys.argv[1] != "--appimage-extract":
    sys.exit("fake runtime only supports --appimage-extract")
regex = translate(sys.argv[2])
for path in sorted(squashfs_paths()):
    if not matches(regex, path):
        continue
    source = os.path.join(FIXTURE, path)
    target = os.path.join("squashfs-root", path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.islink(source):
        os.symlink(os.readlink(source), target)
    elif os.path.isdir(source):
        os.makedirs(target, exist_ok=True)
    else:
        shutil.copyfile(source, target)
"""


def fake_appimage_source(fixture_root: Path) -> str:
    return f"#!{sys.executable}\n" + FAKE_RUNTIME.format(fixture=str(fixture_root))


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
        self.icons_dir = self.data_home / "icons"
        self.fixtures_dir = tmp_path / "fixtures"
        self.fixture_count = 0
        self.env = os.environ.copy()
        self.env.update(
            {
                "HOME": str(self.home),
                "XDG_DATA_HOME": str(self.data_home),
                "XDG_STATE_HOME": str(self.state_home),
                "PATH": f"{fake_bin}:{os.environ['PATH']}",
            }
        )

    def fixture_appimage_source(self, files: Files) -> str:
        self.fixture_count += 1
        root = self.fixtures_dir / str(self.fixture_count)
        root.mkdir(parents=True)
        write_fixture_tree(root, files)
        return fake_appimage_source(root)

    def place_build(self, display_name: str, files: Files | None = None) -> None:
        source = self.fixture_appimage_source(files or default_files(display_name))
        write_executable(self.appimage_path, source)

    def installed_icons(self) -> set[str]:
        if not self.icons_dir.exists():
            return set()
        return {
            str(p.relative_to(self.icons_dir)) for p in self.icons_dir.rglob("*") if not p.is_dir()
        }

    def replace_build_like_self_updater(
        self, display_name: str, files: Files | None = None
    ) -> None:
        previous_mtime = self.appimage_path.stat().st_mtime
        staged = self.appimage_path.with_name(f"{APP_NAME}.AppImage.new")
        write_executable(staged, self.fixture_appimage_source(files or default_files(display_name)))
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

    def probe(self, *args: str) -> int:
        return subprocess.run(
            [str(SH), str(PROBE_APPIMAGE), "--name", APP_NAME, *args],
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
    write_executable(downloadable_build, sandbox.fixture_appimage_source(default_files("Example")))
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


def install_expecting_no_integration(sandbox: AppImageSandbox) -> None:
    result = sandbox.run_install("--url", "http://invalid.example/unused")
    assert result.returncode == 65, result.stderr
    assert not sandbox.desktop_entry.exists()
    assert sandbox.installed_icons() == set()


def test_root_png_icon_is_installed_under_its_own_size_when_there_is_no_icon_tree(
    tmp_path: Path,
) -> None:
    sandbox = AppImageSandbox(tmp_path)
    icon = png_bytes(512, 512)
    sandbox.place_build(
        "Alma",
        {
            f"{APP_NAME}.desktop": desktop_entry_bytes("Alma"),
            f"{APP_NAME}.png": icon,
            ".DirIcon": Symlink(f"{APP_NAME}.png"),
        },
    )

    sandbox.install()

    assert sandbox.desktop_entry.is_file()
    installed = sandbox.icons_dir / f"hicolor/512x512/apps/{APP_NAME}.png"
    assert installed.read_bytes() == icon


def test_root_svg_icon_is_installed_as_scalable_when_there_is_no_icon_tree(
    tmp_path: Path,
) -> None:
    sandbox = AppImageSandbox(tmp_path)
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>'
    sandbox.place_build(
        "Example",
        {f"{APP_NAME}.desktop": desktop_entry_bytes("Example"), f"{APP_NAME}.svg": svg},
    )

    sandbox.install()

    installed = sandbox.icons_dir / f"hicolor/scalable/apps/{APP_NAME}.svg"
    assert installed.read_bytes() == svg


@pytest.mark.parametrize(
    ("width", "height"),
    [(48, 64), (1024, 1024)],
    ids=["not-square", "size-hicolor-does-not-list"],
)
def test_root_png_icon_without_a_hicolor_size_fails_integration(
    tmp_path: Path, width: int, height: int
) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build(
        "Example",
        {
            f"{APP_NAME}.desktop": desktop_entry_bytes("Example"),
            f"{APP_NAME}.png": png_bytes(width, height),
        },
    )

    install_expecting_no_integration(sandbox)


def test_reintegration_removes_a_fallback_icon_when_a_later_build_ships_an_icon_tree(
    tmp_path: Path,
) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build(
        "Example",
        {
            f"{APP_NAME}.desktop": desktop_entry_bytes("Example"),
            f"{APP_NAME}.png": png_bytes(64, 64),
        },
    )
    sandbox.install()
    assert sandbox.installed_icons() == {f"hicolor/64x64/apps/{APP_NAME}.png"}

    sandbox.replace_build_like_self_updater(
        "Example",
        {
            f"{APP_NAME}.desktop": desktop_entry_bytes("Example"),
            f"usr/share/icons/hicolor/128x128/apps/{APP_NAME}.png": png_bytes(128, 128),
        },
    )
    sandbox.install()

    assert sandbox.installed_icons() == {f"hicolor/128x128/apps/{APP_NAME}.png"}


def test_icon_tree_takes_precedence_over_the_root_icon_symlink(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    large = f"usr/share/icons/hicolor/512x512/apps/{APP_NAME}.png"
    small = f"usr/share/icons/hicolor/128x128/apps/{APP_NAME}.png"
    sandbox.place_build(
        "Example",
        {
            f"{APP_NAME}.desktop": desktop_entry_bytes("Example"),
            large: png_bytes(512, 512),
            small: png_bytes(128, 128),
            f"{APP_NAME}.png": Symlink(large),
            ".DirIcon": Symlink(large),
        },
    )

    sandbox.install()

    assert sandbox.installed_icons() == {
        f"hicolor/512x512/apps/{APP_NAME}.png",
        f"hicolor/128x128/apps/{APP_NAME}.png",
    }


def test_desktop_exec_drift_is_reintegrated_without_downloading(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build("Example")
    sandbox.install()
    assert sandbox.probe() == PROBE_CURRENT
    # A leftover launcher command placed before the AppImage path.
    sandbox.desktop_entry.write_text(
        f'[Desktop Entry]\nName=Example\nExec=old-launcher "{sandbox.appimage_path}" --no-sandbox %U\n'
    )

    assert sandbox.probe() == PROBE_ACTION_NEEDED

    sandbox.install()  # --url is unreachable, so a download attempt would fail.
    exec_lines = [
        line for line in sandbox.desktop_entry.read_text().splitlines() if line.startswith("Exec=")
    ]
    assert exec_lines == [f'Exec="{sandbox.appimage_path}" --no-sandbox %U']
    assert sandbox.probe() == PROBE_CURRENT


def test_link_command_replaces_a_regular_file_with_a_symlink(tmp_path: Path) -> None:
    sandbox = AppImageSandbox(tmp_path)
    sandbox.place_build("Example")
    sandbox.install()
    command_path = sandbox.home / ".local/bin" / APP_NAME
    command_path.parent.mkdir(parents=True)
    command_path.write_text("#!/bin/sh\nexec old-wrapper\n")  # an old wrapper script
    assert sandbox.probe("--link-command") == PROBE_ACTION_NEEDED

    result = sandbox.run_install("--link-command", "--url", "http://invalid.example/unused")

    assert result.returncode == 0, result.stderr
    assert command_path.is_symlink()
    assert os.readlink(command_path) == str(sandbox.appimage_path)
    assert sandbox.probe("--link-command") == PROBE_CURRENT

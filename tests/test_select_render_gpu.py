from __future__ import annotations

import ctypes.util
import os
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "scripts/select_render_gpu.py"
MODULE_SPEC = spec_from_file_location("select_render_gpu", MODULE_PATH)
assert MODULE_SPEC is not None and MODULE_SPEC.loader is not None
select_gpu = module_from_spec(MODULE_SPEC)
# dataclasses resolve annotations through sys.modules during class creation.
sys.modules[MODULE_SPEC.name] = select_gpu
MODULE_SPEC.loader.exec_module(select_gpu)

MiB = 1024 * 1024
Gpu = select_gpu.Gpu

NVIDIA_DGPU = Gpu(pci="0000:01:00.0", vendor="nvidia", kind="discrete", memory_window=16384 * MiB)
AMD_IGPU = Gpu(pci="0000:79:00.0", vendor="amd", kind="integrated", memory_window=256 * MiB)


def test_discrete_gpu_beats_integrated_gpu_with_larger_memory_window() -> None:
    big_igpu = Gpu(pci="0000:00:02.0", vendor="intel", kind="integrated", memory_window=32768 * MiB)
    small_dgpu = Gpu(pci="0000:03:00.0", vendor="amd", kind="discrete", memory_window=256 * MiB)

    assert select_gpu.select_primary_gpu([big_igpu, small_dgpu]) == small_dgpu


def test_largest_memory_window_wins_among_discrete_gpus() -> None:
    small_dgpu = Gpu(pci="0000:03:00.0", vendor="amd", kind="discrete", memory_window=256 * MiB)

    assert select_gpu.select_primary_gpu([small_dgpu, AMD_IGPU, NVIDIA_DGPU]) == NVIDIA_DGPU


def test_without_discrete_gpus_largest_memory_window_wins_among_all() -> None:
    # Vulkan unavailable or no discrete type reported: memory window decides alone.
    untyped_nvidia = Gpu(pci="0000:01:00.0", vendor="nvidia", kind=None, memory_window=16384 * MiB)
    untyped_amd = Gpu(pci="0000:79:00.0", vendor="amd", kind=None, memory_window=256 * MiB)

    assert select_gpu.select_primary_gpu([untyped_amd, untyped_nvidia]) == untyped_nvidia


def test_memory_window_tie_fails_and_names_the_override() -> None:
    first = Gpu(pci="0000:01:00.0", vendor="nvidia", kind="discrete", memory_window=256 * MiB)
    second = Gpu(pci="0000:02:00.0", vendor="nvidia", kind="discrete", memory_window=256 * MiB)

    with pytest.raises(select_gpu.GpuSelectionError, match="vars.render_gpu.pci"):
        select_gpu.select_primary_gpu([first, second])


def test_no_gpu_fails() -> None:
    with pytest.raises(select_gpu.GpuSelectionError):
        select_gpu.select_primary_gpu([])


def test_override_selects_named_gpu() -> None:
    assert select_gpu.select_primary_gpu([NVIDIA_DGPU, AMD_IGPU], override_pci="0000:79:00.0") == AMD_IGPU


def test_override_for_missing_gpu_fails() -> None:
    with pytest.raises(select_gpu.GpuSelectionError, match="0000:05:00.0"):
        select_gpu.select_primary_gpu([NVIDIA_DGPU], override_pci="0000:05:00.0")


@pytest.mark.parametrize("secondary_kind", ["integrated", None])
def test_desktop_gpu_selects_non_discrete_secondary_when_primary_is_discrete(secondary_kind: str | None) -> None:
    secondary = Gpu(pci="0000:79:00.0", vendor="amd", kind=secondary_kind, memory_window=256 * MiB)

    assert select_gpu.select_desktop_gpu([NVIDIA_DGPU, secondary], NVIDIA_DGPU) == secondary


def test_desktop_gpu_picks_largest_memory_window_among_non_discrete_candidates() -> None:
    small_igpu = Gpu(pci="0000:00:02.0", vendor="intel", kind="integrated", memory_window=256 * MiB)
    large_igpu = Gpu(pci="0000:79:00.0", vendor="amd", kind="integrated", memory_window=512 * MiB)

    assert select_gpu.select_desktop_gpu([NVIDIA_DGPU, small_igpu, large_igpu], NVIDIA_DGPU) == large_igpu


def test_desktop_gpu_returns_primary_on_single_gpu_host() -> None:
    assert select_gpu.select_desktop_gpu([NVIDIA_DGPU], NVIDIA_DGPU) == NVIDIA_DGPU


def test_desktop_gpu_returns_primary_when_only_remaining_gpu_is_discrete() -> None:
    # For example, when the user overrode render_gpu to the iGPU on a dual-GPU host.
    assert select_gpu.select_desktop_gpu([NVIDIA_DGPU, AMD_IGPU], AMD_IGPU) == AMD_IGPU


@pytest.mark.parametrize("override_pci,expected", [("0000:79:00.0", AMD_IGPU), ("0000:01:00.0", NVIDIA_DGPU)])
def test_desktop_gpu_override_selects_named_gpu_including_opt_out(override_pci: str, expected: Gpu) -> None:
    assert select_gpu.select_desktop_gpu([NVIDIA_DGPU, AMD_IGPU], NVIDIA_DGPU, override_pci=override_pci) == expected


def test_desktop_gpu_override_for_missing_gpu_fails() -> None:
    with pytest.raises(select_gpu.GpuSelectionError, match=r"vars\.desktop_gpu\.pci.*0000:05:00\.0"):
        select_gpu.select_desktop_gpu([NVIDIA_DGPU, AMD_IGPU], NVIDIA_DGPU, override_pci="0000:05:00.0")


def test_desktop_gpu_memory_window_tie_fails_and_names_override() -> None:
    first_igpu = Gpu(pci="0000:00:02.0", vendor="intel", kind="integrated", memory_window=256 * MiB)
    second_igpu = Gpu(pci="0000:79:00.0", vendor="amd", kind=None, memory_window=256 * MiB)

    with pytest.raises(select_gpu.GpuSelectionError, match=r"vars\.desktop_gpu\.pci"):
        select_gpu.select_desktop_gpu([NVIDIA_DGPU, first_igpu, second_igpu], NVIDIA_DGPU)


@pytest.mark.parametrize(
    ("pci", "expected"),
    [
        ("0000:01:00.0", "pci-0000_01_00_0"),
        ("0000:79:00.1", "pci-0000_79_00_1"),
    ],
)
def test_dri_prime_id_formats_pci_address(pci: str, expected: str) -> None:
    assert select_gpu.dri_prime_id(pci) == expected



def make_egl_dir(root: Path) -> Path:
    egl_dir = root / "egl_vendor.d"
    egl_dir.mkdir()
    for name in ("10_nvidia.json", "50_mesa.json"):
        (egl_dir / name).write_text("{}\n")
    return egl_dir


@pytest.mark.parametrize(
    ("vendor", "expected_name"),
    [
        ("nvidia", "10_nvidia.json"),
        ("amd", "50_mesa.json"),
        ("intel", "50_mesa.json"),
        ("unknown", ""),
    ],
)
def test_discover_egl_vendor(tmp_path: Path, vendor: str, expected_name: str) -> None:
    egl_dir = make_egl_dir(tmp_path)

    expected = str(egl_dir / expected_name) if expected_name else ""
    assert select_gpu.discover_egl_vendor(vendor, egl_dir) == expected


def test_discover_egl_vendor_returns_empty_for_missing_or_empty_dir(tmp_path: Path) -> None:
    assert select_gpu.discover_egl_vendor("amd", tmp_path / "missing") == ""
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    assert select_gpu.discover_egl_vendor("amd", empty_dir) == ""


def test_render_vars_populates_render_and_desktop_gpu_fields(tmp_path: Path) -> None:
    egl_dir = make_egl_dir(tmp_path)

    assert select_gpu.render_vars(NVIDIA_DGPU, AMD_IGPU, egl_dir=egl_dir) == {
        "render_gpu.pci": "0000:01:00.0",
        "render_gpu.vendor": "nvidia",
        "desktop_gpu.pci": "0000:79:00.0",
        "desktop_gpu.vendor": "amd",
        "desktop_gpu.dri_prime": "pci-0000_79_00_0",
        "desktop_gpu.egl_vendor": str(egl_dir / "50_mesa.json"),
    }


def test_dri_prime_id_is_empty_for_nvidia() -> None:
    # NVIDIA offloads through GLVND, not Mesa's DRI_PRIME.
    assert select_gpu.dri_prime_id("0000:01:00.0", "nvidia") == ""
    assert select_gpu.dri_prime_id("0000:79:00.0", "amd") == "pci-0000_79_00_0"



def write_resource(path: Path, bars: list[tuple[int, int, int]]) -> None:
    lines = [f"0x{start:016x} 0x{end:016x} 0x{flags:016x}" for start, end, flags in bars]
    path.write_text("\n".join(lines) + "\n")


MEM_PREFETCH = 0x14220C
MEM_PLAIN = 0x40200
ROM = 0x46200  # expansion ROM slot (index 6); its prefetch bit must not count as a BAR


def test_memory_window_is_largest_prefetchable_bar(tmp_path: Path) -> None:
    resource = tmp_path / "resource"
    write_resource(
        resource,
        [
            (0xF000000000, 0xF000000000 + 64 * MiB - 1, MEM_PLAIN),
            (0x6000000000, 0x6000000000 + 16384 * MiB - 1, MEM_PREFETCH),
            (0x6400000000, 0x6400000000 + 32 * MiB - 1, MEM_PREFETCH),
            (0, 0, 0),
            (0, 0, 0),
            (0, 0, 0),
            (0xE000000000, 0xE000000000 + 32768 * MiB - 1, ROM),
        ],
    )

    assert select_gpu.read_memory_window(resource) == 16384 * MiB


def make_pci_device(sysfs: Path, pci: str, *, vendor: str, device_class: str, window: int) -> Path:
    device = sysfs / "bus/pci/devices" / pci
    device.mkdir(parents=True)
    (device / "vendor").write_text(vendor + "\n")
    (device / "class").write_text(device_class + "\n")
    write_resource(device / "resource", [(0x6000000000, 0x6000000000 + window - 1, MEM_PREFETCH)])
    return device


def link_render_node(sysfs: Path, node: str, device: Path) -> None:
    node_dir = sysfs / "class/drm" / node
    node_dir.mkdir(parents=True)
    (node_dir / "device").symlink_to(device)


def test_discover_gpus_reads_display_devices_behind_render_nodes(tmp_path: Path) -> None:
    sysfs = tmp_path / "sys"
    nvidia = make_pci_device(sysfs, "0000:01:00.0", vendor="0x10de", device_class="0x030000", window=16384 * MiB)
    amd = make_pci_device(sysfs, "0000:79:00.0", vendor="0x1002", device_class="0x030000", window=256 * MiB)
    accelerator = make_pci_device(sysfs, "0000:7a:00.0", vendor="0x1022", device_class="0x118000", window=MiB)
    link_render_node(sysfs, "renderD128", nvidia)
    link_render_node(sysfs, "renderD129", amd)
    link_render_node(sysfs, "renderD130", accelerator)

    gpus = select_gpu.discover_gpus(sysfs, vulkan_kinds={"0000:01:00.0": "discrete"})

    assert gpus == [
        Gpu(pci="0000:01:00.0", vendor="nvidia", kind="discrete", memory_window=16384 * MiB),
        Gpu(pci="0000:79:00.0", vendor="amd", kind=None, memory_window=256 * MiB),
    ]


def test_vulkan_probe_reads_this_hosts_devices_without_crashing() -> None:
    # Vulkan handles are 64-bit pointers. Undeclared ctypes signatures pass them as
    # 32-bit ints, which crashed the driver (exit 139) and failed every render.
    if ctypes.util.find_library("vulkan") is None:
        pytest.skip("libvulkan is not installed")
    completed = subprocess.run(
        [sys.executable, "-c", f"import runpy; runpy.run_path({str(MODULE_PATH)!r})['read_vulkan_kinds']()"],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert completed.returncode == 0, completed.stderr




SUNSHINE_TEMPLATE = REPO_ROOT / "packages/linux/sunshine/files/sunshine.conf"


def render_template(template: Path, variables: dict[str, str]) -> str:
    command = ["dotman", "render", "jinja"]
    for key, value in variables.items():
        command.extend(["--var", f"{key}={value}"])
    command.append(str(template))
    completed = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return completed.stdout


def render_sunshine(vendor: str) -> str:
    return render_template(
        SUNSHINE_TEMPLATE,
        {
            "desktop.session": "hyprland",
            "render_gpu.pci": "0000:01:00.0",
            "render_gpu.vendor": vendor,
        },
    )


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
@pytest.mark.parametrize(("vendor", "encoder_line"), [("nvidia", "encoder = nvenc"), ("amd", "encoder = vaapi")])
def test_sunshine_encodes_and_captures_on_the_selected_gpu(vendor: str, encoder_line: str) -> None:
    rendered = render_sunshine(vendor).splitlines()

    assert "adapter_name = /dev/dri/by-path/pci-0000:01:00.0-render" in rendered
    assert encoder_line in rendered


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
def test_sunshine_leaves_encoder_to_autodetect_for_unmapped_vendors() -> None:
    rendered = render_sunshine("unknown").splitlines()

    assert not any(line.startswith("encoder =") for line in rendered)




DESKTOP_GPU_RUN_TEMPLATE = REPO_ROOT / "packages/linux/desktop/files/local/bin/desktop-gpu-run"
XDG_OPEN_SHIM = REPO_ROOT / "packages/linux/desktop/files/local/bin/xdg-open"
ZSHENV_PATH = REPO_ROOT / "packages/shell/files/zshenv"
OBSIDIAN_WRAPPER = REPO_ROOT / "packages/bin/files/bin/obsidian"
NO_DOTMAN = pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")

DUAL_GPU_VARS = {
    "render_gpu.pci": "0000:01:00.0",
    "desktop_gpu.pci": "0000:79:00.0",
    "desktop_gpu.dri_prime": "pci-0000_79_00_0",
    "desktop_gpu.egl_vendor": "/fake/egl/50_mesa.json",
}
OFFLOAD_ENV_NAMES = ("__EGL_VENDOR_LIBRARY_FILENAMES", "DRI_PRIME", "_DESKTOP_GPU_OFFLOAD")

# Stands in for the wrapped command: prints its offload env, then its args, one per line.
PROBE_COMMAND = """\
#!/bin/sh
for name in __EGL_VENDOR_LIBRARY_FILENAMES DRI_PRIME _DESKTOP_GPU_OFFLOAD; do
  eval "value=\\${$name-<unset>}"
  echo "$name=$value"
done
for arg in "$@"; do echo "arg=$arg"; done
"""


def run_rendered_desktop_gpu_run(
    tmp_path: Path, variables: dict[str, str], *args: str
) -> subprocess.CompletedProcess[str]:
    script = tmp_path / "desktop-gpu-run"
    script.write_text(render_template(DESKTOP_GPU_RUN_TEMPLATE, variables))
    script.chmod(0o755)
    probe = tmp_path / "probe-command"
    probe.write_text(PROBE_COMMAND)
    probe.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in OFFLOAD_ENV_NAMES}
    return subprocess.run(
        [str(script), *(str(probe) if a == "{probe}" else a for a in args)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


@NO_DOTMAN
def test_desktop_gpu_run_offloads_to_desktop_gpu_on_dual_gpu_hosts(tmp_path: Path) -> None:
    result = run_rendered_desktop_gpu_run(tmp_path, DUAL_GPU_VARS, "{probe}", "--flag", "value")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "__EGL_VENDOR_LIBRARY_FILENAMES=/fake/egl/50_mesa.json",
        "DRI_PRIME=pci-0000_79_00_0",
        "_DESKTOP_GPU_OFFLOAD=1",
        "arg=--flag",
        "arg=value",
    ]


@NO_DOTMAN
def test_desktop_gpu_run_chromium_mode_prepends_render_node_override(tmp_path: Path) -> None:
    result = run_rendered_desktop_gpu_run(tmp_path, DUAL_GPU_VARS, "--chromium", "{probe}", "--flag")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-2:] == [
        "arg=--render-node-override=/dev/dri/by-path/pci-0000:79:00.0-render",
        "arg=--flag",
    ]
    assert "_DESKTOP_GPU_OFFLOAD=1" in result.stdout.splitlines()


@NO_DOTMAN
def test_desktop_gpu_run_omits_dri_prime_when_empty(tmp_path: Path) -> None:
    variables = {
        **DUAL_GPU_VARS,
        "desktop_gpu.dri_prime": "",
        "desktop_gpu.egl_vendor": "/fake/egl/10_nvidia.json",
    }
    result = run_rendered_desktop_gpu_run(tmp_path, variables, "{probe}", "--flag")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "__EGL_VENDOR_LIBRARY_FILENAMES=/fake/egl/10_nvidia.json",
        "DRI_PRIME=<unset>",
        "_DESKTOP_GPU_OFFLOAD=1",
        "arg=--flag",
    ]


@NO_DOTMAN
@pytest.mark.parametrize(
    "variables",
    [
        {**DUAL_GPU_VARS, "desktop_gpu.pci": DUAL_GPU_VARS["render_gpu.pci"]},
        {**DUAL_GPU_VARS, "desktop_gpu.egl_vendor": ""},
    ],
    ids=["single-gpu", "missing-egl-vendor"],
)
def test_desktop_gpu_run_passes_through_without_offload(tmp_path: Path, variables: dict[str, str]) -> None:
    result = run_rendered_desktop_gpu_run(tmp_path, variables, "--chromium", "{probe}", "--flag")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "__EGL_VENDOR_LIBRARY_FILENAMES=<unset>",
        "DRI_PRIME=<unset>",
        "_DESKTOP_GPU_OFFLOAD=<unset>",
        "arg=--flag",
    ]


@NO_DOTMAN
def test_desktop_gpu_run_omits_dri_prime_when_empty(tmp_path: Path) -> None:
    variables = {
        **DUAL_GPU_VARS,
        "desktop_gpu.dri_prime": "",
        "desktop_gpu.egl_vendor": "/fake/egl/10_nvidia.json",
    }
    result = run_rendered_desktop_gpu_run(tmp_path, variables, "{probe}", "--flag")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "__EGL_VENDOR_LIBRARY_FILENAMES=/fake/egl/10_nvidia.json",
        "DRI_PRIME=<unset>",
        "_DESKTOP_GPU_OFFLOAD=1",
        "arg=--flag",
    ]


@NO_DOTMAN
@pytest.mark.parametrize("args", [(), ("--chromium",)], ids=["no-args", "only-chromium"])
def test_desktop_gpu_run_without_a_command_exits_64(tmp_path: Path, args: tuple[str, ...]) -> None:
    result = run_rendered_desktop_gpu_run(tmp_path, DUAL_GPU_VARS, *args)

    assert result.returncode == 64
    assert "usage" in result.stderr


@pytest.mark.skipif(shutil.which("zsh") is None, reason="zsh not installed")
@pytest.mark.parametrize(
    ("inherited", "expected"),
    [
        (
            {"_DESKTOP_GPU_OFFLOAD": "1", "DRI_PRIME": "pci-x", "__EGL_VENDOR_LIBRARY_FILENAMES": "/x.json"},
            ["__EGL_VENDOR_LIBRARY_FILENAMES=<unset>", "DRI_PRIME=<unset>", "_DESKTOP_GPU_OFFLOAD=<unset>"],
        ),
        (
            {"DRI_PRIME": "1", "__EGL_VENDOR_LIBRARY_FILENAMES": "/user.json"},
            ["__EGL_VENDOR_LIBRARY_FILENAMES=/user.json", "DRI_PRIME=1", "_DESKTOP_GPU_OFFLOAD=<unset>"],
        ),
    ],
    ids=["inherited-from-offloaded-app", "explicit-user-values"],
)
def test_zshenv_clears_offload_vars_only_when_marked_as_inherited(
    tmp_path: Path, inherited: dict[str, str], expected: list[str]
) -> None:
    zdotdir = tmp_path / "zdotdir"
    zdotdir.mkdir()
    (zdotdir / ".zshenv").write_text(ZSHENV_PATH.read_text())
    env = {k: v for k, v in os.environ.items() if k not in OFFLOAD_ENV_NAMES}
    env.update(inherited, HOME=str(tmp_path), ZDOTDIR=str(zdotdir))

    result = subprocess.run(
        ["zsh", "-c", 'for n in __EGL_VENDOR_LIBRARY_FILENAMES DRI_PRIME _DESKTOP_GPU_OFFLOAD; do echo "$n=${(P)n-<unset>}"; done'],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == expected


def run_obsidian_wrapper(tmp_path: Path, *, with_gpu_run: bool) -> list[str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    # The wrapper hardcodes /usr/bin/obsidian; run a copy with that path pointed at a recorder.
    recorder = bin_dir / "recorder"
    recorder.write_text('#!/bin/sh\necho "ELECTRON_RUN_AS_NODE=${ELECTRON_RUN_AS_NODE-<unset>}"\nfor a in "$@"; do echo "arg=$a"; done\n')
    recorder.chmod(0o755)
    wrapper = tmp_path / "obsidian"
    wrapper.write_text(OBSIDIAN_WRAPPER.read_text().replace("/usr/bin/obsidian", str(recorder)))
    wrapper.chmod(0o755)
    if with_gpu_run:
        gpu_run = bin_dir / "desktop-gpu-run"
        gpu_run.write_text('#!/bin/sh\necho "via-desktop-gpu-run $1"\nshift\nexec "$@"\n')
        gpu_run.chmod(0o755)
    env = {k: v for k, v in os.environ.items()}
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env["PATH"] = f"{bin_dir}:/usr/bin:/bin" if with_gpu_run else "/usr/bin:/bin"
    result = subprocess.run(
        [str(wrapper), "vault"], env=env, capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_obsidian_wrapper_delegates_through_desktop_gpu_run_when_available(tmp_path: Path) -> None:
    lines = run_obsidian_wrapper(tmp_path, with_gpu_run=True)

    assert lines == ["via-desktop-gpu-run --chromium", "ELECTRON_RUN_AS_NODE=<unset>", "arg=vault"]


def test_obsidian_wrapper_runs_directly_when_desktop_gpu_run_is_absent(tmp_path: Path) -> None:
    lines = run_obsidian_wrapper(tmp_path, with_gpu_run=False)

    assert lines == ["ELECTRON_RUN_AS_NODE=<unset>", "arg=vault"]


@pytest.mark.parametrize(
    ("inherited", "expected"),
    [
        (
            {"_DESKTOP_GPU_OFFLOAD": "1", "DRI_PRIME": "pci-x", "__EGL_VENDOR_LIBRARY_FILENAMES": "/x.json"},
            ["__EGL_VENDOR_LIBRARY_FILENAMES=<unset>", "DRI_PRIME=<unset>", "_DESKTOP_GPU_OFFLOAD=<unset>", "arg=steam://run/570"],
        ),
        (
            {"DRI_PRIME": "1", "__EGL_VENDOR_LIBRARY_FILENAMES": "/user.json"},
            ["__EGL_VENDOR_LIBRARY_FILENAMES=/user.json", "DRI_PRIME=1", "_DESKTOP_GPU_OFFLOAD=<unset>", "arg=steam://run/570"],
        ),
    ],
    ids=["inherited-from-offloaded-app", "explicit-user-values"],
)
def test_xdg_open_shim_clears_offload_vars_only_when_marked_as_inherited(
    tmp_path: Path, inherited: dict[str, str], expected: list[str]
) -> None:
    probe = tmp_path / "real-xdg-open"
    probe.write_text(PROBE_COMMAND)
    probe.chmod(0o755)
    shim = tmp_path / "xdg-open"
    shim.write_text(XDG_OPEN_SHIM.read_text().replace("/usr/bin/xdg-open", str(probe)))
    shim.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in OFFLOAD_ENV_NAMES}
    env.update(inherited)

    result = subprocess.run(
        [str(shim), "steam://run/570"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == expected

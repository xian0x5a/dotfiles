from __future__ import annotations

import ctypes.util
import os
import re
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


def test_render_vars_populates_render_and_desktop_gpu_fields() -> None:
    assert select_gpu.render_vars(NVIDIA_DGPU, AMD_IGPU) == {
        "render_gpu.pci": "0000:01:00.0",
        "render_gpu.vendor": "nvidia",
        "desktop_gpu.pci": "0000:79:00.0",
        "desktop_gpu.vendor": "amd",
    }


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


CLIENT_RULES_TEMPLATE = REPO_ROOT / "packages/niri/files/config/niri/cfg/client-rules.kdl"
RENDER_PCI = "0000:01:00.0"
DESKTOP_PCI = "0000:05:00.0"


def render_client_rules(desktop_pci: str) -> str:
    return render_template(
        CLIENT_RULES_TEMPLATE,
        {"render_gpu.pci": RENDER_PCI, "desktop_gpu.pci": desktop_pci, "desktop_gpu.vendor": "amd"},
    )


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
def test_niri_client_rules_target_the_desktop_gpu_only_on_dual_gpu_hosts() -> None:
    dual = render_client_rules(DESKTOP_PCI).splitlines()
    assert any(line.strip() == "client-rule {" for line in dual)
    assert f'    render-device "/dev/dri/by-path/pci-{DESKTOP_PCI}-render"' in dual

    single = render_client_rules(RENDER_PCI).splitlines()
    code = [line for line in single if not line.strip().startswith("//")]
    assert not any("client-rule" in line or "render-device" in line for line in code)


UNUSABLE_DESKTOP_GPUS = {
    "desktop-gpu-unset": {},
    "empty-pci": {"desktop_gpu.pci": "", "desktop_gpu.vendor": "amd"},
    "nvidia-vendor": {"desktop_gpu.pci": DESKTOP_PCI, "desktop_gpu.vendor": "nvidia"},
    "unknown-vendor": {"desktop_gpu.pci": DESKTOP_PCI, "desktop_gpu.vendor": "unknown"},
    "missing-vendor": {"desktop_gpu.pci": DESKTOP_PCI},
}


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
@pytest.mark.parametrize("desktop_gpu", UNUSABLE_DESKTOP_GPUS.values(), ids=UNUSABLE_DESKTOP_GPUS.keys())
def test_niri_client_rules_leave_every_client_on_the_render_gpu_when_desktop_gpu_is_unusable(
    desktop_gpu: dict[str, str],
) -> None:
    rendered = render_template(CLIENT_RULES_TEMPLATE, {"render_gpu.pci": RENDER_PCI, **desktop_gpu})

    code = [line for line in rendered.splitlines() if not line.strip().startswith("//")]
    assert not any("client-rule" in line or "render-device" in line for line in code)


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
@pytest.mark.parametrize("vendor", ["amd", "intel"])
def test_niri_client_rules_apply_to_mesa_desktop_gpus(vendor: str) -> None:
    rendered = render_template(
        CLIENT_RULES_TEMPLATE,
        {"render_gpu.pci": RENDER_PCI, "desktop_gpu.pci": DESKTOP_PCI, "desktop_gpu.vendor": vendor},
    )

    assert f'    render-device "/dev/dri/by-path/pci-{DESKTOP_PCI}-render"' in rendered.splitlines()


KDL_EXE_MATCH = re.compile(r'match exe=(?:r(#+)"(.*?)"\1|"(.*?)")')
MATCHED_EXECUTABLES = [
    "/opt/google/chrome/chrome",
    "/usr/lib/electron43/electron",
    "/usr/share/code/code",
    "/tmp/.mount_t3codeOKjdcB/t3code",
    "/tmp/tmp.X/appimage_extracted_abc/t3code",
    "/usr/bin/ghostty",
]
UNMATCHED_EXECUTABLES = [
    "/opt/google/chrome/chrome_crashpad_handler",
    "/home/x/Applications/t3code.AppImage",
    "/tmp/.mount_t3codeX/resources/resource-monitor/t3-resource-monitor",
    "/usr/bin/code",
    "/tmp/.mount_t3codeX/t3code_helper",
]


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
def test_niri_client_rules_match_exactly_the_heavy_desktop_apps() -> None:
    rendered = render_client_rules(DESKTOP_PCI)
    patterns = [raw or plain for _, raw, plain in KDL_EXE_MATCH.findall(rendered)]

    for executable in MATCHED_EXECUTABLES:
        assert any(re.search(pattern, executable) for pattern in patterns), executable
    for executable in UNMATCHED_EXECUTABLES:
        assert not any(re.search(pattern, executable) for pattern in patterns), executable


@pytest.mark.skipif(shutil.which("dotman") is None, reason="dotman CLI not installed")
@pytest.mark.skipif(shutil.which("niri") is None, reason="niri not installed")
def test_niri_accepts_the_rendered_client_rules(tmp_path: Path) -> None:
    config = tmp_path / "client-rules.kdl"
    config.write_text(render_client_rules(DESKTOP_PCI))

    subprocess.run(["niri", "validate", "-c", str(config)], check=True, capture_output=True, text=True, timeout=30)



OBSIDIAN_WRAPPER = REPO_ROOT / "packages/bin/files/bin/obsidian"


def run_obsidian_wrapper(tmp_path: Path) -> list[str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    # The wrapper hardcodes /usr/bin/obsidian; run a copy with that path pointed at a recorder.
    recorder = bin_dir / "recorder"
    recorder.write_text('#!/bin/sh\necho "ELECTRON_RUN_AS_NODE=${ELECTRON_RUN_AS_NODE-<unset>}"\nfor a in "$@"; do echo "arg=$a"; done\n')
    recorder.chmod(0o755)
    wrapper = tmp_path / "obsidian"
    wrapper.write_text(OBSIDIAN_WRAPPER.read_text().replace("/usr/bin/obsidian", str(recorder)))
    wrapper.chmod(0o755)
    env = {k: v for k, v in os.environ.items()}
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env["PATH"] = "/usr/bin:/bin"
    result = subprocess.run(
        [str(wrapper), "vault"], env=env, capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_obsidian_wrapper_clears_electron_run_as_node(tmp_path: Path) -> None:
    lines = run_obsidian_wrapper(tmp_path)

    assert lines == ["ELECTRON_RUN_AS_NODE=<unset>", "arg=vault"]

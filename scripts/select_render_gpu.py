#!/usr/bin/env python3
"""Select the host's render GPU and optional desktop GPU.

Render GPU (compositor, Sunshine capture/encode, and games):
1. Prefer GPUs whose Vulkan driver reports a discrete device type.
2. Among those (or among all GPUs when none is discrete), the largest memory window
   (largest prefetchable PCI BAR) wins. A tie fails instead of guessing.

Desktop GPU (optional secondary GPU that niri `client-rule`s assign heavy desktop apps to):
1. Exclude the selected render GPU and consider only non-discrete GPUs (integrated
   GPUs, or GPUs with unknown Vulkan type when no Vulkan ICD is installed for them);
   if none remain, reuse the render GPU (no offload).
2. Among candidates, the largest memory window wins. A tie fails instead of guessing.

`vars.render_gpu.pci` and `vars.desktop_gpu.pci` (PCI addresses such as `0000:01:00.0`)
override detection. Setting `vars.desktop_gpu.pci` equal to `vars.render_gpu.pci`
disables desktop offload on a multi-GPU host.

Everything here is readable without root: sysfs for devices and BARs, and Vulkan
physical-device properties (no logical device is created).
"""

from __future__ import annotations

import argparse
import ctypes
from dataclasses import dataclass
import os
from pathlib import Path
import sys
from collections.abc import Sequence


SYSFS_ROOT = Path("/sys")
OVERRIDE_ENV = "DOTMAN_VAR_render_gpu__pci"  # dotman exports `vars.render_gpu.pci` under this name
DESKTOP_OVERRIDE_ENV = "DOTMAN_VAR_desktop_gpu__pci"  # dotman exports `vars.desktop_gpu.pci`
DISPLAY_CLASS_PREFIX = "0x03"
VENDOR_NAMES = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}
# Arch package with Mesa's Vulkan driver for a desktop GPU vendor.
MESA_VULKAN_PACKAGES = {"amd": "vulkan-radeon", "intel": "vulkan-intel"}
# dotman keeps a render command's stderr private except lines with these markers: a
# warning on a successful render, or the reason for a failed one. Run by hand, they
# print as is.
DOTMAN_WARNING = "dotman-warning:"
DOTMAN_ERROR = "dotman-error:"

# Linux `include/linux/ioport.h`
IORESOURCE_MEM = 0x200
IORESOURCE_PREFETCH = 0x2000
# sysfs `resource` lines 0-5 are BARs; later lines are the expansion ROM and bridge windows.
PCI_BAR_COUNT = 6


class GpuSelectionError(RuntimeError):
    pass


@dataclass(frozen=True)
class Gpu:
    pci: str
    vendor: str
    kind: str | None  # Vulkan device type ("discrete", "integrated", ...); None when unknown
    memory_window: int  # bytes


def read_memory_window(resource_path: Path) -> int:
    largest = 0
    for line in resource_path.read_text().splitlines()[:PCI_BAR_COUNT]:
        start, end, flags = (int(field, 16) for field in line.split())
        is_prefetchable_memory = flags & IORESOURCE_MEM and flags & IORESOURCE_PREFETCH
        if is_prefetchable_memory and end > start:
            largest = max(largest, end - start + 1)
    return largest


def discover_gpus(sysfs_root: Path, vulkan_kinds: dict[str, str]) -> list[Gpu]:
    gpus: dict[str, Gpu] = {}
    for render_node in sorted((sysfs_root / "class/drm").glob("renderD*")):
        device = (render_node / "device").resolve()
        if not (device / "class").read_text().strip().startswith(DISPLAY_CLASS_PREFIX):
            continue
        vendor_id = (device / "vendor").read_text().strip()
        gpus[device.name] = Gpu(
            pci=device.name,
            vendor=VENDOR_NAMES.get(vendor_id, "unknown"),
            kind=vulkan_kinds.get(device.name),
            memory_window=read_memory_window(device / "resource"),
        )
    return list(gpus.values())


def select_primary_gpu(gpus: Sequence[Gpu], override_pci: str | None = None) -> Gpu:
    if override_pci:
        for gpu in gpus:
            if gpu.pci == override_pci:
                return gpu
        raise GpuSelectionError(f"vars.render_gpu.pci = {override_pci} does not match any GPU")

    if not gpus:
        raise GpuSelectionError("no GPU render nodes found under /sys/class/drm")

    discrete = [gpu for gpu in gpus if gpu.kind == "discrete"]
    pool = discrete or list(gpus)
    largest = max(gpu.memory_window for gpu in pool)
    winners = [gpu for gpu in pool if gpu.memory_window == largest]
    if len(winners) > 1:
        tied = ", ".join(gpu.pci for gpu in winners)
        raise GpuSelectionError(f"GPUs tie on memory window ({tied}); set vars.render_gpu.pci in local vars")
    return winners[0]


def select_desktop_gpu(gpus: Sequence[Gpu], primary: Gpu, override_pci: str | None = None) -> Gpu:
    if override_pci:
        for gpu in gpus:
            if gpu.pci == override_pci:
                return gpu
        raise GpuSelectionError(f"vars.desktop_gpu.pci = {override_pci} does not match any GPU")

    # Auto-offload only onto a non-discrete secondary GPU (integrated, or untyped when
    # no Vulkan ICD is installed for it); never auto-offload onto a known discrete GPU
    # when the user moved render_gpu onto the iGPU.
    candidates = [gpu for gpu in gpus if gpu != primary and gpu.kind != "discrete"]
    if not candidates:
        return primary
    largest = max(gpu.memory_window for gpu in candidates)
    winners = [gpu for gpu in candidates if gpu.memory_window == largest]
    if len(winners) > 1:
        tied = ", ".join(gpu.pci for gpu in winners)
        raise GpuSelectionError(f"desktop GPUs tie on memory window ({tied}); set vars.desktop_gpu.pci in local vars")
    return winners[0]


# --- Vulkan (properties only) -------------------------------------------------------

VK_SUCCESS = 0
VK_API_VERSION_1_1 = (1 << 22) | (1 << 12)
VK_STRUCTURE_TYPE_APPLICATION_INFO = 0
VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO = 1
VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2 = 1000059001
VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PCI_BUS_INFO_PROPERTIES_EXT = 1000212000
VK_EXT_PCI_BUS_INFO = b"VK_EXT_pci_bus_info"
VK_DEVICE_TYPES = {0: "other", 1: "integrated", 2: "discrete", 3: "virtual", 4: "cpu"}


class VkApplicationInfo(ctypes.Structure):
    _fields_ = [
        ("sType", ctypes.c_uint32),
        ("pNext", ctypes.c_void_p),
        ("pApplicationName", ctypes.c_char_p),
        ("applicationVersion", ctypes.c_uint32),
        ("pEngineName", ctypes.c_char_p),
        ("engineVersion", ctypes.c_uint32),
        ("apiVersion", ctypes.c_uint32),
    ]


class VkInstanceCreateInfo(ctypes.Structure):
    _fields_ = [
        ("sType", ctypes.c_uint32),
        ("pNext", ctypes.c_void_p),
        ("flags", ctypes.c_uint32),
        ("pApplicationInfo", ctypes.POINTER(VkApplicationInfo)),
        ("enabledLayerCount", ctypes.c_uint32),
        ("ppEnabledLayerNames", ctypes.c_void_p),
        ("enabledExtensionCount", ctypes.c_uint32),
        ("ppEnabledExtensionNames", ctypes.c_void_p),
    ]


class VkExtensionProperties(ctypes.Structure):
    _fields_ = [("extensionName", ctypes.c_char * 256), ("specVersion", ctypes.c_uint32)]


class VkPhysicalDevicePCIBusInfoProperties(ctypes.Structure):
    _fields_ = [
        ("sType", ctypes.c_uint32),
        ("pNext", ctypes.c_void_p),
        ("pciDomain", ctypes.c_uint32),
        ("pciBus", ctypes.c_uint32),
        ("pciDevice", ctypes.c_uint32),
        ("pciFunction", ctypes.c_uint32),
    ]


class VkPhysicalDeviceProperties2(ctypes.Structure):
    # Only the leading VkPhysicalDeviceProperties fields are read; the tail reserves room
    # for the rest of the struct (limits, sparse properties) that the driver writes.
    _fields_ = [
        ("sType", ctypes.c_uint32),
        ("pNext", ctypes.c_void_p),
        ("apiVersion", ctypes.c_uint32),
        ("driverVersion", ctypes.c_uint32),
        ("vendorID", ctypes.c_uint32),
        ("deviceID", ctypes.c_uint32),
        ("deviceType", ctypes.c_int32),
        ("deviceName", ctypes.c_char * 256),
        ("_rest", ctypes.c_uint8 * 4096),
    ]


def _declare_vulkan_signatures(vulkan: ctypes.CDLL) -> None:
    # Vulkan handles are 64-bit pointers. Without argtypes, ctypes passes a Python int
    # as a 32-bit C int, truncating the handle and crashing the driver.
    handle = ctypes.c_void_p
    count = ctypes.POINTER(ctypes.c_uint32)
    signatures = {
        "vkCreateInstance": (ctypes.c_int32, [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(handle)]),
        "vkDestroyInstance": (None, [handle, ctypes.c_void_p]),
        "vkEnumeratePhysicalDevices": (ctypes.c_int32, [handle, count, ctypes.c_void_p]),
        "vkEnumerateDeviceExtensionProperties": (ctypes.c_int32, [handle, ctypes.c_char_p, count, ctypes.c_void_p]),
        "vkGetPhysicalDeviceProperties2": (None, [handle, ctypes.c_void_p]),
    }
    for name, (restype, argtypes) in signatures.items():
        function = getattr(vulkan, name)
        function.restype = restype
        function.argtypes = argtypes


def _supports_pci_bus_info(vulkan: ctypes.CDLL, device: ctypes.c_void_p) -> bool:
    count = ctypes.c_uint32(0)
    vulkan.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(count), None)
    extensions = (VkExtensionProperties * count.value)()
    vulkan.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(count), extensions)
    return any(extension.extensionName == VK_EXT_PCI_BUS_INFO for extension in extensions)


def warn(message: str) -> None:
    print(f"{DOTMAN_WARNING} select_render_gpu: {message}", file=sys.stderr)


def read_vulkan_kinds() -> dict[str, str]:
    """Map PCI address -> Vulkan device type. Empty when Vulkan is unavailable."""
    try:
        vulkan = ctypes.CDLL("libvulkan.so.1")
    except OSError as error:
        warn(f"Vulkan unavailable ({error}); ranking by memory window only")
        return {}
    _declare_vulkan_signatures(vulkan)

    app_info = VkApplicationInfo(sType=VK_STRUCTURE_TYPE_APPLICATION_INFO, apiVersion=VK_API_VERSION_1_1)
    create_info = VkInstanceCreateInfo(
        sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, pApplicationInfo=ctypes.pointer(app_info)
    )
    instance = ctypes.c_void_p()
    result = vulkan.vkCreateInstance(ctypes.byref(create_info), None, ctypes.byref(instance))
    if result != VK_SUCCESS:
        warn(f"vkCreateInstance failed ({result}); ranking by memory window only")
        return {}

    kinds: dict[str, str] = {}
    try:
        count = ctypes.c_uint32(0)
        vulkan.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), None)
        devices = (ctypes.c_void_p * count.value)()
        vulkan.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), devices)
        for device in devices:
            if not _supports_pci_bus_info(vulkan, device):
                continue
            pci_info = VkPhysicalDevicePCIBusInfoProperties(
                sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PCI_BUS_INFO_PROPERTIES_EXT
            )
            properties = VkPhysicalDeviceProperties2(
                sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,
                pNext=ctypes.cast(ctypes.pointer(pci_info), ctypes.c_void_p),
            )
            vulkan.vkGetPhysicalDeviceProperties2(device, ctypes.byref(properties))
            pci = (
                f"{pci_info.pciDomain:04x}:{pci_info.pciBus:02x}:"
                f"{pci_info.pciDevice:02x}.{pci_info.pciFunction:x}"
            )
            kinds.setdefault(pci, VK_DEVICE_TYPES.get(properties.deviceType, "other"))
    finally:
        vulkan.vkDestroyInstance(instance, None)
    return kinds


# --- CLI ------------------------------------------------------------------------------


def select_host_gpus() -> tuple[Gpu, Gpu, list[Gpu]]:
    gpus = discover_gpus(SYSFS_ROOT, read_vulkan_kinds())
    primary = select_primary_gpu(gpus, os.environ.get(OVERRIDE_ENV))
    desktop = select_desktop_gpu(gpus, primary, os.environ.get(DESKTOP_OVERRIDE_ENV))
    return primary, desktop, gpus


def warn_if_desktop_gpu_lacks_vulkan(primary: Gpu, desktop: Gpu) -> None:
    # Vulkan apps that niri assigns to the desktop GPU (GPUI apps such as herdr-app) pick
    # among the GPUs Vulkan lists, so without a driver for it they silently stay on the render GPU.
    if desktop == primary or desktop.kind is not None:
        return
    package = MESA_VULKAN_PACKAGES.get(desktop.vendor)
    install = f"; install {package}" if package else ""
    warn(
        f"desktop GPU {desktop.pci} ({desktop.vendor}) has no Vulkan driver, so Vulkan apps "
        f"assigned to it (GPUI apps such as herdr-app) run on the render GPU{install}"
    )


def render_vars(primary: Gpu, desktop: Gpu) -> dict[str, str]:
    return {
        "render_gpu.pci": primary.pci,
        "render_gpu.vendor": primary.vendor,
        "desktop_gpu.pci": desktop.pci,
        "desktop_gpu.vendor": desktop.vendor,
    }


def show() -> None:
    primary, desktop, gpus = select_host_gpus()
    for gpu in gpus:
        tags = []
        if gpu == primary:
            tags.append("render")
        if gpu == desktop and desktop != primary:
            tags.append("desktop")
        marker = "*" if gpu == primary else ("+" if gpu == desktop else " ")
        window_mib = gpu.memory_window // (1024 * 1024)
        suffix = f"  [{','.join(tags)}]" if tags else ""
        print(f"{marker} {gpu.pci}  vendor={gpu.vendor}  vulkan={gpu.kind or 'unknown'}  window={window_mib} MiB{suffix}")
    render_source = "vars.render_gpu.pci override" if os.environ.get(OVERRIDE_ENV) else "detected"
    desktop_source = "vars.desktop_gpu.pci override" if os.environ.get(DESKTOP_OVERRIDE_ENV) else "detected"
    print(f"render:  {primary.pci} ({render_source})")
    if desktop != primary:
        print(f"desktop: {desktop.pci} ({desktop_source})")
    else:
        print(f"desktop: {desktop.pci} (same as render; offload disabled)")
    warn_if_desktop_gpu_lacks_vulkan(primary, desktop)


def render(source: Path) -> None:
    primary, desktop, _ = select_host_gpus()
    warn_if_desktop_gpu_lacks_vulkan(primary, desktop)
    # Inherits dotman's DOTMAN_* profile context; --var adds the selected GPUs on top.
    command = ["dotman", "render", "jinja"]
    for key, value in render_vars(primary, desktop).items():
        command.extend(["--var", f"{key}={value}"])
    command.append(str(source))
    os.execvp(command[0], command)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="List GPU candidates and the selected render/desktop GPUs")
    render_parser = commands.add_parser("render", help="Render a Jinja source with vars.render_gpu.* and vars.desktop_gpu.*")
    render_parser.add_argument("source", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "show":
            show()
        else:
            render(args.source)
    except GpuSelectionError as error:
        print(f"{DOTMAN_ERROR} select_render_gpu: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

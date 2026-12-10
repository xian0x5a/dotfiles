# Render GPU

One GPU per Linux host renders the compositor, hosts Sunshine capture and encoding,
and runs games (`render_gpu`). The compositor and Sunshine must share it: screencopy
dmabufs allocated on one GPU cannot be imported by a compositor rendering on another
(for example an AMD iGPU rendering while Sunshine captures on an NVIDIA dGPU fails
with `createImageFromDmaBufs failed`).

On dual-GPU hosts with an integrated GPU, heavy desktop applications are selectively
offloaded to the secondary GPU (`desktop_gpu`) through `~/.local/bin/desktop-gpu-run`
(Mesa EGL + `DRI_PRIME`, plus `--render-node-override` for Chromium/Electron Wayland
clients). The session environment, compositor, Sunshine, Steam, Faugus, and all
unwrapped apps stay natively on `render_gpu`.

## Selection

`scripts/select_render_gpu.py` picks both GPUs at `dotman render` time, without root:

1. Candidates: PCI display devices (class `0x03`) behind `/sys/class/drm/renderD*`.
2. **`render_gpu`**: prefer GPUs whose Vulkan driver reports `VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU`
   (read via physical-device properties and `VK_EXT_pci_bus_info`; no device is created).
   A GPU without a Vulkan driver, or a host without `libvulkan`, counts as untyped.
   Among discrete GPUs, or among all GPUs when none is discrete, the largest memory window
   (largest prefetchable PCI BAR in sysfs `resource`) wins.
3. **`desktop_gpu`**: exclude `render_gpu` and consider remaining non-discrete GPUs
   (integrated, or untyped when no Vulkan ICD is installed for them);
   the largest memory window wins. On single-GPU hosts (or when only another discrete
   GPU remains), `desktop_gpu` falls back to `render_gpu` and offload is omitted.
4. No GPU, a tie on memory window, or an unmatched override (`vars.render_gpu.pci` or
   `vars.desktop_gpu.pci`) fails the render for every consumer.

Why these signals: the boot-VGA flag follows the BIOS primary-display setting, PCIe slot
flags need root, and NVIDIA exposes no VRAM size in sysfs. The memory window only separates
GPUs when Resizable BAR is on, so it is the secondary factor.

Inspect the decision:

```sh
uv run scripts/select_render_gpu.py show
```

## Override

Set PCI addresses in `~/.config/dotman/repos/main/local.toml`:

```toml
[vars.render_gpu]
pci = "0000:01:00.0"

# Optional: override desktop offload GPU (set equal to render_gpu.pci to disable offload)
# [vars.desktop_gpu]
# pci = "0000:79:00.0"
```

## Consumers

Each consumer uses a render command that runs the helper, which calls
`dotman render jinja` with `vars.render_gpu.*` (`pci`, `vendor`) and
`vars.desktop_gpu.*` (`pci`, `vendor`, `dri_prime`, `egl_vendor`):

- `packages/niri` `cfg/debug.kdl`: `render-drm-device "/dev/dri/by-path/pci-<render_gpu.pci>-render"`.
- `packages/linux/desktop` `~/.local/bin/desktop-gpu-run`: when `desktop_gpu.pci != render_gpu.pci`
  and `desktop_gpu.egl_vendor` is available, exports `__EGL_VENDOR_LIBRARY_FILENAMES`,
  `DRI_PRIME`, and `_DESKTOP_GPU_OFFLOAD=1` (and with `--chromium`, prepends
  `--render-node-override=/dev/dri/by-path/pci-<desktop_gpu.pci>-render`); on single-GPU
  hosts it execs the command directly. Offload targets Mesa/EGL iGPUs (overriding
  `desktop_gpu` to an NVIDIA GPU only sets EGL, not NVIDIA Vulkan offload). Used by
  targeted wrappers for Google Chrome (`packages/browser`), T3 Code (`packages/t3code`
  via `install_appimage.sh --exec-prefix`), Ghostty and VS Code (`packages/linux/desktop`),
  and Obsidian (`packages/bin` + `packages/linux/desktop`). Both `packages/shell/files/zshenv`
  (for zsh subshells) and `packages/linux/desktop` `~/.local/bin/xdg-open` (for cross-app
  launches such as `steam://` links or `shell.openExternal`) clear those variables whenever
  `_DESKTOP_GPU_OFFLOAD=1` so commands and apps launched from offloaded apps still use
  `render_gpu`. Non-zsh direct subprocesses spawned outside `xdg-open` inherit the parent
  environment.
- `packages/hyprland-experiment` `drm_device.lua`: sets `AQ_DRM_DEVICES` to the resolved
  `/dev/dri/by-path/pci-<pci>-card` (`AQ_DRM_DEVICES` splits on `:`, so it must be `/dev/dri/cardN`).
- `packages/linux/sunshine` `sunshine.conf`: `adapter_name = /dev/dri/by-path/pci-<pci>-render`
  (capture buffers, VAAPI and Vulkan encode) and `encoder` by vendor: `nvidia` → `nvenc`,
  `amd`/`intel` → `vaapi`; other vendors keep autodetection. Sunshine's NVENC path always uses
  CUDA device 0.

The value is fixed at push time: after changing GPUs, push these packages again.

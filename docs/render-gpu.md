# Render GPU

One GPU per Linux host renders the compositor, hosts Sunshine capture and encoding,
and runs games (`render_gpu`). The compositor and Sunshine must share it: screencopy
dmabufs allocated on one GPU cannot be imported by a compositor rendering on another
(for example an AMD iGPU rendering while Sunshine captures on an NVIDIA dGPU fails
with `createImageFromDmaBufs failed`).

On dual-GPU hosts with an integrated GPU, the niri fork assigns heavy desktop applications
to the secondary GPU (`desktop_gpu`) with `client-rule`s. niri advertises `desktop_gpu` as
the matching client's linux-dmabuf main device, so the client allocates and renders there
while niri still composites on `render_gpu`. No launcher wrapper, flag, or environment
variable is involved, so the assignment holds however the app starts, including an
AppImage relaunching itself after an update. The compositor, Sunshine, Steam, Faugus,
Xwayland clients, and every unmatched app stay on `render_gpu`.

Assign only clients that take their GPU from the compositor's main device. A matched client
that picks its GPU some other way still gets offered only LINEAR buffer formats.

- Chromium and Electron pick their render node from the main device. The manual
  `--render-node-override` flag would override that choice, so none is passed. glvnd then
  picks the EGL vendor that owns the node (Mesa for the iGPU). Do not force
  `__EGL_VENDOR_LIBRARY_FILENAMES` to Mesa: Mesa's EGL fails to initialize on an NVIDIA
  render node, and Chromium then falls back to software rendering.
- Ghostty (GTK, OpenGL) follows the main device.
- GPUI apps such as herdr-app pick a Vulkan device themselves and rank the main device's GPU
  first, so they follow it too, but only once that GPU has a Vulkan driver (`vulkan-radeon` for
  AMD). Without one they stay on `render_gpu`.

Rules match the connecting process's executable (`exe`), because a client's GPU is fixed
before it opens a window. Every window of one process shares one GPU (Chrome web apps run
in the browser process), and all X11 apps share `xwayland-satellite`. A rule changes only
clients that connect after niri loads it: restart an app to move it. niri can assign
devices only if it started with a `render-device` rule in its config, and while such a rule
exists it hides the legacy `wl_drm` global from every client. Rule semantics live
in the fork's `docs/wiki/Configuration:-Client-Rules.md`.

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
   `vars.desktop_gpu.pci`) fails the render for every consumer. dotman shows the reason
   after the failed target's exit status.

Why these signals: the boot-VGA flag follows the BIOS primary-display setting, PCIe slot
flags need root, and NVIDIA exposes no VRAM size in sysfs. The memory window only separates
GPUs when Resizable BAR is on, so it is the secondary factor.

Inspect the decision:

```sh
uv run scripts/select_render_gpu.py show
```

It also warns when the desktop GPU has no Vulkan driver and names the package to install.
`dotman push`, `pull` and `sync` show this warning as `warning: select_render_gpu: ...`
under each target the script renders. The script marks the lines dotman may show with
`dotman-warning:` (and a failure's reason with `dotman-error:`); dotman hides the rest of a
render command's stderr.

## Override

Set PCI addresses in `~/.config/dotman/repos/main/local.toml`:

```toml
[vars.render_gpu]
pci = "0000:01:00.0"

# Optional: override the desktop GPU (set equal to render_gpu.pci to disable client rules).
# Only a Mesa GPU (AMD, Intel) gets client rules: the proprietary NVIDIA driver cannot render
# the LINEAR buffers a rule offers, so Chromium on it would fall back to software rendering.
# [vars.desktop_gpu]
# pci = "0000:79:00.0"
```

## Consumers

Each consumer uses a render command that runs the helper, which calls
`dotman render jinja` with `vars.render_gpu.*` (`pci`, `vendor`) and
`vars.desktop_gpu.*` (`pci`, `vendor`):

- `packages/niri` `cfg/debug.kdl`: `render-drm-device "/dev/dri/by-path/pci-<render_gpu.pci>-render"`.
- `packages/niri` `cfg/client-rules.kdl`: when `desktop_gpu` is set, differs from `render_gpu`,
  and is a Mesa GPU (`vendor` `amd` or `intel`), one `client-rule` with
  `render-device "/dev/dri/by-path/pci-<desktop_gpu.pci>-render"` matching Google Chrome,
  Arch's system Electron (Obsidian), VS Code, the T3 Code AppImage, and Ghostty. Otherwise the
  file holds no rule and every client stays on `render_gpu`. If the rule's device is missing
  when niri starts, niri keeps matched clients on its own render device and logs a warning.
- `packages/hyprland-experiment` `drm_device.lua`: sets `AQ_DRM_DEVICES` to the resolved
  `/dev/dri/by-path/pci-<pci>-card` (`AQ_DRM_DEVICES` splits on `:`, so it must be `/dev/dri/cardN`).
- `packages/linux/sunshine` `sunshine.conf`: `adapter_name = /dev/dri/by-path/pci-<pci>-render`
  (capture buffers, VAAPI and Vulkan encode) and `encoder` by vendor: `nvidia` → `nvenc`,
  `amd`/`intel` → `vaapi`; other vendors keep autodetection. Sunshine's NVENC path always uses
  CUDA device 0.

The value is fixed at push time: after changing GPUs, push these packages again.

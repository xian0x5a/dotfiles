# Arch system

Owns Arch base-system, package-manager, and initramfs configuration, temp-dir cleanup ages (`tmpfiles.d`), the stored coredump size cap, zram swap size, plus the repo bootstrap path for `paru`.

Package caches stay bounded: `paccache.timer` prunes `/var/cache/pacman/pkg` weekly to the last 3 versions per package, and paru's `CleanAfter` deletes downloaded sources and built AUR packages after install. Downgrade repo packages from the cache or the Arch Linux Archive, and AUR packages with `downgrade`, which rebuilds old versions from the PKGBUILD history in `~/.cache/paru/clone`.

`pre_push` runs `scripts/install_paru.sh` before syncing pacman/paru config. The shared Arch install helpers also call that script when `paru` is missing, so package hooks using `{{ INSTALL }}` can self-bootstrap on a fresh Arch host.

Override knobs, mainly for testing or recovery:

- `PARU_AUR_PACKAGE` — AUR package to clone/build; default `paru-bin`
- `PARU_AUR_GIT_URL` — clone URL; default derives from package name
- `PARU_AUR_SOURCE_DIR` — checkout/build directory; default under XDG cache

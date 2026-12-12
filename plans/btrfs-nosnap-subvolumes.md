---
status: open
---

# Move disposable data out of snapper snapshots

## Goal

Data that can be re-downloaded or rebuilt, and that must not rewind when `@`
or `@home` is restored, lives in its own top-level subvolume mounted at its
usual path, so snapper never captures it.

## Intention

snapper snapshots `/` and `/home` every hour, and snap-pac adds root pre/post
snapshots on every pacman transaction. Large churny data inside `@`/`@home`
gets pinned: deleted Docker images, finished downloads, stale build output and
crash dumps keep their space until the snapshots expire, up to a week. Restoring
`@` would also rewind Docker volumes and databases with the OS.

## Scope & Constraints

- Flat layout: every new subvolume is a direct child of the top level
  (`subvolid=5`) with its own fstab line, like `@log` and `@pkg`. No nested
  subvolumes in `@` or `@home`, no shared `@nosnap` with bind mounts, no
  symlinks.
- Name = lowercase basename of the mount point (`~/.cache` -> `@cache`).
- `chattr +C` only where data is rewritten in place: `@postgres`.
- Move data with `cp -a --reflink=auto` into the new subvolume, then mount it
  over the old path. The old contents stay hidden under the mount (reachable
  through a `subvolid=5` mount) until verified, then get removed.
- fstab is not tracked in this repo; `docs/btrfs-layout.md` records the layout.

## Work Plan

Batch 1, system (no logout needed):

| Subvolume | Mount point | Notes |
| --- | --- | --- |
| `@docker` | `/var/lib/docker` | stop docker.socket/service; restart previously running containers |
| `@tmp` | `/var/tmp` | root must stay `1777 root:root` |
| `@coredump` | `/var/lib/systemd/coredump` | plus `ExternalSizeMax=4G` (arch-system package) |
| `@postgres` | `/var/lib/postgres` | `+C` on the empty root; create before installing postgresql |

Script: `~/.agents/artifacts/outputs/dotfiles/2026-12-11/btrfs-nosnap-subvolumes/batch1-system.sh`
(run as root; rolls back fstab, mounts and Docker on failure).

Batch 2, home (from a TTY with the desktop session logged out):
`@downloads` -> `~/Downloads`, `@cache` -> `~/.cache`, `@sandbox` -> `~/sandbox`.
Each root `chown xian:xian`; fstab lines carry `x-gvfs-hide`. Add cargo
`build.build-dir = "/home/xian/.cache/cargo/build/{workspace-path-hash}"`,
then delete the old `target/` dirs (niri 128G, codex-rs 16G). uv needs no
change: 0.13 clones (reflinks) by default, verified across subvolumes.

Batch 3, games: `@games` -> `~/Games`, `@steamapps` ->
`~/.local/share/Steam/steamapps`. Quit Steam (the client too, not just the
game) and Faugus first. Copy with `cp -a --reflink=always` so a failed reflink
stops the run instead of writing 1.4T. Test Steam, one Proton game and Faugus
before reboot. Ordering O2 (tentative): run batch 3 first, set up the save
backup (dotfiles issue #14) before deleting the hidden originals. Do not start
without the user's go-ahead.

After each batch: remove the hidden old contents through a `subvolid=5`
mount, update `docs/btrfs-layout.md`.

## Validation

- `findmnt -no FSROOT <mountpoint>` prints `/<subvolume>`.
- Mode/owner of each new root equals the old directory's.
- Docker: driver overlay2, image/volume counts unchanged, previously running
  containers running again.
- `lsattr -d /var/lib/postgres` shows `C`; after installing postgresql,
  `lsattr -d /var/lib/postgres/data` shows `C`.
- Mounts come back after a reboot.

## Progress

- [x] Batch 1 run and verified (2026-12-11): all four mounted from their
  subvolumes; roots match the old mode/owner; `@postgres` has `C`; Docker
  overlay2 with 385 images, 23 volumes, all 11 containers back up; coredump cap
  installed (dotman reports the target in sync). Reflink copy used ~6G; Docker
  was down about 2.5 minutes. fstab backup: `/etc/fstab.bak-2026-12-11-201205`.
- [ ] Reboot, confirm the mounts come back
- [ ] Batch 1 old contents removed: compare old vs new first
  (`rsync -aHAXn --itemize-changes` through a `subvolid=5` mount), since
  PrivateTmp services keep writing to the old `/var/tmp` until they restart
- [ ] Batch 2
- [ ] Batch 3

## Surprises & Discoveries

- btrfs-assistant restore does migrate nested subvolumes into the restored
  subvolume, but fails when the snapshot has a non-empty directory at that
  path (a snapshot from before the conversion), leaving the live subvolume in
  the backup. Top-level subvolumes avoid the dependency.
- Arch's `postgresql.tmpfiles` creates `/var/lib/postgres/data` with `+C` and
  `700 postgres:postgres` on install.
- Fallocated files take random-order writes into 1 extent even with CoW; `+C`
  only matters for repeated rewrites. BitTorrent needs preallocation
  (aria2 `file-allocation=falloc`), not `+C`.
- `+C` files get no zstd compression and no checksums.
- Hardlinks fail across subvolumes (`EXDEV`); reflinks work across subvolumes
  and mounts of the same filesystem.
- The Steam client itself runs inside a pressure-vessel container that
  bind-mounts `/var/tmp`, so moving `/var/tmp` needs Steam fully quit, not just
  the game.
- With `set -E`, the ERR trap also runs inside `$(...)` subshells; the rollback
  guards on `$BASHPID == $$` so only the main shell rolls back.

## Decisions

- Top-level per-purpose subvolumes over nested: nested ones depend on the
  restore tool migrating them; manual or live-ISO restores orphan them.
- Over one shared `@nosnap`: snapshots and deletes work per subvolume, and bind
  mounts need explicit ordering against their source mount.
- `@postgres` over `@database`: each engine has a fixed data path; a generic
  subvolume needs bind mounts or symlinks per engine.
- No `@trash`: GIO trashes files from `@home` by renaming into
  `~/.local/share/Trash`, which fails across subvolumes; trashed files were
  already in snapshots at their original path anyway.
- No `@builds` and no symlinked `target/`: `cargo clean` deletes a symlinked
  `target` and the next build recreates it in place. cargo `build-dir` sends
  intermediates to `~/.cache` instead.
- Steam keeps its single default library, with `@steamapps` mounted at its
  path (option G3, agreed with the user and a Gemini Neon second opinion). No
  path changes, so Steam's `downloading/` -> `common/` renames stay on one
  mount, external tools keep their absolute game paths, and a reinstall needs
  only the fstab line; Steam stores library paths only in the noisy
  `libraryfolders.vdf`. Rejected:
  - Second Steam library in `@games` (G1): Steam's "Move install folder" copies
    bytes (no reflink) and breaks on mixed-case `DriverStore` dirs in Proton
    prefixes (ValveSoftware/Proton#10270), and the library path must be re-added
    after a reinstall.
  - Bind mount from `@games` (G2): systemd orders binds by target, not source,
    so a late `@games` mount binds the empty directory; the data also shows up
    under two paths.
  - Symlinked `steamapps`: Valve's Steam Linux Runtime known-issues doc warns
    that symlinks crossing directories break the container.
- Game saves inside Proton/Wine prefixes lose snapshot protection; a save
  backup (Ludusavi) is tracked separately.

## Outcomes & Retrospective

(pending)

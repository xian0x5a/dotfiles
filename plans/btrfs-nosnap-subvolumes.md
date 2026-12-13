---
status: done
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

Batch 2, home: `@downloads` -> `~/Downloads`, `@cache` -> `~/.cache`,
`@sandbox` -> `~/sandbox`. Desktop apps keep writing to `~/.cache`, so it runs
at the next boot from the one-shot `btrfs-batch2.service`, ordered before
`systemd-user-sessions.service` (greetd, gettys and the lingering user manager
all wait for it). The unit disables itself first, so a failed run rolls back
once and boot continues on the old directories. Each root keeps the old
mode/owner; fstab lines carry `x-gvfs-hide`. Cargo
`build.build-dir = ".cache/cargo/build/{workspace-path-hash}"` (rustup package,
`~/.cargo/config.toml`; relative to `~`); after the reboot, delete the old
`target/` dirs (niri 128G, codex-rs 16G). uv needs no change: 0.13 clones
(reflinks) by default, verified across subvolumes.

Batch 3, games: `@games` -> `~/Games`, `@steamapps` ->
`~/.local/share/Steam/steamapps`, run live with Steam, Faugus and Wine quit.
Ordering O2: run batch 3 now, set up the save backup (dotfiles issue #14)
before deleting the hidden originals. Test Steam, one Proton game and Faugus
after the reboot.

Script for batches 2 and 3:
`~/.agents/artifacts/outputs/dotfiles/2026-12-11/btrfs-nosnap-subvolumes/move-to-subvols.sh games|home`
(unit file `btrfs-batch2.service` next to it). It copies with
`cp -a --reflink=always`, so a failed reflink stops the run instead of
writing 1.4T, checks every copy against the original with
`rsync -aHAXn --delete`, and rolls back fstab and mounts on failure.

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
- [x] Reboot (2026-12-11 23:33): all nine mounts back from their subvolumes,
  `findmnt --verify` clean, no failed units, all 11 Docker containers up.
- [x] Batch 1 and 2 old contents removed (2026-12-12 00:04) by
  `cleanup-hidden-originals.sh` (same artifacts dir): each hidden original was
  emptied only after checking it is the directory under the live mount,
  unchanged since its copy started (ctime), free of nested subvolumes, and,
  for batch 1, without ACL/xattr differences from the copy (rsync). Docker:
  5.5M entries, 264 entries differ from the live side (expected churn), no
  attribute differences. `/etc/systemd/system/btrfs-batch2.service` removed.
- [x] Batch 3 run and verified (2026-12-11 22:51, 29 s): copy took 14 s with
  no change in free space (reflink), rsync compare clean, both mounted from
  their subvolumes with `755 xian:xian`. fstab backup:
  `/etc/fstab.bak-2026-12-11-225059`. Faugus was quit; Steam was not running.
- [x] Batch 2 unit installed and enabled; runs at the next boot. Cargo
  `build-dir` deployed (dotman `main:rustup.f_cargo_config_toml`), confirmed:
  intermediates land in `~/.cache/cargo/build/<hash>`.
- [x] Batch 2 ran at boot (23:33:45-23:34:37, 52 s): rsync compare clean,
  roots `755`/`700`/`755 xian:xian` as before, unit disabled itself. fstab
  backup: `/etc/fstab.bak-2026-12-11-233345`.
- [x] Steam library, one Proton game and Faugus tested by the user: no issues
- [x] Old `target/` dirs deleted with `cargo clean`: niri 142G, codex-rs 16.6G
- [x] Save backup (issue #14): Ludusavi package `linux/ludusavi`, daily user
  timer, backups on the external drive (D1). The folder is the per-host var
  `vars.ludusavi.backup_path` (here `/mnt/external/Backups/ludusavi`, in
  local.toml); package guards skip the package where it is empty.
  Catch-all entries copy every prefix's user profile and `user.reg`, because
  the manifest skips unrecognized games (review finding). Run on 2026-12-12:
  25 entries, 12G; restore preview reports all 18898 files `Same`. A failed
  run sends a desktop notification.
- [x] Batch 3 old contents removed (2026-12-12 17:17, after the save backup):
  `cleanup-hidden-originals.sh batch3` emptied `@home/xian/Games` (56279
  entries) and `@home/xian/.local/share/Steam/steamapps` (872776 entries);
  both passed the ctime gate, and the live mounts were untouched.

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
- After fstab gains lines and before `systemctl daemon-reload`,
  `findmnt --verify` reports one warning (systemd still uses the old fstab);
  it clears after the reload.
- Once `daemon-reload` has seen new fstab lines, systemd can mount them on
  its own when a later job pulls in `local-fs.target`, so the script mounts
  first and reloads after, and its rollback finds mounts by mount table.
- The batch 1 log rounds to whole seconds, and dockerd finished writing its
  shutdown state (two containers force-killed after 10 s) in the same second
  the copy began. The cleanup's ctime check flagged those 12 entries until it
  used the journal's `docker.socket` close time (20:12:20.518649).
- Deleting the hidden originals frees nothing at first and costs a few GB of
  metadata: hourly snapshots of `@`/`@home` still reference the same extents,
  and the space returns as those snapshots expire (about a week).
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
- Batch 2 runs at boot before user sessions instead of from a TTY: nothing
  writes to `~/.cache` then, and it rides the reboot the other batches need
  anyway (user choice B1).
- Game saves inside Proton/Wine prefixes lose snapshot protection; Ludusavi
  backs them up daily to the external drive instead (issue #14, option D1:
  always attached, no credentials; a NAS or cloud copy via rclone can be
  layered on later without changing it).

## Outcomes & Retrospective

Done on 2026-12-12. Docker, `/var/tmp`, coredumps, Postgres (prepared, `+C`),
games, the Steam library, Downloads, `~/.cache` and `~/sandbox` live in their
own top-level subvolumes, so snapper no longer snapshots them. All hidden
originals are emptied. Cargo's intermediate build output goes to `~/.cache`,
and game saves, which lost their snapshots, are backed up daily by Ludusavi
(issue #14). The Postgres `+C` check on `/var/lib/postgres/data` is still
pending until postgresql gets installed.

Space comes back only as the snapshots taken before the move expire (about a
week): they still hold the old copies. After that, deletes and game updates
inside the new subvolumes free space right away.

Lessons:

- `cp -a --reflink=always` plus an `rsync -n` compare made each move take
  seconds and leave proof that it was complete.
- Batch logs with whole-second times made the ctime gate flag Docker's own
  shutdown writes; log copy starts with sub-second precision.
- Mount new fstab entries with mount(8) before `daemon-reload`, or systemd
  may mount them first.
- Ludusavi's manifest silently skips games it does not know; the catch-all
  entries for whole prefix profiles were needed for real coverage.

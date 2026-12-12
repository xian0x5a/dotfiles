# Ludusavi

A systemd user timer runs `ludusavi backup` once a day and writes game saves to
`/mnt/external/ludusavi-backup`. A failed run sends a desktop notification.

The Steam library and `~/Games` sit on btrfs subvolumes that snapper does not
snapshot (`docs/btrfs-layout.md`), so the saves inside their Proton and Wine
prefixes have no other history. The backup folder is on the external drive so
the saves survive the main disk dying.

## What gets backed up

Ludusavi backs up only the save locations its manifest lists for games it
recognizes. That covers most Steam games, but it skips without warning
visual novels and small games it does not know. Two catch-all custom games
therefore copy every prefix's user profile:

- "Proton prefixes (catch-all)": `steamapps/compatdata/*/pfx`.
- "Wine prefixes (catch-all)": `~/Games/prefixes/*` (Faugus) and `~/Games/umu/*`.

For each prefix they take `user.reg` and the `AppData/{Local,LocalLow,Roaming}`,
`Documents` and `Saved Games` folders of `steamuser`. `user.reg` holds the
registry-based saves, which Ludusavi skips for Wine prefix roots.
`backup.filter.ignoredPaths` drops the `dxvk`, `SquirrelTemp` and `Temp` caches.
Files the manifest also knows get stored twice, once under the game's name
and once under the catch-all.

On top of that:

- Recognized games get their own entries: Steam (Proton prefixes, `userdata`,
  native Linux saves under `~`) and the Wine prefix roots above.
- Per-game Steam launch options come through the custom game "Steam launch
  options" (`userdata/*/config/localconfig.vdf`). Steam rewrites that file on
  every start, and restoring it brings back all of Steam's local settings, not
  only the launch options.
- Games with Steam Cloud are included: Steam Cloud is sync, so a broken or
  overwritten save gets uploaded like any other change.

Not covered:

- Saves that unrecognized games keep in their install folder under
  `steamapps/common`.
- Games installed on the external drive (`/mnt/external/Games`): saves kept in
  their game folder already share a disk with the backups.
- `~/.wine`, which stays on `@home` under snapper.
- The Lutris root is configured, but none of its current game entries resolve.
  Their prefixes now live under `~/Games/umu` and `~/Games/prefixes`, which the
  catch-alls cover.

## Retention and restore

Each game keeps 2 full backups with up to 6 differential backups each. A run
writes a new backup only for games whose saves changed.

```sh
ludusavi restore --preview            # compare backups with the live saves
ludusavi restore --force "<game>"     # restore the latest backup of one game
```

`ludusavi gui` also restores, and can pick an older backup. Restoring a
catch-all puts back every prefix at once. For one game, copy its files by hand
from `/mnt/external/ludusavi-backup/<catch-all>/backup-<time>/drive-0/`, which
mirrors the original paths as plain files. A differential backup holds only
the files changed since its full backup; take the rest from the full one.

The GUI rewrites `config.yaml` on every settings change, so the tracked copy
carries no comments.

---
name: faugus-game-install
description: Install a game into Faugus.
---

# Faugus game install

Library layout: each game lives in `/mnt/external/Games/<short name>/`, launchers and helpers in `/mnt/external/Games/tools/`, and Faugus entries in `~/.local/share/faugus-launcher/games.json`. A game counts as installed once it is extracted, scanned clean, has an entry, and has passed a logged test launch.

Leave **no residue**: each step cleans up what it creates. Backup copies are made only when the user asks (the user pays for the disk). The original archive in `~/Downloads` stays until the user decides.

## 1. Open the archive

`7z l` the archive first. "Enter password" on listing means the headers are encrypted, so the file list stays hidden until it is unlocked.

Password hunt, in order: tokens from the filename (uploader, site, model tag); the release site's convention (repack sites usually state one, e.g. `galgame.zone`, `www.ai2moe.org`, or the uploader's nickname); then a `google-search` for the title plus `解压密码`. Size tells a repack from a bare patch: a 1 MB translation patch against a 400 MB download means someone else repacked it with their own password. After about ten failed guesses, ask the user; the password usually sits beside the download link.

An archive that 7-Zip refuses as "not an archive" is a disguised netdisk release: switch to the `disguised-archives` skill.

Extract into a fresh `/mnt/external/Games/.extract-<id>/`, find the game root (the folder holding the exe), and move it to its final name. Trash the wrapper with its ad files (`*.url`, site-promo `.txt`).

Short name: one folder per game, titled as the release names it (the Chinese title for a Chinese-patched release, the Latin title otherwise), with version, platform and developer prefixes dropped (`Eden-Chapter5-pc` becomes `Eden`, `072 Project_NeetAndAngel` becomes `NeetAndAngel`). Edition words that are part of the title stay (`Vol.01`, `Perfect Edition`). Patches the user must apply by hand live as sibling folders inside the game folder.

Completion: the game root sits at `/mnt/external/Games/<short name>/` and the `.extract-<id>/` folder is gone.

## 2. Scan

Three tiers, each only for what the previous one left open. Only hashes leave the machine unless the user approves an upload.

**Hash lookup.** `sha256sum` every `.exe` and `.dll`, and open `https://www.virustotal.com/gui/file/<sha256>` through the `browser` skill; no login or API key is needed. The rendered page yields no usable text, so wait about 9 seconds after opening, then read the page's own `/ui/files/<sha256>` response (`thread.responses()`, `thread.response_body(key)`): its JSON carries `last_analysis_stats` and `last_analysis_results`. A hash VirusTotal has never seen shows "Item not found".

Verdict: 0 detections is clean. A lone minor engine with a generic adware or heuristic label is a false positive (VBA32 flags the stock Eroitto engine exe as `Presenoker` adware). Three or more engines, or any of Microsoft, Kaspersky, ESET or BitDefender, makes the file suspicious.

**Static analysis of unknown hashes.** Run capa on each file VirusTotal has not seen (about a minute per file):

```bash
uvx --from flare-capa capa -r ~/.agents/tools/capa-rules -s ~/.agents/tools/capa-sigs <file>
```

The PyPI build ships without rules and library signatures. If the two folders are missing, fetch the versions matching `capa --version`: the `mandiant/capa-rules` tag tarball, and the files under `sigs/` of `mandiant/capa` at the same tag.

Translation and mod hooks legitimately match runtime linking, Detours hooking, `allocate or change RWX memory`, `get geographical location` and even `parse credit card information` (all seen on the clean UIF `winmm.dll`). Red flags are capabilities under `communication/`, `persistence/` or `malware-family/`; any other rule under `host-interaction/process/inject/` (inject DLL, thread, APC or shellcode, process hollowing or replacement); `collection/` browser, keylog, password-manager, credential, screenshot, webcam or Steam-token rules; and process creation or `execute command` inside a proxy DLL.

**Upload, only with approval.** A red flag or a suspicious verdict stops the install: report the evidence and ask the user whether to upload that one file to VirusTotal through the browser.

Completion: every `.exe` and `.dll` is clean on VirusTotal or free of red flags under capa, or the user has decided on each suspicious file.

## 3. Add the Faugus entry

The Faugus main window (`faugus.launcher`) rewrites `games.json` from its in-memory list whenever the user adds or edits a game, so close it before editing: `pkill -f '[f]augus.launcher'` (the bracket keeps the pattern from matching your own shell). The tray (`faugus.tray_only`) only reads the file and keeps running.

Copy the closest existing entry (same runner and engine) with a short Python edit, and change `gameid`, `title`, `path`, `prefix`, `addapp_bat` (`faugus-<gameid>.bat` in the exe's folder), `icon`, `launch_arguments`, `playtime: 0` and `last_played: ""`.

Icon: Windows games usually embed it in the exe. Extract it the way Faugus does, then keep the largest frame:

```bash
icoextract "<exe>" <scratch>/icon.ico
magick identify <scratch>/icon.ico          # pick the index of the largest frame
magick "<scratch>/icon.ico[<index>]" -resize 256x256 ~/.local/share/faugus-launcher/icons/<gameid>.png
```

For a Ren'Py game, convert its own window icon PNG instead.

Prefix and runner: Windows games use runner `Default` and the shared prefix `~/Games/prefixes/default`. A dedicated prefix is only for games needing their own Wine setup, such as `alicesoft`. Ren'Py and other games shipping a `.sh` use runner `Linux-Native` with the `.sh` as path and `~/Games/prefixes/<gameid>` as prefix.

Launch arguments depend on what sits next to the exe:

| Game folder contains | `launch_arguments` | Why |
|---|---|---|
| `winmm.dll` + `uif_config.json` (UIF hook of Chinese AI patches) | `LC_CTYPE=zh_CN.UTF-8 WINEDLLOVERRIDES=winmm=n,b` | Wine prefers its builtin `winmm`, so the hook never loads without the override; UIF then aborts in `DllMain` when the ANSI code page cannot encode a Chinese folder name |
| Another proxy DLL, e.g. BepInEx `winhttp.dll` | `WINEDLLOVERRIDES="<dll>=n,b"` | Same builtin-first rule |
| An untranslated Japanese game | `LC_ALL=ja_JP.UTF-8 HOST_LC_ALL=ja_JP.UTF-8` | Shift-JIS text needs code page 932. Proton discards `LC_ALL` unless `HOST_LC_ALL` is also set. The folder path must then be ASCII or Japanese, because a Chinese-only character such as `亲` breaks file lookup under 932 |

Keep these per game; the global `envar.json` stays empty, so one game's fix cannot change another's behaviour.

Completion: the new entry parses, its `path` exists, and the main window is closed.

## 4. Test launch

Launch detached, so the runner survives to record playtime and tidy its log when the game exits:

```bash
setsid -f python3 -m faugus.runner --game <gameid> --logs
```

The game window opens on the user's screen. After about 40 seconds, read `~/.local/share/faugus-launcher/logs/<gameid>/`: `steam-*.log` while the game runs (renamed `proton.log` on exit), or `umu.log` for Linux-Native games. Wine writes paths there with a drive letter, escaped Unicode and uppercase DLL names, so search by DLL name:

`Effective WINEDLLOVERRIDES` and `Language:`: the launch arguments arrived.
`grep -i 'Loaded L.*\\<hook>\.dll'`: the line for the hook in the game folder must say `native`. A later `system32\...` line for the same DLL saying `builtin` is normal; the proxy forwards to the real library.
`err:module` or `failed to initialize`: a DLL aborted; the table in step 3 covers the known causes.

Check the game is alive with `pgrep -af '[<first letter>]<rest of exe name>'`. If it is, with no `err:module`, ask the user to confirm the title screen and the expected language.

Completion: the user has confirmed the game runs. Trash `logs/<gameid>/` once the game has exited.

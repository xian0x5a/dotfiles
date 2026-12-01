# Linux Firewall

`packages/linux/firewall` installs UFW and syncs its state files directly:

- `/etc/ufw/ufw.conf`: `ENABLED=yes`, so `ufw.service` loads the rules at boot.
- `/etc/ufw/user.rules`, `/etc/ufw/user6.rules`: the rule set, as written by the `ufw` CLI.

`/etc/default/ufw` stays stock (pacman reports it unmodified): its Arch defaults already give `DROP` incoming, `ACCEPT` outgoing, `DROP` forwarded. Sync it here only if a default must change. `sudo ufw default ...` and `IPV6=` edits land in that file, so `dotman pull` does not see them.

Because these are plain file targets, pushes also work in a chroot or offline root: the files land, `ufw.service` is enabled, and UFW starts on first boot.

## Policy

- Default `deny incoming`, `allow outgoing`.
- Private LAN (`192.168.0.0/16`, `10.0.0.0/8`), Tailscale/CGNAT (`100.64.0.0/10`), and IPv6 local-only ranges (`fe80::/10`, `fc00::/7`) are allowed **before** `limit 22/tcp`, so scripted LAN SSH is never rate-limited while non-LAN / global IPv6 SSH still gets brute-force throttling.
- Docker bridge subnets (`172.16.0.0/12`) may reach only host TCP `47990` (Caddy → `docker-host:47990` for the Sunshine Web UI), not every host port.
- Global IPv6 sources reach only rate-limited SSH.
- mDNS (`5353/udp`), ICMPv6/NDP, and DHCPv6 remain allowed by UFW's stock `before.rules` / `before6.rules`.

## Changing rules

Edit with the `ufw` CLI, then pull the regenerated files back:

```sh
sudo ufw insert 1 allow from 192.0.2.0/24 comment 'example'
sudo ufw status numbered
dotman pull main:linux/firewall
```

Rule order matters: UFW evaluates the first match, so keep LAN allows above `limit 22/tcp` (use `ufw insert N`).

On push, a change reloads the firewall on a live host. `scripts/reload_ufw.sh` first checks `user.rules` and `user6.rules` with `iptables-restore --test`, so a broken rule file fails the push instead of leaving `INPUT DROP` with no allow rules. It then runs `ufw-init force-reload` (stop + start), which reads the files without rewriting them and leaves built-in chains and Docker's `DOCKER-*` chains in place. A failed check leaves the running rules untouched but the broken file on disk: fix it and push again before rebooting.

## Note on Docker published ports

Docker's `DOCKER-FORWARD` / `PREROUTING` NAT rules bypass UFW's `INPUT` chain for container-published ports. Keep LAN-only container ports bound to IPv4 (`0.0.0.0` or `127.0.0.1`) with `"userland-proxy": false`.

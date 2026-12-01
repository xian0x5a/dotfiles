# Linux Network

`packages/linux/network` manages host-level NetworkManager, `systemd-resolved`, and kernel networking defaults.

## What it configures

- `/etc/NetworkManager/conf.d/wake-on-lan.conf`: enables Magic Packet Wake-on-LAN on Ethernet connections.
- `/etc/systemd/resolved.conf.d/10-network.conf` and the `systemd_resolved_active` probe target: enables `systemd-resolved` and symlinks `/etc/resolv.conf` to `/run/systemd/resolve/stub-resolv.conf` (which NetworkManager detects automatically without needing a forced `dns=systemd-resolved` drop-in), while disabling `MulticastDNS` and `LLMNR` so `packages/linux/avahi` owns `.local` and DNS-SD without UDP 5353 conflicts.
- `/etc/sysctl.d/99-network-tuning.conf`: enables FQ pacing with BBR congestion control (kernel auto-loads `sch_fq` and `tcp_bbr`) and raises socket buffer defaults/ceilings (`rmem_default`/`wmem_default` to 1 MiB, `rmem_max`/`wmem_max` and `tcp_wmem` max to 16 MiB) to prevent UDP buffer drops under QUIC (`cloudflared`, HTTP/3) and Sunshine streaming.

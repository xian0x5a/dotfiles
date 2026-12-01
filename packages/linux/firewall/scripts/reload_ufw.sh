#!/bin/sh
# Load the pushed /etc/ufw files into the running firewall.

set -eu

# Offline root (chroot): nothing is loaded; ufw.service reads the files at first boot.
[ -d /run/systemd/system ] || exit 0

# Validate first. When user*.rules fails to load, ufw-init still hooks the empty
# ufw-user-input chain and sets INPUT DROP, cutting every new SSH/LAN connection.
sudo iptables-restore --test --noflush /etc/ufw/user.rules
# ufw-init skips IPv6 when the kernel has it disabled.
[ ! -d /proc/sys/net/ipv6 ] || sudo ip6tables-restore --test --noflush /etc/ufw/user6.rules

# force-reload (stop + start) instead of `systemctl restart ufw.service`: after
# `ufw enable` the rules are loaded while ufw.service is inactive, and starting it
# then exits "Firewall already started" without reading the new files.
sudo /usr/lib/ufw/ufw-init force-reload

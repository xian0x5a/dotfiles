# Linux SSH Daemon Hardening

`packages/linux/sshd` manages `/etc/ssh/sshd_config.d/` drop-ins for Linux hosts:

- `20-force_publickey_auth.conf`: disables password authentication and requires public-key authentication.
- `30-disable-root-login.conf`: disables direct `root` SSH login (`sudo` after logging in as a normal user is unaffected).

The package depends on `ssh`, so `~/.ssh/authorized_keys` is in place before password login is turned off.

On live systemd hosts with `sshd.service` active, pushing changes validates config syntax with `sshd -t` before reloading `sshd`.

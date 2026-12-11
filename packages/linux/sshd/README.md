# Linux SSH Daemon Hardening

`packages/linux/sshd` manages `/etc/ssh/sshd_config.d/` drop-ins for Linux hosts:

- `20-force_publickey_auth.conf`: disables password authentication and requires public-key authentication.
- `30-disable-root-login.conf`: disables direct `root` SSH login (`sudo` after logging in as a normal user is unaffected).

`~/.ssh/authorized_keys` is per-host and not managed by dotfiles; add client keys with `ssh-copy-id`.
When pushing over SSH (`$SSH_CONNECTION` set) and `~/.ssh/authorized_keys` holds no public key, a push guard skips `20-force_publickey_auth.conf`:
`ssh-copy-id` needs a password login, so run it from the client first, then push again.

On live systemd hosts with `sshd.service` active, pushing changes validates config syntax with `sshd -t` before reloading `sshd`.

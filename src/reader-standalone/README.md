# AccessiMind Reader 1.1.1 · Standalone Linux preview

[Download the standalone Linux preview](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.1-preview). Download one package, `install.sh` and `SHA256SUMS` into the same directory.

[Türkçe](README.tr.md) · [Shortcuts](shortcuts.md) · [Usage](docs/usage-en.md) · [Build from source](BUILD.md)

Based on Linda, the Linux port of NVDA. Includes eSpeak NG and AccessiMind desktop navigation. Runs independently of AccessiMind OS, Windows and a system Nix installation. Personal add-ons and proprietary IBM voices are excluded.

Reader now recognizes Start, volume and Wi-Fi on the AccessiMind taskbar. The English Restart button no longer matches Start. Press Insert+Shift+Alt with P for the panel, T for the tray and M for menus. Dialog titles identify fallback lists.

Use an x86-64 Linux desktop with about 4 GiB available, D-Bus, AT-SPI, PulseAudio or PipeWire Pulse and preferably X11. Wayland shortcuts need the separate linda-keyd service. See the keyboard guide before enabling it.

Run `bash install.sh --dry-run` to verify the chosen package, then `bash install.sh` for native installation. DEB requires a zstd-aware dpkg. Keep signature checks enabled. This preview is unsigned.

Alternatively run `bash install.sh --portable` for per-user menu integration. The portable build requires Bash, coreutils, GNU tar, zstd, Python 3.8+ and bubblewrap with user namespaces or proot. To run without installing, extract the portable archive on a Linux filesystem and run `./start --doctor` followed by `./start`. Keep a way to restart your usual screen reader.

Only use one installation method. Before switching portable versions, remove the old menu integration with `python3 install.py --remove` in its installed directory. Versions 1.1.0 and 1.1.1 share ~/.config/accessimind-reader-preview. Use `./start -c "$HOME/reader-111-test"` for an isolated profile. Disable autostart and exit the reader before uninstalling.

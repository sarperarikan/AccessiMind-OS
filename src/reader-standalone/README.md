# AccessiMind Reader 1.1.4 · Standalone Linux preview

This is the source version. Follow the [build instructions](BUILD.md) first. Run installation commands in the output directory printed at the end of the build.

[Türkçe](README.tr.md) · [Shortcuts](shortcuts.md) · [Usage](docs/usage-en.md) · [Build from source](BUILD.md)

Based on Linda, the Linux port of NVDA. Includes eSpeak NG and AccessiMind desktop navigation. Runs independently of AccessiMind OS, Windows and a system Nix installation. Personal add-ons and proprietary IBM voices are excluded.

Reader now recognizes Start, volume and Wi-Fi on the AccessiMind taskbar. The English Restart button no longer matches Start. Press Insert+Shift+Alt with P for the panel, T for the tray and M for menus. Dialog titles identify fallback lists.

Use an x86-64 Linux desktop with about 4 GiB available, D-Bus, AT-SPI, PulseAudio or PipeWire Pulse and preferably X11. Wayland shortcuts need the separate linda-keyd service. See the keyboard guide before enabling it.

Run `bash install.sh --dry-run` to verify the chosen package, then `bash install.sh` for native installation. DEB requires a zstd-aware dpkg. Keep signature checks enabled. This preview is unsigned.

Alternatively run `bash install.sh --portable` for per-user menu integration. The portable build requires Bash, coreutils, GNU tar, zstd, Python 3.8+ and bubblewrap with user namespaces or proot. To run without installing, extract the portable archive on a Linux filesystem and run `./start --doctor` followed by `./start`. Keep a way to restart your usual screen reader.

Only use one installation method. Before switching portable versions, remove the old menu integration with `python3 install.py --remove` in its installed directory. Versions 1.1.0 and 1.1.4 share ~/.config/accessimind-reader-preview. Use `./start -c "$HOME/reader-111-test"` for an isolated profile. Disable autostart and exit the reader before uninstalling.

## Reader settings and object browsing

Press Insert+Shift+Alt+S or open the Reader menu with Insert+N and choose Preferences → Settings. Select a category with the arrow keys. Tab moves to its controls. Ctrl+L returns to categories. Apply saves and keeps the dialog open. OK saves and closes it. Escape cancels unapplied changes.

Press Insert+Alt+Space to browse objects in the active window. Move with the arrow keys. B finds a button, K a link, H a heading, E an edit field, X a checkbox, T a table and M a menu item. Hold Shift to search backwards. Enter or Space activates the current object. Press Escape before typing. This mode uses the application's accessibility tree. It skips protected items and exits on window changes. Insert+Space still controls document browse mode in supported applications.

Press Insert+N, release the keys, then press Enter twice to choose Preferences → Settings. Right arrow also opens the submenu. On MATE and GNOME, the Linux desktop category applies cursor blinking and animation settings to the desktop account. Only options supported by the desktop are shown.

## Speech dictionaries, punctuation and input gestures

Press Insert+N and open Preferences. Speech dictionaries offers default, voice-specific and temporary rules. Insert+Shift+Alt+D opens the default dictionary directly. Press Ctrl+N, enter a pattern and its pronunciation, press Enter, then Ctrl+S to apply the list. Temporary rules last for this session only.

Insert+Shift+Alt+Y opens punctuation and symbol pronunciation. Ctrl+F filters the list. Tab to the symbols and replacement field. Ctrl+N adds a symbol. Set its level and preservation rule, then press Ctrl+S to save.

Insert+Shift+Alt+I opens Input Gestures. Find a command with Ctrl+F and select it in the tree. Use Add to capture a gesture or Ctrl+M to type a shortcut such as NVDA+Control+F8. Choose OK to save.

## TouchWiz Access

Select TouchWiz Access in Tools or press Insert+Shift+Alt+W. Insert+Shift+Alt+T stays assigned to the notification area. Touch input starts off. It requires a readable multitouch pad in an active local Linux session. Native system gestures remain enabled. Use the keyboard if WSL does not expose raw contacts.

Hold Insert+Shift+Alt and use Down or Up to select a rotor type, Right or Left to move by type and Enter to activate. On a touchpad, rotate two fingers to select a type, swipe right or left with one finger to navigate and double-tap to activate. Swipe up or down to move between fields. Swipe horizontally with three fingers to switch windows. Double-tap with three fingers to copy and triple-tap to paste. A four-finger tap opens OpenDive when installed. Windows AI services, accounts and personal gesture profiles are not imported.

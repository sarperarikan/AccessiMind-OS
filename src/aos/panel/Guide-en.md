# AccessiMind OS 1.7.6 for Windows

This package requires x64 Windows on Intel or AMD hardware, virtualization, WSL 2, WSLg and at least 22 GB free at first Linux startup. 

## AccessiMind OS 1.7.6 · Notification center and keyboard shortcuts

On the Linux desktop, Super (Windows key) + T focuses the taskbar and Super+B focuses the notification area. Super+Esc opens Start and Super+N opens the notification center. Native ISO installations work independently of Windows.

Browse with the arrow keys. Press Enter to open, Shift+F10 for actions or Delete to dismiss. Tab to Focus mode or application preferences. Focus mode hides previews. Up to 100 notifications are kept for the session.

Airplane mode controls supported wireless devices on native Linux and may require authorization. On WSL it opens Windows settings.

## Automatic WSL checks

The installer offers to open AccessiMind OS on its final page. For portable use, open AccessiMindOS.exe. Use x64 Windows 10 build 19044 or later with hardware virtualization enabled.

The app checks WSL, WSLg and Virtual Machine Platform. Read the explanation and use Tab to reach Install, Update or Enable. You can open Wi-Fi settings here. Windows may request administrator permission. Choose Later to stay in the panel. Start Linux runs the check again.

If Windows requires a restart, save your work, restart Windows and reopen the app. No additional Linux distribution is installed by default. Back up your data before converting this app’s existing WSL 1 disk to WSL 2.

## Choose one mode

- Portable mode. Extract the entire Portable ZIP to a writable local folder. Run AccessiMindOS.exe in AccessiMind OS. After first launch, keep the folder in place. WSL registers the System disk path on this computer.
- Installed mode. Keep the Setup EXE and Portable ZIP together with their original names. Run Setup. It verifies the ZIP and installs for the current user. Open AccessiMind OS from Start.
- The two modes use separate Linux disks. Run one at a time. Uninstall keeps the Linux registration, System disk, settings and Shared files.

## Wizard and controls

After setup, the panel remembers your username, switching shortcuts, language, keyboard layout and accessibility choices. It does not store your password. Subsequent launches skip setup unless the settings are missing or invalid, or the entry shortcut is unavailable. To reopen setup, press Alt+M, expand Session and choose Run setup wizard again. Applying changes to an active session restarts Linux. Save your work first.

From Wi-Fi, open Windows settings, connect, return with Alt+Tab and refresh the status. You can continue offline. The reader is enabled by default. You can start Magnifier or open Color and contrast at sign-in.

Press Alt+M for the left menu. Use Up and Down to navigate, Right to expand, Left to collapse, Enter or Space to activate and Escape to close. F6 and Shift+F6 cycle between the menu, commands and status log. Default shortcuts are Alt+Shift+G for Linux and Windows+Shift+G for Windows.

## Support the project

The support link appears at desktop startup. Select Don’t show again to hide future reminders. The Support the project desktop shortcut remains available. Support is optional. The link opens in your browser only when you select it.
The Windows panel also offers this link under Help.

## Persistent preferences

Each copy uses Settings beside AccessiMindOS.exe. The installed edition normally uses %LOCALAPPDATA%\Programs\AccessiMind OS\Settings. Existing language, keyboard, username, shortcut, accessibility and desktop CPU preferences are migrated when read. Passwords are not saved in these files.

The support reminder is remembered per Linux account. Select the remember levels checkbox in the audio and microphone window and choose Apply to restore levels on startup. Levels can affect shared WSLg sessions. The microphone is never automatically unmuted.

Uninstall keeps Settings, System and Shared. Linux application data stays on the System disk. Windows manages Wi-Fi profiles, physical devices and global .wslconfig options. Optional folder sharing lasts for one session.

## Prepare to install alongside Windows

Press Alt+M, expand Hardware and audio and choose Prepare to install alongside Windows. Run `AccessiMindOS.exe --dual-boot` to bypass WSL or use the standalone `AccessiMind-DualBoot-SecureBoot.exe`.

Tab to the disk report and target size. 150 GiB is an example. Verify your backup and recovery media. If encrypted, confirm access to your recovery key. Never enter the key in this tool. Choose Review plan to return to the report. Do not proceed if the report says Stop. Choose Rescan to update the report. Press Escape to close. This planner leaves disks and boot records unchanged.

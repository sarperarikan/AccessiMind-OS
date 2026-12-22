# AccessiMind OS 1.4 user guide

## Boot from USB

This image supports 64-bit Intel and AMD computers. Run `Get-FileHash .\AccessiMind-OS-1.4-TTS-Personal-amd64.iso -Algorithm SHA256` in PowerShell and compare the result with the .sha256 file. Back up the USB drive and use a disk imaging utility to write the image. Choose the USB drive in your computer’s boot menu. This build does not support signed Secure Boot.

The boot menu has no speech. Press 4 within 10 seconds to enter the English menu. Press 1 to try the desktop, 2 for installation checks or 3 for safe graphics. The initial menu defaults to the Turkish live desktop.

## Live desktop and installation

Press Enter on Use now to start working. Tab moves to Start installation. You can reopen installation checks with Super+F9. Save your work to persistent storage before restarting.

Review the hardware and disk information. Choose Open installation wizard to continue. To keep Windows, back up first and use the same boot mode as Windows. Go back if the option to install alongside Windows is missing or you cannot verify the target disk. Erasing the disk destroys data.

## Accessibility

Press Super to open Start. Accessibility contains AccessiMind Reader, Magnifier and Color and contrast. Insert+N opens the reader menu. With Magnifier focused, use plus and minus for 2–12× zoom, F8 to move between top and bottom, and Escape to close. Color and contrast lets you adjust text, background and accent colors, font size and pointer size.

Use F6 to move between desktop areas. Press Super+R and run accessimind-language to choose a language for your next session.

## Startup speech

After the boot menu, Linux announces desktop or installation preparation when audio becomes available. Speech works offline. Boot continues if no sound device is available. Wireless headsets may not connect before login. To skip just the startup announcement for one boot, press E on the selected GRUB entry, append a space and accessimind.speech=0 to the linux line, then press Ctrl+X. The reader still starts normally.

## Support the project

The support link appears at desktop startup. Select Don’t show again to hide future reminders. The Support the project desktop shortcut remains available. Support is optional. The link opens in your browser only when you select it.
A live session without persistent storage resets the preference on reboot.

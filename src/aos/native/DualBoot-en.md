# AccessiMind OS dual boot preview

Keep this personal test image off production and unbacked disks. End-to-end installation beside physical Windows has not been verified. There is no automatic rollback, Windows resizing or boot repair.

## Starting with Secure Boot

Use only the new ISO with SecureBoot in its name. Keep Secure Boot unchanged and try the live USB first. Firmware must trust the Microsoft signature on Debian shim. Stop if the signature is rejected. Keep verification enabled and preserve existing keys.

Install alongside Windows checks kernel lockdown when Secure Boot is on and checks the integrity of signed files. The EFI partition requires at least 8 MiB free. An existing EFI/AccessiMindOS directory is preserved and blocks installation. General installation is outside this protected path. A new AccessiMind OS entry is created while preserving the Microsoft loader. Keep your BitLocker recovery key offline. This preview stops on encrypted Windows volumes.

## Windows readiness report

Launch AccessiMind-DualBoot-SecureBoot.exe. Tab through the target capacity (150 GiB initially) and the backup and recovery checks. Review plan or Rescan updates the read-only report. Stop if the report flags an issue. Space available inside C is distinct from unallocated disk space. The Windows target is advisory and is not transferred to the ISO.

## Live USB and installation checks

1. At the spoken menu press 1 for the desktop, 2 for installation checks, 4 for language, R to repeat or S for audio output.
2. Test sound, network, screen reader and keyboard first. Choose Install alongside Windows. General installation can erase Windows.
3. The dedicated path expects a single internal GPT drive, 64-bit UEFI, readable Secure Boot state, a verified Windows Boot Manager entry, FAT EFI, Microsoft reserved and unencrypted NTFS Windows partitions. Recovery partitions may follow Windows. Mounted partitions or ambiguous layouts stop the process.
4. The preview uses the entire eligible contiguous unallocated region immediately after Windows, at least 32 GiB. Confirm the disk, sector, capacity and EFI partition. Cancel if unsure. Final confirmation in Calamares appends a GPT entry, prepares Btrfs on the new partition and adds boot files to the existing EFI partition. Boot order may change. Failures do not roll back automatically.

## Installed system

After the Linux kernel starts and before login, a valid Windows entry enables spoken selection. Press 1 to continue Linux or 2 to request a one-time Windows boot and restart. Arrows and Enter also select. Linux is the default after 30 seconds. In /etc/accessimind-dual-boot.conf, language accepts auto, tr or en, default accepts linux or windows, timeout is 15 to 120 seconds and enabled accepts yes or no. The menu does not provide speech inside the firmware interface.

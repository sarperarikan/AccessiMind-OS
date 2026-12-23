# Secure Boot preview 2 build notes

The release uses a licensed 1.7.4 staging tree. Binary add-ons and IBM voice data are supplied separately to the build. Never point the release overlay at an installed system.

1. In an isolated Debian-compatible environment, create an empty directory with mktemp -d /var/tmp/am-public-sb.XXXXXXXX. Copy the live tree to iso, excluding live/filesystem.squashfs. Place the matching EFI image in boot/efi.img and unpack the matching SquashFS into root.
2. Provide the Debian packages listed in boot-media.sha256 in AOS_SIGNED_DEBS. The pinned kernel and signed loader hashes are checked before packing. Create GitHubRelease/secure-assets alongside the repository's parent build layout (four levels above src/aos/native).
3. Inspect the staged tree for credentials and licensing. The overlay and exclusions address known build-time artifacts and cannot replace a manual review. Run bash dual-pack.sh with the staging directory as its sole argument.
4. Exercise the image with test-voice-firmware.sh in sb mode. Test the staged loader separately with test-sb-installed.sh using the staged root and unpacked Debian boot dependencies. Both tests use disposable EFI variables.
5. Verify the final SHA-256 and per-part hashes. The root get-secureboot.py pins this specific artifact. A rebuild requires a new manifest.

The separate Windows tool is built by src/aos/panel/build-dualboot.ps1. No disk changes are made by that tool.

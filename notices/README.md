# Component sources and notices

AccessiMind OS is an independent Debian-based project. Component names and marks belong to their respective owners. Upstream maintainers do not endorse this build.

## 1.7.6 Notifications Preview

The Linux ISO and Windows packages include IBM ECI voice components and eleven add-on directories. The older 1.0 notice in this repository describes the original build. Consult the individual manifests and copyright files in the packages. The repository license does not grant redistribution rights to third-party components. The Nix source inventory is incomplete. Use matching files from the same build. Earlier 1.7.6 files have different checksums. Use the [release checksums](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/SHA256SUMS-1.7.6.txt).

## Secure Boot Preview 2

The older inventories below describe earlier builds. The 1.7.4 image includes IBM ECI and voice data plus eleven add-on directories. See /usr/share/doc/accessimind-os/addons.txt, the add-on manifests and /usr/share/doc/accessimind-efi in the ISO. Rights to distribute this preview were confirmed by the publisher. Do not assume permission to redistribute third-party components from the source repository license. The release overlay requires an authorized staged image and does not reconstruct proprietary files.

## Debian

The ISO package inventory is in [packages.tsv](packages.tsv). [debian-sources.tsv](debian-sources.tsv) lists source package names, versions, SHA-256, byte counts and upstream URLs. The Windows Linux image uses a subset, with [an earlier libzstd version](windows-zstd-sources.tsv). Consult the copyright files under /usr/share/doc in the image for individual terms.

Source file sets span the base Debian, Office and additional Debian source archives in the release. [additional-sources.tsv](additional-sources.tsv) lists the supplementary files. Source archive coverage was checked for Debian package versions. Proprietary firmware may be distributed in binary form by upstream.

## Reader and applications

- [Reader changes and upstream revisions](reader/PROVENANCE.txt), [GPL terms and exceptions](reader/copying.txt), [Nix runtime inventory](reader/paths). AccessiMind-Reader-Source.tar.gz corresponds to the modified reader source stored in the image as linda-source.tar.gz. The Nix runtime inventory is not itself a dependency source archive.
- [OpenDive license](OpenDive-LICENSE.txt) and [application source](../src/opendive-src).
- [AI menu](../src/aos/ai) and [Windows panel](../src/aos/panel). Personal add-ons and proprietary synthesizer files are excluded. The public Windows build uses the --public option and requires the separately prepared Linux image.

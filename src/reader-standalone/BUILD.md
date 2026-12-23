# Reader 1.1.4 build

Run from `src/reader-standalone` in the Git checkout. Download [the 1.1.4 source bundle](https://github.com/sarperarikan/AccessiMind-OS/releases/download/reader-v1.1.4-touchwiz-preview/AccessiMind-Reader-1.1.4-source.tar.gz) into this directory. Only extract the unchanged Linda core. The current modules, tests and build scripts come from Git.

```sh
set -eu
echo 'a381930a25b147e4e03e1e96e7125403f0bb2d4f4a6fff814303f8aad30fe703  AccessiMind-Reader-1.1.4-source.tar.gz' | sha256sum -c -
tar -xzf AccessiMind-Reader-1.1.4-source.tar.gz --strip-components=1 AccessiMind-Reader-1.1.4/source/accessimind-reader-1.0.0.tar.gz
sha256sum -c SHA256SUMS
sha256sum -c BUILD-SHA256SUMS
```

The 1.0.0 archive in source contains the pinned, modified Linda core including flake.lock. Version 1.1.4 installs the built-in TouchWiz service with core/integrate.py, adds modules from globalPlugins and uses the launcher and packaging files under build. The earlier DEB and the AccessiMind OS filesystem are not required.

Use a regular builder account on a Linux x86-64 filesystem with Nix flakes, Python 3, Bash, GNU tar and coreutils. Allow space for the Nix store and at least 20 GiB of working space. Use a new directory on the same filesystem as /var/tmp for hard links. Standard Nix uses / as its root. If your store is rooted elsewhere, set NIX_ROOT to match your Nix configuration. A fresh build needs network access to fetch dependencies.

```sh
set -eu
python3 -B -m unittest discover tests
work=$(mktemp -d /var/tmp/reader-build.XXXXXXXX)
bash build/prepare.sh "$work/tree"
tree=$work/tree/stage
bash build/portable.sh "$tree" "$work/packages/portable"
bash build/deb.sh "$tree" "$work/packages/deb"
bash build/formats.sh "$tree" "$work/packages"
cp install.sh "$work/"
(cd "$work" && find packages -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
echo "$work"
```

Portable output requires zstd. Debian needs dpkg-dev and apt-utils. RPM and Arch require rpm, createrepo_c, makepkg, pacman, bsdtar, fakeroot and zstd. Pass rpm or arch as the third argument to formats.sh to build one format at a time. To compare an already cached Nix build, export NIX_BUILD_FLAGS='--rebuild --offline' before running prepare.sh.

For isolated speech capture run `python3 tests/speech.py "$tree/opt/accessimind-reader-preview/start"` with Xvfb, xauth, D-Bus and bubblewrap. See licenses/PROVENANCE.txt. The runtime paths inventory does not include all corresponding third-party source files. Review those obligations before redistribution.

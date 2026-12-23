# The shared tree is already compiled and includes its Nix runtime.
%global debug_package %{nil}
%global __os_install_post %{nil}
%global _build_id_links none
%global _binary_payload w3T2.zstdio
Name: accessimind-reader-preview
Version: 1.1.4
Release: 1
Summary: AccessiMind Reader Preview screen reader for Linux desktops
License: GPL-2.0-or-later AND LicenseRef-Bundled-Components
URL: https://github.com/sarperarikan/AccessiMind-OS
ExclusiveArch: x86_64
AutoReqProv: no
Requires: /bin/bash
Requires: /usr/bin/python3
Requires: /usr/bin/bwrap
Requires: /usr/bin/dbus-run-session
Requires: at-spi2-core
Requires: coreutils
Suggests: proot

%description
Screen reader based on the Linda port of NVDA. Includes a private runtime
and eSpeak NG. A desktop session with AT-SPI and PulseAudio or PipeWire
Pulse is required. Consult the bundled notices for individual licenses.

%install
cp -a --no-preserve=ownership "$READER_STAGE/." "%{buildroot}/"
# Avoid claiming any distro-owned directories such as /usr/share.
find "%{buildroot}/usr" ! -type d -printf '/usr/%%P\n' > "$RPM_BUILD_DIR/usr.files"

%clean
# Nix store directories normally have mode 0555.
chmod -R u+w "%{buildroot}"

%files -f %{_builddir}/usr.files
%defattr(-,root,root,-)
/opt/accessimind-reader-preview

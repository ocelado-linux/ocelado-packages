#
# spec file for package openbnet
#
# OpenBattlenet: open-source launcher for Battle.net games (umu/Proton).
# Sources and vendored crates come from the _service (obs_scm + cargo_vendor).
#

Name:           openbnet
Version:        0.1.0
Release:        0
Summary:        Open-source launcher for Battle.net games
License:        GPL-3.0-or-later
URL:            https://github.com/GloriousEggroll/openbnet
Source0:        %{name}-%{version}.tar.xz
Source1:        vendor.tar.zst
BuildRequires:  cargo >= 1.92
BuildRequires:  cargo-packaging
BuildRequires:  pkgconfig
BuildRequires:  rust >= 1.92
BuildRequires:  zstd
BuildRequires:  pkgconfig(gtk4)
BuildRequires:  pkgconfig(libsoup-3.0)
BuildRequires:  pkgconfig(webkitgtk-6.0)
BuildRequires:  pkgconfig(wpe-platform-2.0)
BuildRequires:  pkgconfig(wpe-webkit-2.0)
BuildRequires:  pkgconfig(xkbcommon)
# the embedded umu-launcher zipapp runs with python3 when umu-run is missing
Requires:       python3
Recommends:     umu-launcher
ExclusiveArch:  x86_64

%description
OpenBattlenet (openbnet) installs, updates and launches Battle.net games on
Linux without the official client, running the Windows builds through
umu-launcher and Proton. Not affiliated with Blizzard Entertainment.

%prep
%autosetup -p1 -a1

%build
# openbnet-gamelogin is a Windows program (mingw cross build): left out
%{cargo_build} --workspace --exclude openbnet-gamelogin

%install
for b in openbattlenet openbnet-webview openbnet-webpane openbnet-voice; do
    install -D -m 0755 target/release/$b %{buildroot}%{_bindir}/$b
done
install -D -m 0644 crates/openbnet/assets/openbattlenet.desktop \
    %{buildroot}%{_datadir}/applications/openbattlenet.desktop
install -D -m 0644 crates/openbnet/assets/openbattlenet.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/openbattlenet.svg

%files
%license COPYING NOTICE
%doc README.md docs
%{_bindir}/openbattlenet
%{_bindir}/openbnet-webview
%{_bindir}/openbnet-webpane
%{_bindir}/openbnet-voice
%{_datadir}/applications/openbattlenet.desktop
%{_datadir}/icons/hicolor/scalable/apps/openbattlenet.svg

%changelog

#
# spec file for package irori
#
# Adapted for openSUSE from the upstream source-built spec at
# packaging/nobara-fedora/irori.spec (GPL-3.0-or-later).
#
# Irori resolves ~1200 crates including GPUI and several local
# [patch.crates-io] forks, so the build uses a locked `cargo vendor` archive
# (Source1); OBS build workers have no network. Both sources are produced by
# obs-prepare.sh when this package is synced to OBS.
#

%{!?_metainfodir:%global _metainfodir %{_datadir}/metainfo}
Name:           irori
Version:        1.6.8
Release:        0
Summary:        Every game you own, around one fire
License:        GPL-3.0-or-later
URL:            https://irori.app
Source0:        irori-%{version}.tar.gz
Source1:        irori-%{version}-vendor.tar.zst
BuildRequires:  /usr/bin/appstreamcli
BuildRequires:  cargo >= 1.95
BuildRequires:  desktop-file-utils
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  pkgconfig
BuildRequires:  rust >= 1.95
BuildRequires:  zstd
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(freetype2)
BuildRequires:  pkgconfig(gtk+-3.0)
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(webkit2gtk-4.1)
BuildRequires:  pkgconfig(xcb)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(xkbcommon-x11)
# dlopened or icon-theme dependencies that ELF scanning does not catch
Requires:       hicolor-icon-theme
Requires:       libvulkan.so.1()(64bit)
Requires:       libwayland-client.so.0()(64bit)
# WebKitGTK stays optional: Irori falls back to the system browser when
# irori-sign-in is missing. aria2 powers opt-in BitTorrent downloads.
Recommends:     %{name}-sign-in = %{version}-%{release}
Recommends:     aria2
Suggests:       %{name}-session = %{version}-%{release}
Suggests:       gamemode
Suggests:       mangohud
Suggests:       umu-launcher
Suggests:       wine
ExclusiveArch:  x86_64 aarch64

%description
Irori is a native, GPU-rendered game launcher written in Rust (GPUI). It
gathers Epic Games, GOG, Amazon Games, ZOOM Platform, itch.io, installed Steam
games, emulated games, and manually added titles into one library.

%package sign-in
Summary:        Irori's store sign-in window
Requires:       %{name} = %{version}-%{release}

%description sign-in
Optional WebKitGTK helper window that lets Irori show store sign-in pages
directly instead of opening them in the system browser.

%package session
Summary:        Standalone Wayland gaming session for Irori Big Picture
Requires:       %{name} = %{version}-%{release}
Requires:       (kwin6-wayland or sway or gamescope)

%description session
Optional Wayland display-manager session that launches Irori directly in Big
Picture mode without starting a full desktop environment.

%prep
%autosetup -n irori-%{version}
tar --zstd -xf %{SOURCE1}
# some vendored crates ship .rs files with +x bits, which makes rpm's shebang
# mangling read their #![...] attributes as broken shebangs
find vendor -type f -name '*.rs' -exec chmod a-x {} +

%build
export CARGO_HOME="$PWD/.cargo-home"
export CARGO_NET_OFFLINE=true
export CARGO_PROFILE_RELEASE_STRIP=false
export CARGO_PROFILE_RELEASE_DEBUG=line-tables-only
# upstream's release profile (fat LTO in one unit) needs more than the 16 GB of
# the OBS workers since 1.7: use the LTO settings of its "profiling" profile
export CARGO_PROFILE_RELEASE_LTO=thin
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
# rust-toolchain.toml pins a channel rustup would fetch; the distro toolchain
# is what this builds with
export RUSTUP_TOOLCHAIN=
cargo build --offline --locked --release -p irori -p irori-sign-in -p irori-session

%install
install -D -m 0755 target/release/irori %{buildroot}%{_bindir}/irori
install -D -m 0755 target/release/irori-sign-in %{buildroot}%{_bindir}/irori-sign-in
install -D -m 0755 target/release/irori-session %{buildroot}%{_bindir}/irori-session
install -D -m 0644 packaging/app.irori.Irori.desktop \
    %{buildroot}%{_datadir}/applications/app.irori.Irori.desktop
install -D -m 0644 packaging/session/irori-session.desktop \
    %{buildroot}%{_datadir}/wayland-sessions/irori-session.desktop
install -D -m 0644 packaging/app.irori.Irori.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/app.irori.Irori.svg
install -D -m 0644 packaging/app.irori.Irori-symbolic.svg \
    %{buildroot}%{_datadir}/icons/hicolor/symbolic/apps/app.irori.Irori-symbolic.svg
install -D -m 0644 packaging/linux/app.irori.Irori.metainfo.xml \
    %{buildroot}%{_metainfodir}/app.irori.Irori.metainfo.xml

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/app.irori.Irori.desktop
# the session file uses DesktopNames=, which desktop-file-validate rejects
# because it only checks application entries
test -f %{buildroot}%{_datadir}/wayland-sessions/irori-session.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/app.irori.Irori.metainfo.xml

%files
%license LICENSE
%doc README.md THIRD-PARTY-NOTICES.md
%{_bindir}/irori
%{_datadir}/applications/app.irori.Irori.desktop
%{_datadir}/icons/hicolor/scalable/apps/app.irori.Irori.svg
%{_datadir}/icons/hicolor/symbolic/apps/app.irori.Irori-symbolic.svg
%{_metainfodir}/app.irori.Irori.metainfo.xml

%files sign-in
%license LICENSE
%{_bindir}/irori-sign-in

%files session
%license LICENSE
%{_bindir}/irori-session
%dir %{_datadir}/wayland-sessions
%{_datadir}/wayland-sessions/irori-session.desktop

%changelog

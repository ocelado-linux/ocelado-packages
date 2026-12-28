#
# spec file for package deckifier (ogc-handheld)
#
# Sources: github.com/ocelado-linux/deckifier (fork of YugaLinux/deckifier
# with the Ocelado changes as commits; pinned in _service).
# Changes:
#  - no hard dependency on Steam Deck hardware support (jupiter-hw-support)
#  - autologin user is detected at runtime instead of hardcoded "deck"
#  - trup points to home:Luthenis:ogc-handheld
#  - SDDM instead of LightDM for Game Mode / Desktop Mode switching
#

%define TRUP_SOURCE %{_sysconfdir}/trup/source.conf
%define TRUP_NAME   ogc-handheld
%define BRANCH      stable
%define REPO        home:Luthenis:ogc-handheld
Name:           deckifier
Version:        0
Release:        0
Summary:        Missing bits for gamescope-session
License:        MIT
URL:            https://github.com/ocelado-linux/deckifier
Source0:        %{name}-%{version}.tar.xz
Source1:        gamescope-powerbuttond.conf
Source2:        powerbuttond-gamescope.conf
Source3:        gamescope-wait-network.conf
Source4:        ocelado-steam-autostart.desktop
Source5:        steam-desktop-autostart
BuildRequires:  polkit
# symlinks in /etc/skel point to steam.desktop: needed by the brp symlink check
BuildRequires:  steam
BuildRequires:  sudo
Requires:       deckifier-gamemode-core = %{version}
Requires:       gamescope-session-steam
Requires:       polkit
Requires:       steam
Requires:       steamos-powerbuttond
Requires:       sudo
Recommends:     (deckifier-session-kde or deckifier-session-gnome)
Conflicts:      gamescope-session-steam-generic
BuildArch:      noarch

%description
Missing bits for gamescope-session to run the Steam session
(Game Mode / Desktop switching, Steam updater integration, polkit rules).
Hardware-agnostic: Steam Deck specific support lives in separate packages.

%package -n deckifier-gamemode-core
Summary:        Game Mode / Desktop Mode switching for handhelds
Requires:       dbus-1
Requires:       polkit
Requires:       sddm-qt6
Requires:       sudo

%description -n deckifier-gamemode-core
What Game Mode needs whatever it runs, Steam (deckifier) or Irori
(deckifier-session-irori): session switching through the SDDM autologin,
"ocelado-gamemode" and handheld settings. Does not depend on Steam.

%package steamos-helpers
Summary:        SteamOS polkit helpers for handhelds other than the Steam Deck
Requires:       deckifier
Requires:       polkit
Requires:       systemd
# on the Steam Deck the same helpers come from jupiter-hw-support
Conflicts:      jupiter-hw-support

%description steamos-helpers
Root helpers that the Steam client calls by fixed path
(%{_bindir}/steamos-polkit-helpers/*): system update, update branch,
timezone, hostname, reboot, power off and display manager restart,
allowed through polkit for the active local session.

%package -n deckifier-session-irori
Summary:        Game Mode with the Irori launcher instead of Steam
Requires:       deckifier-gamemode-core = %{version}
Requires:       irori
Requires:       irori-session
Requires:       irori-sign-in
# volume and mute keys without Plasma running
Requires:       kf6-kded
Requires:       plasma6-pa
Requires:       procps

%description -n deckifier-session-irori
Makes Game Mode start Irori's Big Picture instead of Steam. Leaving Irori
goes to Desktop Mode. "ocelado-gamemode steam" goes back to Steam without
removing this package.

%prep
%autosetup -p1 -n %{name}-%{version}

%build

%install
cp -rv deckifier/usr %{buildroot}%{_prefix}
cp -rv deckifier/etc %{buildroot}%{_sysconfdir}
cp -rv deckifier-steamos-helpers/usr %{buildroot}/
cp -rv deckifier-session-irori/usr %{buildroot}/
mkdir -p %{buildroot}%{_sysconfdir}/sddm.conf.d
# power button in Game Mode: steamos-powerbuttond started with the session
install -D -m 0644 %{SOURCE1} %{buildroot}%{_prefix}/lib/systemd/user/gamescope-session-plus@.service.d/50-ogc-powerbuttond.conf
install -D -m 0644 %{SOURCE2} %{buildroot}%{_prefix}/lib/systemd/user/steamos-powerbuttond.service.d/50-ogc-gamescope.conf
install -D -m 0644 %{SOURCE3} %{buildroot}%{_prefix}/lib/systemd/user/gamescope-session-plus@.service.d/40-ocelado-wait-network.conf
# steam-browser registered Steam as the default web browser (http/https),
# so it showed up as "steam-browser" in the Plasma favorites: drop it
rm -f %{buildroot}%{_datadir}/applications/steam-browser.desktop
# fix /bin/env RPM dependencies
sed -i '1s|^#!/usr/bin/env xdg-open|#!/usr/bin/xdg-open|' %{buildroot}%{_datadir}/applications/*.desktop
# trup repository and branch
sed -i "s/^NAME=.*/NAME=%{TRUP_NAME}/" %{buildroot}%{TRUP_SOURCE}
sed -i "s/^REPO=.*/REPO=%{REPO}/" %{buildroot}%{TRUP_SOURCE}
sed -i "s/^BRANCH=.*/BRANCH=%{BRANCH}/" %{buildroot}%{TRUP_SOURCE}
sed -i "s/^OLD_REPO=.*/OLD_REPO=%{REPO}/" %{buildroot}%{TRUP_SOURCE}
sed -i "s/^OLD_BRANCH=.*/OLD_BRANCH=%{BRANCH}/" %{buildroot}%{TRUP_SOURCE}

# Steam starts in the background in Desktop Mode, like SteamOS
install -D -m 0644 %{SOURCE4} %{buildroot}%{_sysconfdir}/xdg/autostart/ocelado-steam-autostart.desktop
install -D -m 0755 %{SOURCE5} %{buildroot}%{_bindir}/steam-desktop-autostart

# Steam shortcut on the desktop (no extest needed: Plasma 6 handles Steam
# Input emulation on Wayland by itself)
mkdir -p %{buildroot}%{_sysconfdir}/skel/Desktop
# Steam autostart in Desktop Mode is system-wide now (deckifier-session-kde,
# /etc/xdg/autostart/steam-desktop-mode.desktop): drop the per-user link
rm -rf %{buildroot}%{_sysconfdir}/skel/.config
ln -sf %{_datadir}/applications/steam.desktop %{buildroot}%{_sysconfdir}/skel/Desktop/steam.desktop

%post -n deckifier-gamemode-core
%systemd_post bluetooth-workaround.service
%systemd_post steamos-startup.service

%preun -n deckifier-gamemode-core
%systemd_preun bluetooth-workaround.service
%systemd_preun steamos-startup.service

%postun -n deckifier-gamemode-core
%systemd_postun_with_restart bluetooth-workaround.service
%systemd_postun steamos-startup.service

%files -n deckifier-gamemode-core
%license LICENSE
%dir %{_sysconfdir}/dconf
%config(noreplace) %{_sysconfdir}/dconf/*
%config(noreplace) %{_sysconfdir}/xdg/gtk-3.0
%dir %{_sysconfdir}/ogc-handheld
%config(noreplace) %{_sysconfdir}/ogc-handheld/boot-session.conf
%ghost %config(noreplace) %{_sysconfdir}/ogc-handheld/game-mode.conf
%dir %{_sysconfdir}/sddm.conf.d
%ghost %config(noreplace) %{_sysconfdir}/sddm.conf.d/zz-steamos-autologin.conf
%dir %{_sysconfdir}/skel/Desktop
%{_sysconfdir}/skel/Desktop/org.valve.gamescope.desktop
%dir %{_prefix}/lib/systemd/journald.conf.d
%{_prefix}/lib/systemd/journald.conf.d/*
%{_unitdir}/bluetooth-workaround.service
%{_unitdir}/steamos-startup.service
%{_udevrulesdir}/30-steamdeck.rules
%{_udevrulesdir}/31-handheld-backlight.rules
%{_datadir}/polkit-1/rules.d/40-system-tweaks.rules
%{_datadir}/polkit-1/rules.d/50-network-management.rules
%{_datadir}/polkit-1/actions/org.ogchandheld.session-select.policy
%{_datadir}/applications/org.valve.gamescope.desktop
%{_datadir}/icons/valve
%{_datadir}/color
%{_bindir}/ocelado-gamemode
%{_bindir}/steamos-session-select
%{_bindir}/steamos-startup-gamescope
%dir %{_bindir}/steamos-polkit-helpers
%{_bindir}/steamos-polkit-helpers/steamos-set-autologin

%files
%license LICENSE
%dir %{_sysconfdir}/bluetooth
%config(noreplace) %{_sysconfdir}/bluetooth/*
%dir %{_sysconfdir}/trup
%config(noreplace) %{TRUP_SOURCE}
%config(noreplace) %{_sysconfdir}/sudoers.d/*
%dir %{_sysconfdir}/xdg/autostart
%config %{_sysconfdir}/xdg/autostart/ocelado-steam-autostart.desktop
%{_sysconfdir}/skel/Desktop/steam.desktop
%dir %{_prefix}/lib/systemd/logind.conf.d
%{_prefix}/lib/systemd/logind.conf.d/power_off.conf
%{_unitdir}/factory-reset.service
%dir %{_prefix}/lib/systemd/user/gamescope-session-plus@.service.d
%{_prefix}/lib/systemd/user/gamescope-session-plus@.service.d/*
%dir %{_prefix}/lib/systemd/user/steamos-powerbuttond.service.d
%{_prefix}/lib/systemd/user/steamos-powerbuttond.service.d/*
%{_datadir}/polkit-1/rules.d/41-steamvr.rules
%{_bindir}/factory-reset
%{_bindir}/steam-desktop-autostart
%{_bindir}/steam-vr-launcher
%{_bindir}/steamos-factory-reset-config
%{_bindir}/steamos-select-branch
%{_bindir}/steamos-update
%{_bindir}/trup
%{_bindir}/steamos-polkit-helpers/steamos-factory-reset

%files -n deckifier-session-irori
%license LICENSE
%{_bindir}/ocelado-irori-session
%dir %{_libexecdir}/ocelado
%{_libexecdir}/ocelado/irori-client
%dir %{_datadir}/wayland-sessions
%{_datadir}/wayland-sessions/ocelado-irori-session.desktop

%files steamos-helpers
%{_bindir}/steamos-polkit-helpers/steamos-update
%{_bindir}/steamos-polkit-helpers/steamos-select-branch
%{_bindir}/steamos-polkit-helpers/steamos-set-timezone
%{_bindir}/steamos-polkit-helpers/steamos-set-hostname
%{_bindir}/steamos-polkit-helpers/steamos-reboot-now
%{_bindir}/steamos-polkit-helpers/steamos-poweroff-now
%{_bindir}/steamos-polkit-helpers/steamos-restart-sddm
%{_datadir}/polkit-1/actions/org.ogchandheld.steamos-helpers.policy

%changelog

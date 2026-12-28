#
# spec file for package deckifier-session-kde (ogc-handheld)
#
# Built from the same deckifier sources (_multibuild flavor).
# One-shot Plasma session for Desktop Mode: switching back to Game Mode
# is restored on logout / reboot (SDDM autologin, see deckifier).
#

Name:           deckifier-session-kde
Version:        0
Release:        0
Summary:        KDE Plasma Desktop Mode session for deckifier
License:        MIT
URL:            https://github.com/ocelado-linux/deckifier
Source0:        deckifier-%{version}.tar.xz
# on-screen keyboard on by default (handhelds have no physical keyboard)
Source3:        kwinrc
Requires:       deckifier-gamemode-core
# on-screen keyboard for Desktop Mode (no physical keyboard on handhelds)
Requires:       plasma6-keyboard
Requires:       plasma6-workspace
Conflicts:      deckifier-session-gnome
# owned /etc/xdg/kwinrc before (dropped by ocelado-release)
Conflicts:      plasma6-branding-openSUSE
BuildArch:      noarch

%description
One-shot KDE Plasma (Wayland) session used by deckifier for Desktop Mode.

%prep
%autosetup -p1 -n deckifier-%{version}

%build

%install
cp -rv deckifier-session-kde/usr %{buildroot}%{_prefix}
cp -rv deckifier-session-kde/etc %{buildroot}%{_sysconfdir}
# Plasma on-screen keyboard enabled system-wide (users can turn it off in
# System Settings > Keyboard > Virtual Keyboard)
install -D -m 0644 %{SOURCE3} %{buildroot}%{_sysconfdir}/xdg/kwinrc

%posttrans
# old name of the autostart entry (kept by the immutable /etc on updates)
rm -f %{_sysconfdir}/xdg/autostart/steam-desktop-mode.desktop

%files
%dir %{_sysconfdir}/trup
%config(noreplace) %{_sysconfdir}/trup/session.conf
%{_bindir}/plasma-session-oneshot
%dir %{_sysconfdir}/xdg
%config %{_sysconfdir}/xdg/kwinrc
%dir %{_datadir}/wayland-sessions
%{_datadir}/wayland-sessions/plasmawayland-session-oneshot.desktop

%changelog

#
# spec file for package ocelado-irori-input
#
# Steam Deck controls without Steam: only installed by the "Steam Deck
# (Irori)" edition (ocelado-agama/ocelado_deck_irori.yaml). With Steam as Game Mode, Steam reads
# the Deck's controller itself and InputPlumber must leave it alone, which is
# what InputPlumber's own config does (auto_manage: false).
#

%define devconf 50-steam_deck.yaml

Name:           ocelado-irori-input
Version:        1.0
Release:        0
Summary:        InputPlumber manages the Steam Deck controls (Irori Game Mode)
License:        GPL-3.0-or-later
URL:            https://github.com/ocelado-linux/ocelado-packages
# the config is made from the one in this package, so OBS rebuilds it
# whenever Tumbleweed updates InputPlumber
BuildRequires:  inputplumber
Requires:       inputplumber
# InputPlumber hides the physical controller with setfacl
Requires:       acl
Requires(post): inputplumber
Requires(post): systemd
BuildArch:      noarch

%description
Makes InputPlumber manage the controller of the Steam Deck, so it works in
Irori's Game Mode, where Steam is not running to read it. Has no effect on
other devices: the configuration only matches the Steam Deck (LCD and OLED).

%prep

%build
rpm -q inputplumber
src=%{_datadir}/inputplumber/devices/%{devconf}
# stop the build if upstream changes the file in a way this does not expect
test "$(grep -cE '^  auto_manage: false$' "$src")" -eq 1
{
    echo "# Ocelado Linux (ocelado-irori-input): copy of $src"
    echo "# with auto_manage enabled, for Game Mode without Steam."
    sed 's/^  auto_manage: false$/  auto_manage: true/' "$src"
} > %{devconf}
grep -qE '^  auto_manage: true$' %{devconf}
diff "$src" %{devconf} || :

%install
install -D -m 0644 %{devconf} %{buildroot}%{_sysconfdir}/inputplumber/devices.d/%{devconf}

%post
# not started by udev on the Deck (it is not in InputPlumber's autostart hwdb)
if [ "$1" -eq 1 ]; then
    systemctl enable inputplumber.service >/dev/null 2>&1 || :
fi

%files
%dir %{_sysconfdir}/inputplumber
%dir %{_sysconfdir}/inputplumber/devices.d
%config %{_sysconfdir}/inputplumber/devices.d/%{devconf}

%changelog

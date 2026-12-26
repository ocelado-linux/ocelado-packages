#
# spec file for package plymouth-theme-ocelado
#
# Boot splash of Ocelado Linux, made from the Ocelado logo.
#

Name:           plymouth-theme-ocelado
Version:        1.0
Release:        0
Summary:        Ocelado Linux boot splash
License:        GPL-3.0-or-later
URL:            https://ocelado-linux.github.io
Source0:        ocelado-assets.tar.xz
Source1:        ocelado.script
# draws the images of Source0 from the logo (not used in the build)
Source2:        make-assets.py
BuildArch:      noarch
Requires:       plymouth
Requires:       plymouth-plugin-script
# text of the disk password prompt
Requires:       plymouth-plugin-label
Requires(post): plymouth
Requires(posttrans): plymouth
BuildRequires:  suse-module-tools
%{?regenerate_initrd_requires}

%description
Boot splash of Ocelado Linux: the lizard of the logo draws itself, a ring
turns while the system starts and the eye lights up when it is ready.

Two themes: "ocelado" (default) and "ocelado-line", with the name, the ring
and "Powered by openSUSE" in one line.

%prep
%setup -q -c

%build
for t in ocelado:0 ocelado-line:1; do
    n=${t%%:*}
    sed "s/@INLINE@/${t##*:}/" %{SOURCE1} > $n.script
    cat > $n.plymouth <<EOF
[Plymouth Theme]
Name=$n
Description=Ocelado Linux
ModuleName=script

[script]
ImageDir=%{_datadir}/plymouth/themes/ocelado
ScriptFile=%{_datadir}/plymouth/themes/$n/$n.script
EOF
done

%install
d=%{buildroot}%{_datadir}/plymouth/themes
for n in ocelado ocelado-line; do
    install -D -m 0644 -t $d/$n $n.plymouth $n.script
done
for s in 800 1080 1440; do
    install -D -m 0644 -t $d/ocelado/$s $s/*.png
done

%post
%{?regenerate_initrd_post}
# default theme on the first installation only: later updates respect
# whatever the user has chosen
if [ "$1" = 1 ]; then
    mkdir -p %{_localstatedir}/lib/rpm-state/ocelado
    touch %{_localstatedir}/lib/rpm-state/ocelado/plymouth-theme
fi

%posttrans
if [ -e %{_localstatedir}/lib/rpm-state/ocelado/plymouth-theme ]; then
    rm -f %{_localstatedir}/lib/rpm-state/ocelado/plymouth-theme
    plymouth-set-default-theme ocelado || :
fi
%{?regenerate_initrd_posttrans}

%files
%dir %{_datadir}/plymouth
%dir %{_datadir}/plymouth/themes
%{_datadir}/plymouth/themes/ocelado
%{_datadir}/plymouth/themes/ocelado-line

%changelog

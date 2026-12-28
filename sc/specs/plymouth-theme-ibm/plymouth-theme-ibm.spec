#
# spec file for package plymouth-theme-ibm
#
# "ibm" boot splash from adi1090x/plymouth-themes (pack_3/ibm), the
# first Plymouth theme of Ocelado Linux.
#

Name:           plymouth-theme-ibm
Version:        0+git20230822.2
Release:        0
Summary:        IBM-style animated Plymouth boot splash
License:        GPL-3.0-only
URL:            https://github.com/adi1090x/plymouth-themes
# pack_3/ibm of the repository above (+ its LICENSE)
Source0:        ibm.tar.xz
BuildArch:      noarch
Requires:       plymouth
# the theme is a Plymouth script
Requires:       plymouth-plugin-script
Requires(post): plymouth
# %%regenerate_initrd_* macros
BuildRequires:  suse-module-tools
%{?regenerate_initrd_requires}

%description
Animated boot splash (rotating squares) by Aditya Shakya (adi1090x).
Set as the default Plymouth theme when installed.

%prep
%setup -q -n ibm

%build

%install
mkdir -p %{buildroot}%{_datadir}/plymouth/themes/ibm
install -m 0644 ibm.plymouth ibm.script *.png %{buildroot}%{_datadir}/plymouth/themes/ibm/

%post
# default theme on the first installation only: updates respect the choice of
# the user (the default of Ocelado is now plymouth-theme-ocelado). Before any
# %%posttrans, so whichever package builds the initrd finds it already set.
if [ "$1" = 1 ]; then
    plymouth-set-default-theme ibm || :
fi
%{?regenerate_initrd_post}

%posttrans
%{?regenerate_initrd_posttrans}

%files
%license LICENSE
%dir %{_datadir}/plymouth
%dir %{_datadir}/plymouth/themes
%{_datadir}/plymouth/themes/ibm

%changelog

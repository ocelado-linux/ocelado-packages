#
# spec file for package umu-launcher (Ocelado Linux)
#
# Upstream sources, unmodified. The source tarball and the vendored crates
# (umu_delta, for delta updates of Proton) are made by obs-prepare.sh.
#

# plain "python3" flavour only: this is an application, not a library
%define pythons python3

Name:           umu-launcher
Version:        1.4.4
Release:        0
Summary:        Unified launcher for Windows games on Linux, using Proton
License:        GPL-3.0-only
Group:          Amusements/Games/Other
URL:            https://github.com/Open-Wine-Components/umu-launcher
Source0:        umu-launcher-%{version}.tar.gz
Source1:        umu-launcher-%{version}-vendor.tar.zst
BuildRequires:  cargo >= 1.85
BuildRequires:  make
BuildRequires:  python-rpm-macros
BuildRequires:  python3-build
BuildRequires:  python3-devel >= 3.10
BuildRequires:  python3-hatchling
BuildRequires:  python3-installer
BuildRequires:  rust >= 1.85
BuildRequires:  scdoc
BuildRequires:  zstd
# imported in %%check
BuildRequires:  python3-cbor2
BuildRequires:  python3-python-xlib
BuildRequires:  python3-pyzstd
BuildRequires:  python3-urllib3 >= 2
BuildRequires:  python3-xxhash
Requires:       python3 >= 3.10
Requires:       python3-python-xlib >= 0.33
Requires:       python3-urllib3 >= 2
# cbor2: upstream's metadata says < 6 (written before 6 existed), Tumbleweed
# has 6.x. Tested with 6.2: unit tests pass and the signatures of the real
# UMU-Latest and GE-Latest patches verify.
# delta updates of Proton. Optional upstream, but required here: they are
# small, and umu breaks when only one of cbor2 and xxhash is there
Requires:       python3-cbor2 >= 5.4.6
Requires:       python3-pyzstd >= 0.16.2
Requires:       python3-xxhash >= 3.2.0
# progress window while Proton and the runtime are downloaded
Recommends:     zenity
ExclusiveArch:  x86_64

%description
umu runs Windows games outside of Steam with Proton, inside the same Steam
Linux Runtime container that Steam uses. Launchers such as Faugus, Heroic,
Lutris or OpenBattlenet call it as umu-run.

%prep
%autosetup -a1

%build
export RUSTFLAGS="%{?build_rustflags}"
./configure.sh --prefix=%{_prefix} --use-system-pyzstd --use-system-urllib
%make_build PYTHON_INTERPRETER=%{_bindir}/python3

%install
export RUSTFLAGS="%{?build_rustflags}"
%make_install PYTHON_INTERPRETER=%{_bindir}/python3 PYTHONDIR=%{python3_sitelib}

%check
export PYTHONPATH=%{buildroot}%{python3_sitelib} PYTHONDONTWRITEBYTECODE=1
# -P: not the source tree, which has no umu_delta
python3 -P -c 'import umu.umu_run, umu.umu_bspatch, umu.umu_delta, cbor2'
HOME=$(mktemp -d) %{buildroot}%{_bindir}/umu-run --version | grep -F '%{version}'

%files
%license LICENSE
%doc README.md
%{_bindir}/umu-run
%{python3_sitelib}/umu
%{python3_sitelib}/umu_launcher-%{version}.dist-info
%{_mandir}/man1/umu.1%{?ext_man}
%{_mandir}/man5/umu.5%{?ext_man}

%changelog

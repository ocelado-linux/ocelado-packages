#
# spec file for package cargo-xwin (Ocelado Linux)
#
# Upstream sources, unmodified. The source tarball and the vendored crates
# are made by obs-prepare.sh. Microsoft's CRT and Windows SDK are not in this
# package: cargo-xwin downloads them from Microsoft on first use, under
# Microsoft's license (https://go.microsoft.com/fwlink/?LinkId=2086102).
#

Name:           cargo-xwin
Version:        0.25.0
Release:        0
Summary:        Cross compile Cargo projects to the Windows MSVC target
License:        MIT
Group:          Development/Languages/Rust
URL:            https://github.com/rust-cross/cargo-xwin
Source0:        cargo-xwin-%{version}.tar.gz
Source1:        cargo-xwin-%{version}-vendor.tar.zst
BuildRequires:  cargo >= 1.89
BuildRequires:  cargo-packaging
BuildRequires:  rust >= 1.89
BuildRequires:  zstd
BuildRequires:  pkgconfig(liblzma)
# by name: pkgconfig(openssl) is also provided by LibreSSL
BuildRequires:  libopenssl-devel
# called at run time: clang(-cl), lld-link, llvm-ar and friends
Requires:       clang
Requires:       lld
Requires:       llvm
# the Rust standard library for *-pc-windows-msvc only comes through rustup,
# openSUSE's rust package has no Windows targets. rustup and that package
# conflict: only one of them can be installed
Requires:       rustup
# crates that build C/C++ with CMake
Recommends:     cmake
Recommends:     ninja
# cargo xwin run / test
Suggests:       wine
ExclusiveArch:  x86_64

%description
cargo-xwin builds Rust projects for Windows (MSVC ABI) from Linux, with
clang and lld instead of Visual Studio.

On first use it downloads the Microsoft CRT and Windows SDK from Microsoft.
By using it you accept their license:
https://go.microsoft.com/fwlink/?LinkId=2086102

%prep
%autosetup -a1

%build
# upstream's options for distributions: system OpenSSL and liblzma instead of
# bundled copies
%{cargo_build} --no-default-features --features native-tls

%install
install -D -m 0755 target/release/cargo-xwin %{buildroot}%{_bindir}/cargo-xwin

%check
%{buildroot}%{_bindir}/cargo-xwin --version | grep -F '%{version}'
%{cargo_test} --no-default-features --features native-tls

%files
%license LICENSE
%doc README.md
%{_bindir}/cargo-xwin

%changelog

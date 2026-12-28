#
# spec file for package kernel-tkg (Ocelado Linux desktop kernels)
#
# linux-tkg (github.com/Frogging-Family/linux-tkg) for openSUSE Tumbleweed.
# Sources are prepared by the Ocelado GitHub workflow (OBS builds have no
# network, linux-tkg needs it): it runs `install.sh config` with the
# openSUSE Tumbleweed kernel-default config as base and uploads here
#   - linux-tkg-<version>.tar.xz   patched kernel tree (BORE + tkg patches)
#   - config-v2 / config-v3        final .config for each CPU level
#
# Flavors (_multibuild): v2 -> kernel-tkgv2 (-march=x86-64-v2)
#                        v3 -> kernel-tkgv3 (-march=x86-64-v3, AVX2)
#
#
# Secure Boot: this package is the UNSIGNED build, kernel-%%{flavor}-unsigned
# (vmlinuz + modules under /usr/src/ocelado-kernel-unsigned, never installed
# on users' systems, not published). The ocelado-packages workflow
# sign-kernels.yml signs it with the Ocelado kernel signing key and the
# package kernel-tkg-signed attaches those signatures to the very same
# binaries and ships the real kernel-<flavor> package.
# The kernel trusts ocelado-kernel-signing.crt for modules (builtin keyring).

# --- updated by the workflow ------------------------------------------
%define tkgrel     2
%define tkgcommit  6227ce308da8
Version:        7.3.1
# ------------------------------------------------------------------------

# unsigned intermediate build, never published: no rpmlint (see the rpmlintrc)
#!BuildIgnore: rpmlint-mini rpmlint-strict rpmlint

%define build_flavor @BUILD_FLAVOR@%{nil}
%if "%{build_flavor}" == ""
# no flavor: the plain package name only lists the v2/v3 builds
ExclusiveArch:  do_not_build
%define build_flavor v3
%endif

%define flavor     tkg%{build_flavor}
%define krel       %{version}-%{tkgrel}
%define kfull      %{krel}-%{flavor}
%define moddir     /usr/lib/modules/%{kfull}
%define ubase      /usr/src/ocelado-kernel-unsigned/%{kfull}

Name:           kernel-%{flavor}-unsigned
Release:        0
Summary:        linux-tkg kernel (BORE) for Ocelado Linux, x86-64-%{build_flavor}
License:        GPL-2.0-only
URL:            https://github.com/Frogging-Family/linux-tkg
Source0:        linux-tkg-%{version}.tar.xz
Source1:        config-v2
Source2:        config-v3
Source9:        ocelado-kernel-signing.crt
%if "@BUILD_FLAVOR@" != ""
ExclusiveArch:  x86_64
%endif

BuildRequires:  bc
BuildRequires:  bison
BuildRequires:  dwarves
BuildRequires:  flex
BuildRequires:  gcc
BuildRequires:  hostname
BuildRequires:  kmod
BuildRequires:  libdw-devel
BuildRequires:  libelf-devel
BuildRequires:  openssl
BuildRequires:  openssl-devel
BuildRequires:  perl
BuildRequires:  python3-base
BuildRequires:  rsync
BuildRequires:  xz
BuildRequires:  zstd

# binaries only: the -signed package ships the kernel
%global debug_package %{nil}
%define _build_id_links none

%description
UNSIGNED build, input of kernel-tkg-signed; do not install.
Linux kernel built with linux-tkg (BORE CPU scheduler, Zen/Glitched
desktop tweaks, 1000 Hz timer) on top of the openSUSE Tumbleweed
kernel-default configuration, optimized for x86-64-%{build_flavor} CPUs.
tkg commit: %{tkgcommit}

%prep
%setup -q -n linux-tkg-%{version}

%build
# linux-tkg sets the CPU level in the top Makefile (KBUILD_CFLAGS/CPPFLAGS
# -march=..., KBUILD_RUSTFLAGS -Ctarget-cpu=...). The uploaded tree is the
# x86-64-v3 one: switch it to this flavor's level and check the result.
sed -i -E 's/(-march=|-Ctarget-cpu=)x86-64-v[0-9]+/\1x86-64-%{build_flavor}/g' Makefile
grep -nE -- '(-march=|-Ctarget-cpu=)x86-64-' Makefile
if ! grep -q -- "-march=x86-64-%{build_flavor}" Makefile; then
    echo "ERROR: -march=x86-64-%{build_flavor} not set in Makefile" >&2
    exit 1
fi
if grep -E -- '(-march=|-Ctarget-cpu=)x86-64-v[0-9]+' Makefile | grep -qv -- "x86-64-%{build_flavor}"; then
    echo "ERROR: Makefile still has another x86-64 level" >&2
    exit 1
fi

# The uploaded tree comes from "install.sh config" and keeps its generated
# files (include/config/kernel.release = 7.x.y-1-default from the Tumbleweed
# config). Kernel >= 6.3 reads kernelrelease from that file, so clean first.
# Drop any localversion* files too: they would be appended to the release.
make mrproper
rm -f localversion*

cp %{_sourcedir}/config-%{build_flavor} .config

# Out-of-tree build settings (same as kernel-ogc)
# Ocelado: Bosch BMI260 IMU (AOKZOE/OneXPlayer/GPD gyro, ACPI BMI0160);
# not enabled in the Tumbleweed config. Needs bmi260-init-data.fw
# (kernel-firmware)
./scripts/config --module BMI270 --module BMI270_I2C

./scripts/config --set-str LOCALVERSION "-%{tkgrel}-%{flavor}"
./scripts/config --disable LOCALVERSION_AUTO
./scripts/config --set-str SYSTEM_TRUSTED_KEYS ""
./scripts/config --set-str SYSTEM_REVOCATION_KEYS ""
./scripts/config --set-str MODULE_SIG_KEY "certs/signing_key.pem"
# Secure Boot: trust the OBS project certificate for modules. Modules are
# not signed by the kernel build (no private key here): pesign-obs-integration
# signs vmlinuz and the modules with the project key after the build.
./scripts/config --disable MODULE_SIG_ALL --disable MODULE_SIG_FORCE
# Install the modules uncompressed: OBS signs *.ko and then compresses
# them (BRP_PESIGN_COMPRESS_MODULE). Compressed at install time they
# were never signed.
./scripts/config --disable MODULE_COMPRESS_ALL
cp %{SOURCE9} certs/ocelado-signing.pem
./scripts/config --set-str MODULE_SIG_KEY "certs/ocelado-signing.pem"

# BTF (/sys/kernel/btf/vmlinux): needed to attach BPF LSM programs, which
# Easy Anti-Cheat Linux v2 does ("requires the BPF LSM" without it).
# Needs debug info at build time; modules are installed stripped
# (INSTALL_MOD_STRIP keeps the .BTF section).
./scripts/config --disable DEBUG_INFO_NONE --enable DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT \
                 --disable DEBUG_INFO_REDUCED --disable DEBUG_INFO_SPLIT \
                 --enable DEBUG_INFO_BTF --enable DEBUG_INFO_BTF_MODULES \
                 --enable BPF_LSM

make olddefconfig
for opt in DEBUG_INFO_BTF BPF_LSM; do
    if ! grep -q "^CONFIG_$opt=y" .config; then
        echo "ERROR: CONFIG_$opt is not enabled" >&2
        exit 1
    fi
done

KR=$(make -s kernelrelease)
if [ "$KR" != "%{kfull}" ]; then
    echo "ERROR: kernelrelease=$KR, expected %{kfull}" >&2
    exit 1
fi

export KBUILD_BUILD_HOST=obs
export KBUILD_BUILD_USER=ocelado
make %{?_smp_mflags} bzImage modules

%install
mkdir -p %{buildroot}%{ubase}%{moddir}
make INSTALL_MOD_PATH=%{buildroot}%{ubase}/usr INSTALL_MOD_STRIP=1 \
     DEPMOD=/bin/true modules_install
install -m 0644 "$(make -s image_name)" %{buildroot}%{ubase}%{moddir}/vmlinuz
install -m 0644 System.map %{buildroot}%{ubase}%{moddir}/System.map
install -m 0644 .config    %{buildroot}%{ubase}%{moddir}/config
: > %{buildroot}%{ubase}%{moddir}/sysctl.conf
rm -f %{buildroot}%{ubase}%{moddir}/build %{buildroot}%{ubase}%{moddir}/source

%files
%dir /usr/src/ocelado-kernel-unsigned
%{ubase}

%changelog

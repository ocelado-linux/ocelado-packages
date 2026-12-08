#
# spec file for package kernel-ogc
#
# Kernel del Open Gaming Collective (github.com/OpenGamingCollective/linux)
# empaquetado para openSUSE Tumbleweed.
#
# Config: base = config de kernel-default de Tumbleweed
#         + config/ogc.config.set / ogc.config.unset de OGC kernel-packages
#
# Flavors (_multibuild), as kernel-tkg:
#   v2 -> kernel-ogcv2 (-march=x86-64-v2)
#   v3 -> kernel-ogcv3 (-march=x86-64-v3, AVX2): handhelds, most PCs
#
#
# Secure Boot: this package is the UNSIGNED build, kernel-%%{flavor}-unsigned
# (vmlinuz + modules under /usr/src/ocelado-kernel-unsigned, never installed
# on users' systems, not published). The ocelado-packages workflow
# sign-kernels.yml signs it with the Ocelado kernel signing key and the
# package kernel-ogc-signed attaches those signatures to the very same
# binaries and ships the real kernel-<flavor> package.
# The kernel trusts ocelado-kernel-signing.crt for modules (builtin keyring).

# --- Cambiar SOLO estas dos lineas al subir de release OGC -------------
%define ogcrev  3
Version:        7.2.14
# ------------------------------------------------------------------------

# unsigned intermediate build, never published: no rpmlint (see the rpmlintrc)
#!BuildIgnore: rpmlint-mini rpmlint-strict rpmlint

%define build_flavor @BUILD_FLAVOR@%{nil}
%if "%{build_flavor}" == ""
# no flavor: the plain package name only lists the v2/v3 builds
ExclusiveArch:  do_not_build
%define build_flavor v3
%endif

%define flavor   ogc%{build_flavor}
%define krel     %{version}-%{ogcrev}
%define kfull    %{krel}-%{flavor}
%define moddir   /usr/lib/modules/%{kfull}
%define ubase    /usr/src/ocelado-kernel-unsigned/%{kfull}

Name:           kernel-%{flavor}-unsigned
Release:        0
Summary:        Open Gaming Collective kernel for handheld/gaming PCs, x86-64-%{build_flavor}
License:        GPL-2.0-only
URL:            https://github.com/OpenGamingCollective/linux
Source0:        linux-%{version}-ogc%{ogcrev}.tar.gz
Source1:        ogc.config.set
Source2:        ogc.config.unset
Source9:        ocelado-kernel-signing.crt
%if "@BUILD_FLAVOR@" != ""
ExclusiveArch:  x86_64
%endif

# Para sacar la config base de Tumbleweed
BuildRequires:  kernel-default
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
UNSIGNED build, input of kernel-ogc-signed; do not install.
Linux kernel from the Open Gaming Collective (OGC), with gaming and
handheld hardware support patches (Bazzite, ChimeraOS, Nobara, PikaOS...).
Built on top of the openSUSE Tumbleweed kernel-default configuration,
optimized for x86-64-%{build_flavor} CPUs.

%prep
%setup -q -n linux-%{version}-ogc%{ogcrev}

%build
# 1. Config base: la de kernel-default instalado en el buildroot
BASECFG=$(ls -1 /usr/lib/modules/*-default/config 2>/dev/null | sort -V | tail -n1)
if [ -z "$BASECFG" ]; then
    echo "ERROR: no encuentro la config de kernel-default" >&2
    exit 1
fi
echo "Config base: $BASECFG"
cp "$BASECFG" .config

# 2. Capa OGC: =valor -> set ; nombre suelto -> disable
./scripts/kconfig/merge_config.sh -m .config %{SOURCE1}
grep -E '^CONFIG_[A-Za-z0-9_]+$' %{SOURCE2} | while read -r opt; do
    ./scripts/config --disable "${opt#CONFIG_}"
done

# Ocelado: Bosch BMI260 IMU (AOKZOE/OneXPlayer/GPD gyro, ACPI BMI0160);
# not enabled in the Tumbleweed config. Needs bmi260-init-data.fw
# (kernel-firmware)
./scripts/config --module BMI270 --module BMI270_I2C

# 3. Ajustes para compilar fuera del arbol de SUSE
./scripts/config --set-str LOCALVERSION "-%{ogcrev}-%{flavor}"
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

# Comprobacion: la version tiene que coincidir con la ruta de modulos
KR=$(make -s kernelrelease)
if [ "$KR" != "%{kfull}" ]; then
    echo "ERROR: kernelrelease=$KR, esperado %{kfull}" >&2
    exit 1
fi

export KBUILD_BUILD_HOST=obs
export KBUILD_BUILD_USER=ogc-handheld
# CPU level of this flavor: the kernel builds with -march=x86-64; KCFLAGS
# is added after it, so this -march wins (KRUSTFLAGS: same for Rust code)
make %{?_smp_mflags} bzImage modules \
     KCFLAGS="-march=x86-64-%{build_flavor}" \
     KRUSTFLAGS="-Ctarget-cpu=x86-64-%{build_flavor}"
if ! grep -q -- "-march=x86-64-%{build_flavor}" init/.main.o.cmd; then
    echo "ERROR: init/main.o was not built with -march=x86-64-%{build_flavor}" >&2
    exit 1
fi

%install
mkdir -p %{buildroot}%{ubase}%{moddir}

make INSTALL_MOD_PATH=%{buildroot}%{ubase}/usr INSTALL_MOD_STRIP=1 \
     DEPMOD=/bin/true modules_install

install -m 0644 "$(make -s image_name)" %{buildroot}%{ubase}%{moddir}/vmlinuz
install -m 0644 System.map %{buildroot}%{ubase}%{moddir}/System.map
install -m 0644 .config    %{buildroot}%{ubase}%{moddir}/config

# sysctl.conf: el que trae kernel-default, o vacio
SYSCTL=$(ls -1 /usr/lib/modules/*-default/sysctl.conf 2>/dev/null | tail -n1)
if [ -n "$SYSCTL" ]; then
    install -m 0644 "$SYSCTL" %{buildroot}%{ubase}%{moddir}/sysctl.conf
else
    : > %{buildroot}%{ubase}%{moddir}/sysctl.conf
fi

# Enlaces build/source no se empaquetan (no hay -devel todavia)
rm -f %{buildroot}%{ubase}%{moddir}/build %{buildroot}%{ubase}%{moddir}/source

%files
%dir /usr/src/ocelado-kernel-unsigned
%{ubase}

%changelog

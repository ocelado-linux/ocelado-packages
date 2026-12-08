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
# Secure Boot: OBS signs vmlinuz and the modules with the project
# certificate after the build (pesign-obs-integration):
# needssslcertforbuild

# --- Cambiar SOLO estas dos lineas al subir de release OGC -------------
%define ogcrev  3
Version:        7.2.14
# ------------------------------------------------------------------------

%define build_flavor @BUILD_FLAVOR@%{nil}
%if "%{build_flavor}" == ""
ExclusiveArch:  do_not_build
%define build_flavor v3
%endif

%define flavor   ogc%{build_flavor}
%define krel     %{version}-%{ogcrev}
%define kfull    %{krel}-%{flavor}
%define moddir   /usr/lib/modules/%{kfull}
%define scriptlets /usr/lib/module-init-tools/kernel-scriptlets

Name:           kernel-%{flavor}
Release:        0
Summary:        Open Gaming Collective kernel for handheld/gaming PCs, x86-64-%{build_flavor}
License:        GPL-2.0-only
URL:            https://github.com/OpenGamingCollective/linux
Source0:        linux-%{version}-ogc%{ogcrev}.tar.gz
Source1:        ogc.config.set
Source2:        ogc.config.unset
ExclusiveArch:  x86_64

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
BuildRequires:  pesign-obs-integration
BuildRequires:  python3-base
BuildRequires:  rsync
BuildRequires:  xz
BuildRequires:  zstd

Requires(pre):  suse-kernel-rpm-scriptlets
Requires(post): suse-kernel-rpm-scriptlets
Requires(preun): suse-kernel-rpm-scriptlets
Requires(postun): suse-kernel-rpm-scriptlets
Requires(posttrans): suse-kernel-rpm-scriptlets
Requires(post): dracut
Requires(post): kmod
Recommends:     kernel-firmware-all

# Permite tener varias versiones instaladas a la vez (fallback si una falla)
# Ocelado: NOT multiversion(kernel). The module path only carries the kernel
# version (e.g. 7.2.14-3-ogc), so an OBS rebuild of the same version would
# install the same files next to the old package and conflict. Updates
# replace the package; older kernels stay available in previous snapshots.
Provides:       kernel-base = %{version}
Provides:       kernel-ogc = %{version}-%{release}
%if "%{build_flavor}" == "v3"
# replaces the single kernel-ogc of older Ocelado releases (handhelds and
# most PCs are v3; ocelado-kernel-select swaps it for v2 on older CPUs)
Obsoletes:      kernel-ogc < %{version}-%{release}
%endif

%description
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
if [ -s %{_sourcedir}/_projectcert.crt ]; then
    cp %{_sourcedir}/_projectcert.crt certs/ocelado-signing.pem
    ./scripts/config --set-str MODULE_SIG_KEY "certs/ocelado-signing.pem"
fi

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
# signed by OBS after the build with the project key (see %build)
export BRP_PESIGN_FILES="%{moddir}/vmlinuz *.ko"
export BRP_PESIGN_COMPRESS_MODULE="zstd"
mkdir -p %{buildroot}%{moddir}

make INSTALL_MOD_PATH=%{buildroot}/usr INSTALL_MOD_STRIP=1 \
     DEPMOD=/bin/true modules_install

install -m 0644 "$(make -s image_name)" %{buildroot}%{moddir}/vmlinuz
install -m 0644 System.map %{buildroot}%{moddir}/System.map
install -m 0644 .config    %{buildroot}%{moddir}/config

# sysctl.conf: el que trae kernel-default, o vacio
SYSCTL=$(ls -1 /usr/lib/modules/*-default/sysctl.conf 2>/dev/null | tail -n1)
if [ -n "$SYSCTL" ]; then
    install -m 0644 "$SYSCTL" %{buildroot}%{moddir}/sysctl.conf
else
    : > %{buildroot}%{moddir}/sysctl.conf
fi

# Enlaces build/source no se empaquetan (no hay -devel todavia)
rm -f %{buildroot}%{moddir}/build %{buildroot}%{moddir}/source

%define scriptlet_args --name %{name} --version %{version} --release %{release} --kernelrelease %{krel} --flavor %{flavor} --variant "" --image vmlinuz

%pre
%{scriptlets}/rpm-pre %{scriptlet_args} "$@"

%post
%{scriptlets}/rpm-post %{scriptlet_args} "$@"

%preun
%{scriptlets}/rpm-preun %{scriptlet_args} "$@"

%postun
%{scriptlets}/rpm-postun %{scriptlet_args} "$@"

%posttrans
%{scriptlets}/rpm-posttrans %{scriptlet_args} "$@"

%files
%dir %{moddir}
%{moddir}/vmlinuz
%{moddir}/System.map
%{moddir}/config
%{moddir}/sysctl.conf
%{moddir}/kernel
%{moddir}/modules.*

%changelog

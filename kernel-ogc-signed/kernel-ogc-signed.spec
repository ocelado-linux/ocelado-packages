#
# spec file for package kernel-ogc-signed (Ocelado Linux)
#
# Ships the real kernel-ogcv2 / kernel-ogcv3 packages: the binaries of
# kernel-ogcvN-unsigned (package kernel-ogc, never published) with the Ocelado
# kernel signatures attached. The signatures are made outside OBS, by the
# ocelado-packages workflow sign-kernels.yml (Ocelado kernel signing key,
# issued by the "Ocelado Linux Secure Boot CA"), which also writes the lines
# below: they pin the exact unsigned build the signatures belong to.
#   vmlinuz   Authenticode signature, checked by shim against the CA (MOK)
#   modules   appended PKCS#7 signatures, checked by the kernel against
#             ocelado-kernel-signing.crt (built in by kernel-ogc)

# --- written by sign-kernels.yml ----------------------------------------
Version:        0
%define kver_signed       0
%define krel_signed       0-0
%define unsigned_evr_v2   0-0
%define unsigned_evr_v3   0-0
# ------------------------------------------------------------------------

%define build_flavor @BUILD_FLAVOR@%{nil}
%if "%{build_flavor}" == ""
# no flavor: the plain package name only lists the v2/v3 builds
ExclusiveArch:  do_not_build
%define build_flavor v3
%endif

%define flavor       ogc%{build_flavor}
%define kfull        %{krel_signed}-%{flavor}
%define moddir       /usr/lib/modules/%{kfull}
%define ubase        /usr/src/ocelado-kernel-unsigned/%{kfull}
%if "%{build_flavor}" == "v2"
%define unsigned_evr %{unsigned_evr_v2}
%else
%define unsigned_evr %{unsigned_evr_v3}
%endif
%define scriptlets   /usr/lib/module-init-tools/kernel-scriptlets

Name:           kernel-%{flavor}
Release:        0
Summary:        Open Gaming Collective kernel for handheld/gaming PCs, x86-64-%{build_flavor}
License:        GPL-2.0-only
URL:            https://github.com/OpenGamingCollective/linux
Source0:        signatures-%{build_flavor}.tar.zst
Source9:        ocelado-kernel-signing.crt
%if "@BUILD_FLAVOR@" != ""
ExclusiveArch:  x86_64
%endif

BuildRequires:  kernel-%{flavor}-unsigned = %{unsigned_evr}
BuildRequires:  sbsigntools
BuildRequires:  zstd

Requires(pre):  suse-kernel-rpm-scriptlets
Requires(post): suse-kernel-rpm-scriptlets
Requires(preun): suse-kernel-rpm-scriptlets
Requires(postun): suse-kernel-rpm-scriptlets
Requires(posttrans): suse-kernel-rpm-scriptlets
Requires(post): dracut
Requires(post): kmod
Recommends:     kernel-firmware-all

# Ocelado: NOT multiversion(kernel). The module path only carries the kernel
# version (e.g. 7.2.14-3-ogcv3), so a rebuild of the same version would
# install the same files next to the old package and conflict. Updates
# replace the package; older kernels stay available in previous snapshots.
# RPM version = kernel version + "." + release of the kernel tree (7.3.8.3),
# so every new tree is an update.
Provides:       kernel-base = %{kver_signed}
Provides:       kernel-ogc = %{version}-%{release}
%if "%{build_flavor}" == "v3"
# replaces the single kernel-ogc of older Ocelado releases (handhelds and
# most PCs are v3; ocelado-kernel-select swaps it for v2 on older CPUs)
Obsoletes:      kernel-ogc < %{version}-%{release}
%endif

%global debug_package %{nil}
%define _build_id_links none

%description
Linux kernel from the Open Gaming Collective (OGC), with gaming and
handheld hardware support patches (Bazzite, ChimeraOS, Nobara, PikaOS...).
Built on top of the openSUSE Tumbleweed kernel-default configuration,
optimized for x86-64-%{build_flavor} CPUs.
Signed for Secure Boot with the Ocelado Linux kernel signing key.

%prep
%setup -q -c -T
mkdir sig
zstd -dc %{SOURCE0} | tar -C sig -xf -

%build
# the signatures must belong to the unsigned build installed here
m() { awk -v k="$1" '$1 == k { print $2 }' sig/manifest; }
have="$(rpm -q --qf '%%{NAME} %%{VERSION}-%%{RELEASE}' kernel-%{flavor}-unsigned)"
if [ "$(m kfull)" != "%{kfull}" ] || [ "$(m name) $(m evr)" != "$have" ]; then
    echo "ERROR: signatures are for $(m name) $(m evr) ($(m kfull))," >&2
    echo "       build root has $have (%{kfull})" >&2
    exit 1
fi
echo "Signatures: $(grep '^signer ' sig/manifest)"

%install
mkdir -p %{buildroot}
cp -a %{ubase}/usr %{buildroot}/
cd %{buildroot}%{moddir}
# same bytes that were signed
grep -E '^[0-9a-f]{64}  ' %{_builddir}/%{name}-%{version}/sig/manifest | sha256sum -c --quiet
nmod=$(find kernel -name '*.ko' | wc -l)
[ "$nmod" -gt 0 ]
[ "$nmod" = "$(grep -cE '^[0-9a-f]{64}  kernel/' %{_builddir}/%{name}-%{version}/sig/manifest)" ]

# kernel: attach the Authenticode signature and check it
sbattach --attach %{_builddir}/%{name}-%{version}/sig/vmlinuz.p7 vmlinuz
sbverify --cert %{SOURCE9} vmlinuz

# modules: append the signature, then compress (as Tumbleweed does)
# (module paths have no blanks)
find kernel -name '*.ko' | while read -r ko; do
    cat "%{_builddir}/%{name}-%{version}/sig/modules/$ko.sig" >> "$ko"
done
nsigned=$(find kernel -name '*.ko' -print0 | xargs -0 tail -c 28 -q | grep -c 'Module signature appended' || true)
if [ "$nsigned" != "$nmod" ]; then
    echo "ERROR: $nsigned of $nmod modules signed" >&2
    exit 1
fi
find kernel -name '*.ko' -print0 | xargs -0 -P "$(nproc)" -n 64 zstd -q --rm -T1

%define scriptlet_args --name %{name} --version %{kver_signed} --release %{release} --kernelrelease %{krel_signed} --flavor %{flavor} --variant "" --image vmlinuz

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

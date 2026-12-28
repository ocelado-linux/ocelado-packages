zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1; zypper -n in --no-recommends rpm-build createrepo_c >/tmp/i 2>&1; echo "deps $?"
mkdir -p /root/s; cd /root/s
d() { printf 'Name: %s\nVersion: %s\nRelease: 0\nSummary: t\nLicense: MIT\nBuildArch: noarch\n%%description\nt\n%%install\nmkdir -p %%{buildroot}/usr/share/%s; echo %s > %%{buildroot}/usr/share/%s/v\n%%files\n/usr/share/%s\n' $1 $2 $1 $2 $1 $1 > $1.spec; rpmbuild -bb --define "_rpmdir $3" $1.spec >/tmp/b 2>&1 || tail /tmp/b; }
d odummy 1 /w/www/r1; d opick 1 /w/www/r1; d odummy 2 /w/www/r2
cat > ot.spec <<'S'
Name: ot-base
Version: 1
Release: 0
Summary: t
License: MIT
BuildArch: noarch
%description
t
%install
install -D -m755 /w/ocelado-update %{buildroot}/usr/bin/ocelado-update
install -D -m644 /w/50-ocelado-update.conf %{buildroot}/usr/lib/systemd/system/transactional-update.service.d/50-ocelado-update.conf
install -D -m644 /w/50-ocelado-sysext.conf %{buildroot}/usr/lib/systemd/system/transactional-update.service.d/50-ocelado-sysext.conf
install -D -m644 /w/50-ocelado-reboot.conf %{buildroot}/usr/etc/transactional-update.conf.d/50-ocelado-reboot.conf
%files
/usr/bin/ocelado-update
/usr/lib/systemd/system/transactional-update.service.d
/usr/etc/transactional-update.conf.d
S
rpmbuild -bb --define "_rpmdir /w/www/r1" ot.spec >/tmp/b 2>&1 || tail /tmp/b
for r in r1 r2; do createrepo_c -q /w/www/$r; done; find /w/www -name '*.rpm'

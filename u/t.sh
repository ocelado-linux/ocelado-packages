Z="zypper -n"; $Z -q --gpg-auto-import-keys ref >/dev/null 2>&1
$Z in --no-recommends rpm-build suse-module-tools plymouth plymouth-scripts plymouth-plugin-script plymouth-plugin-label plymouth-dracut dracut xz >/tmp/i 2>&1; echo "deps $?"
b() { T=/tmp/$1; mkdir -p $T/SOURCES; cp /w/ocelado* /w/make* /w/ibm/*.xz $T/SOURCES/; rpmbuild --define "_topdir $T" -bb $2 >/tmp/b 2>&1 || tail /tmp/b; }
b old /w/ibmold/p.spec; b new /w/ibm/plymouth-theme-ibm.spec; b oce /w/plymouth-theme-ocelado.spec
s() { echo "$1 -> rc $? default: $(plymouth-set-default-theme)"; }
I="$Z in --no-recommends --allow-unsigned-rpm"
$I /tmp/old/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "old ibm"
$I /tmp/new/RPMS/noarch/*.rpm /tmp/oce/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "upgrade ibm + new ocelado"; grep -iE "initrd|dracut|scriptlet|error" /tmp/i
plymouth-set-default-theme ocelado-line; $I -f /tmp/oce/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "reinstall, user chose line"
sed 's/^Version:.*/Version: 1.1/' /w/plymouth-theme-ocelado.spec >/tmp/n.spec; b oc2 /tmp/n.spec; $I /tmp/oc2/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "update 1.1, user chose line"
rpm -q plymouth-theme-ibm plymouth-theme-ocelado

Z="zypper -n"; $Z -q --gpg-auto-import-keys ref >/dev/null 2>&1
$Z in --no-recommends rpm-build suse-module-tools kernel-default plymouth plymouth-scripts plymouth-plugin-script plymouth-plugin-label plymouth-dracut dracut xz >/tmp/i 2>&1; echo "deps $?"
b() { T=/tmp/$1; mkdir -p $T/SOURCES; cp /w/ocelado* /w/make* /w/ibm/*.xz $T/SOURCES/; rpmbuild --define "_topdir $T" -bb $2 >/tmp/b 2>&1 || tail /tmp/b; }
b old /w/ibmold/p.spec; b new /w/ibm/plymouth-theme-ibm.spec; b o101 /w/ibmold/oce101.spec; b o102 /w/plymouth-theme-ocelado.spec
ls /tmp/*/RPMS/noarch
rpm --eval '%{regenerate_initrd_post}' ; rpm --eval '%{regenerate_initrd_posttrans}'
grep -v '^$' /usr/lib/module-init-tools/regenerate-initrd-posttrans | cat -A | sed 's/\^I/  /g; s/\$$//' | sed -n '/^dir=/,/^exit/p'
KV=$(ls /usr/lib/modules | head -1); ls -la /boot | head -20
export HOSTONLY=no; echo 'hostonly=no' >/etc/dracut.conf.d/x.conf
s() { tail -12 /tmp/i | cut -c1-160; I=$(ls /boot/initrd-* 2>/dev/null| head -1); echo "### $1: default=$(plymouth-set-default-theme) initrd=$(lsinitrd $I 2>/dev/null | grep -oE 'plymouth/themes/(ibm|ocelado)' | sort -u | tr '\n' ' ') $(stat -c %y $I)"; }
I="$Z in --no-recommends --allow-unsigned-rpm"
$I /tmp/old/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "old ibm"
$I /tmp/new/RPMS/noarch/*.rpm /tmp/o101/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "PUBLISHED: ibm + ocelado 1.0.1"; grep -iE "dracut\[I\]: (Exec|\*\*\* Creating image)|posttrans" /tmp/i | cut -c1-150
$I /tmp/o102/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "then 1.0.2"
$Z rm plymouth-theme-ocelado plymouth-theme-ibm >/dev/null 2>&1; rm -f /etc/plymouth/plymouthd.conf
$I /tmp/old/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "old ibm again"
$I /tmp/new/RPMS/noarch/*.rpm /tmp/o102/RPMS/noarch/*.rpm >/tmp/i 2>&1; s "ibm + ocelado 1.0.2"

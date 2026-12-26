Z="zypper -n"; $Z -q --gpg-auto-import-keys ref >/dev/null 2>&1
zypper -q se plymouth | cut -c1-110
$Z in --no-recommends rpm-build suse-module-tools plymouth plymouth-scripts plymouth-plugin-script plymouth-plugin-label plymouth-dracut dracut xorg-x11-server-Xvfb ImageMagick procps google-noto-sans-fonts gawk xz >/tmp/i 2>&1; echo "deps rc $?"; tail -3 /tmp/i
for p in plymouth-x11-renderer; do $Z in --no-recommends $p > /tmp/i 2>&1; echo "$p rc $?"; done
T=/tmp/top; mkdir -p $T/SOURCES; cp /w/ocelado* /w/make* $T/SOURCES/
rpmbuild --define "_topdir $T" -bb /w/*.spec > /tmp/b 2>&1; r=$?; echo "=== build rc $r"; [ $r = 0 ] || tail -30 /tmp/b
$Z in --no-recommends --allow-unsigned-rpm $T/RPMS/noarch/*.rpm > /tmp/i 2>&1; echo "install rc $?"; grep -iE "problem|provid|fail" /tmp/i; echo "default: $(plymouth-set-default-theme)"
echo "=== initrd contents"; F=$(find /usr/lib* -name 'plymouth-populate-initrd*' | head -1); echo $F; mkdir -p /tmp/ird; (cd /tmp; plymouth-set-default-theme ocelado-line; INITRDDIR=/tmp/ird bash $F -t /tmp/ird 2>&1 | tail -3); find /tmp/ird -path '*themes*' | grep -vE "intro-|spin" | head -20; du -sh /tmp/ird/usr/share/plymouth/themes; find /tmp/ird -name '*label*' -o -name '*.ttf' | head
plymouth-set-default-theme ocelado
shot() { # theme size mode name
  plymouth-set-default-theme $1; Xvfb :9 -screen 0 $2x24 >/dev/null 2>&1 & X=$!; sleep 2; export DISPLAY=:9
  mkdir -p /run/plymouth; plymouthd --mode=$3 --no-daemon --debug --debug-file=/w/dbg-$4.txt --tty=/dev/tty0 --kernel-command-line="quiet splash" >/tmp/pd 2>&1 & 
  sleep 1; plymouth show-splash; }
end() { plymouth quit --retain-splash; sleep .4; import -window root /w/$1.png; pkill plymouthd; kill $X; sleep 1; }
cap() { import -window root /w/$1.png; }
shot ocelado 1920x1080 boot a; sleep 1; cap a1; sleep 4; cap a2; end a3
shot ocelado 1280x800 boot b; sleep 4; (plymouth ask-for-password --prompt="Please enter passphrase for disk cr_root" & ) ; sleep 1; cap b1; end b2
shot ocelado-line 1280x800 boot c; sleep 4; cap c1; end c2
shot ocelado 2560x1600 shutdown d; sleep .5; cap d1; sleep 2; cap d2; end d3
grep -ihE "parse|error|script" /w/dbg-a.txt | head -12; ls -la /w/*.png

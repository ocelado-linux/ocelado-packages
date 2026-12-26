cd "$(dirname $0)"; W=$PWD; export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq plymouth plymouth-x11 plymouth-themes plymouth-label xvfb imagemagick fonts-noto-core >/tmp/i 2>&1; echo "apt $?"; dpkg -l | grep plymouth | awk '{print $2,$3}'
T=/usr/share/plymouth/themes; mkdir -p $T/ocelado $T/ocelado-line; tar xf ocelado-assets.tar.xz -C $T/ocelado
for t in ocelado:0 ocelado-line:1; do n=${t%%:*}; sed "s/@INLINE@/${t##*:}/" ocelado.script > $T/$n/$n.script
printf '[Plymouth Theme]\nName=%s\nDescription=x\nModuleName=script\n\n[script]\nImageDir=%s\nScriptFile=%s\n' $n $T/ocelado $T/$n/$n.script > $T/$n/$n.plymouth; done
systemctl stop plymouth* 2>/dev/null; pkill plymouthd
shot() { mkdir -p /etc/plymouth; printf '[Daemon]\nTheme=%s\nShowDelay=0\n' $1 > /etc/plymouth/plymouthd.conf
  Xvfb :9 -screen 0 $2x24 >/dev/null 2>&1 & X=$!; sleep 1.5; export DISPLAY=:9
  plymouthd --mode=$3 --no-daemon --tty=/dev/tty8 --debug --debug-file=$W/dbg-$4.txt --kernel-command-line="quiet splash plymouth.ignore-serial-consoles plymouth.ignore-udev" >/tmp/pd-$4 2>&1 & 
  sleep 1; timeout 5 plymouth show-splash; }
cap() { import -window root $W/$1.png; }
end() { timeout 5 plymouth quit --retain-splash & sleep .3; cap $1; sleep .5; pkill plymouthd; kill $X; sleep 1; }
shot ocelado 1920x1080 boot a; sleep 1; cap a1; sleep 4; cap a2; end a3
shot ocelado 1280x800 boot b; sleep 4; (timeout 8 plymouth ask-for-password --prompt="Please enter passphrase for disk cr_root" & ) ; sleep 1; cap b1; end b2
shot ocelado-line 1280x800 boot c; sleep 4; cap c1; end c2
shot ocelado 2560x1600 shutdown d; sleep .3; cap d1; sleep 2; cap d2; end d3
grep -iE "renderer|script|x11|unable|could not" dbg-a.txt | cut -c1-190 | head -40; tail -3 dbg-a.txt

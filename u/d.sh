export DEBIAN_FRONTEND=noninteractive; cd /w; W=/w
apt-get update -qq; apt-get install -y -qq plymouth plymouth-x11 plymouth-themes plymouth-label xvfb imagemagick fonts-noto-core procps xz-utils xdotool >/tmp/i 2>&1; echo "deps $?"; dpkg -l | grep plymouth | awk '{print $2,$3}'
T=/usr/share/plymouth/themes; mkdir -p $T/ocelado $T/ocelado-line; tar xf ocelado-assets.tar.xz -C $T/ocelado
for t in ocelado:0 ocelado-line:1; do n=${t%%:*}; sed "s/@INLINE@/${t##*:}/" ocelado.script > $T/$n/$n.script
printf '[Plymouth Theme]\nName=%s\nDescription=x\nModuleName=script\n\n[script]\nImageDir=%s\nScriptFile=%s\n' $n $T/ocelado $T/$n/$n.script > $T/$n/$n.plymouth; done
cap() { import -window root $W/$1.png; }
shot() { mkdir -p /etc/plymouth; printf '[Daemon]\nTheme=%s\nShowDelay=0\n' $1 > /etc/plymouth/plymouthd.conf
 Xvfb :9 -screen 0 $2x24 >/dev/null 2>&1 & X=$!; sleep 1.5; export DISPLAY=:9
 plymouthd --mode=$3 --no-daemon --tty=/dev/tty8 --debug --debug-file=/tmp/dbg-$4 --kernel-command-line="quiet splash plymouth.ignore-serial-consoles plymouth.ignore-udev" >/tmp/pd-$4 2>&1 &
 sleep 1; timeout 5 plymouth show-splash; }
end() { pkill plymouthd; sleep .5; kill $X; sleep 1; }

shot ocelado 1920x1080 boot a; for n in 1 2 3; do sleep 3; cap a$n; done; end
grep -vE "ply_key_file|key-file|keymap" /tmp/dbg-a | cut -c1-170 | grep -iE "delay|splash|script|theme|device|display|tty|renderer" | head -60
cp -r /usr/share/plymouth/themes/spinner /tmp/x; shot spinner 1920x1080 boot s; sleep 5; cap b1; end
shot ocelado-line 1920x1080 boot b; plymouth change-mode --system-upgrade; sleep 5; cap b2; end
shot ocelado 1920x1080 shutdown c; sleep 5; cap c1; end
ls -la *.png

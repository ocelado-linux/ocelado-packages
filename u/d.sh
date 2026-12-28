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
shot ocelado 1920x1080 boot a; sleep 1; cap a1; sleep 4; cap a2; (timeout 8 plymouth ask-for-password --prompt="Passphrase" >/dev/null &); sleep 1; xdotool type abcd; sleep .5; cap a3; end
shot ocelado-line 1920x1080 boot b; sleep 5; cap b1; end
shot ocelado 1920x1080 shutdown c; sleep .3; cap b2; sleep 2; cap c1; end
grep -hiE "parse|error|script" /tmp/dbg-a /tmp/pd-a | cut -c1-160 | head; ls -la *.png

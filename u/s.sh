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

apt-get install -y -qq xdotool >/dev/null 2>&1
S=$T/ocelado/ocelado.script; cp $S /tmp/orig
sed -i 's/progress > 0.93/progress > 0.0001/' $S
shot ocelado 1920x1080 boot a; sleep 5; cap a1; end x1
cp /tmp/orig $S; sed -i 's/if (sleeping) draw_sleeping(); else draw_awake();/if (global.t > 1) quit_callback(); else draw_awake();/' $S
shot ocelado 1920x1080 boot b; sleep 3; cap a2; end x1
cp /tmp/orig $S
shot ocelado 3840x2160 boot c; sleep 4; (timeout 8 plymouth ask-for-password --prompt="Please enter passphrase for disk cr_root" >/tmp/pw & ) ; sleep 1; xdotool mousemove 1900 1000; xdotool type "ocelado12"; sleep .5; cap a3; xdotool key Return; sleep 1; cap b1; echo "typed: $(cat /tmp/pw)"; plymouth display-message --text="Applying updates"; sleep .5; cap b2; end x1
shot ocelado-line 1920x1080 boot d; sleep 4; (timeout 8 plymouth ask-for-password --prompt="Please enter passphrase" >/dev/null & ) ; sleep 1; xdotool type "ocelado"; sleep .5; cap c1; end x1
shot ocelado 800x1280 boot e; sleep 4; cap c2; end x1
grep -iE "renderer|script|x11|unable|could not" dbg-a.txt | cut -c1-190 | head -40; tail -3 dbg-a.txt

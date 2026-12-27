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


apt-get install -y -qq ffmpeg >/dev/null 2>&1
rec() { # theme name
 S=$T/$1/$1.script; cp $S /tmp/orig
 sed -i 's/progress > 0.93 \&\& global.t > 3/global.t > 5.8/' $S
 mkdir -p /etc/plymouth; printf '[Daemon]\nTheme=%s\nShowDelay=0\n' $1 > /etc/plymouth/plymouthd.conf
 Xvfb :9 -screen 0 1920x1080x24 >/dev/null 2>&1 & X=$!; sleep 1.5; export DISPLAY=:9
 ffmpeg -v error -y -f x11grab -draw_mouse 0 -framerate 30 -video_size 1920x1080 -i :9 -t 11 -vf scale=960:-2 -c:v libx264 -preset ultrafast -crf 18 $W/$2.mp4 & F=$!
 plymouthd --mode=boot --no-daemon --tty=/dev/tty8 --kernel-command-line="quiet splash plymouth.ignore-serial-consoles plymouth.ignore-udev" >/dev/null 2>&1 &
 sleep 1; timeout 5 plymouth show-splash; wait $F; pkill plymouthd; kill $X; sleep 1; cp /tmp/orig $S; }
rec ocelado v; rec ocelado-line l; ls -la $W/*.mp4

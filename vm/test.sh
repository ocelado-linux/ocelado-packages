#!/bin/bash
mkdir -p /var/lib/otest; exec >>/var/lib/otest/log 2>&1
o() { echo "OT| $*"; }
S=/var/lib/otest; mkdir -p $S; n=$(cat $S/n 2>/dev/null || echo 0); echo $((n+1)) > $S/n
bt() { findmnt --target / --raw -n -o FSROOT --first-only --direction backward --types btrfs | sed 's|.*\.snapshots/\([0-9]*\)/snapshot.*|\1|'; }
df() { btrfs subvolume get-default / | sed 's|.*\.snapshots/\([0-9]*\)/snapshot.*|\1|'; }
st() { o "$1: booted=$(bt) default=$(df) in default: $(rpm --root /.snapshots/$(df)/snapshot -q odummy opick | tr '\n' ' ')"; }
systemctl stop transactional-update.timer
if [ $n = 0 ]; then
  o "selinux $(getenforce) $(rpm -q transactional-update)"
  for r in $(zypper -x lr 2>/dev/null | grep -o 'alias="[^"]*"' | cut -d'"' -f2); do zypper -n mr -d "$r" >/dev/null; done
  zypper -n ar -G http://10.0.2.2:8000/r1 r1; zypper -n ar -G -d http://10.0.2.2:8000/r2 r2
  transactional-update -n pkg install ot-base odummy | tail -4; st "setup"; sync; systemctl reboot; exit
fi
if [ $n = 1 ]; then
  B=$(bt); zypper -n mr -e r2 >/dev/null; st "start"
  X=/var/lib/extensions/otx/usr; mkdir -p $X/lib/extension-release.d $X/share/otx; echo ID=_any > $X/lib/extension-release.d/extension-release.otx; echo hi > $X/share/otx/f; systemd-sysext merge
  ov() { findmnt -n -t overlay /usr >/dev/null && echo merged || echo unmerged; }
  o "ext: $(ov) $(cat /usr/share/otx/f)"
  curl -s http://10.0.2.2:8000/old-update -o /var/lib/otest/old; chmod 755 /var/lib/otest/old; chcon -t bin_t /var/lib/otest/old
  race() { # name script
    $2 --non-interactive pkg install opick >/tmp/pk 2>&1; o "$1 pkg rc=$?"; st "$1 pkg"; $2 run sleep 25 >/tmp/man 2>&1 & M=$!
    sleep 12; o "$1 during manual, before service: $(ov)"; systemctl start transactional-update.service; o "$1 service $(systemctl show -p Result,ExecMainStatus transactional-update.service | tr '\n' ' ')"
    o "$1 during manual, after service: $(ov)"; wait $M; o "$1 manual rc=$? ext after: $(ov)"; tail -3 /tmp/man; st "$1"; }
  mkdir -p /etc/systemd/system/transactional-update.service.d
  printf '[Service]\nExecStartPre=-/usr/bin/systemd-sysext unmerge\nExecStopPost=\nExecStopPost=-/usr/bin/systemd-sysext merge\nExecStart=\nExecStart=/var/lib/otest/old cleanup dup reboot\nSuccessExitStatus=\n' > /etc/systemd/system/transactional-update.service.d/zz.conf; systemctl daemon-reload
  race OLD /var/lib/otest/old
  rm /etc/systemd/system/transactional-update.service.d/zz.conf; systemctl daemon-reload; systemctl reset-failed; systemd-sysext unmerge; transactional-update rollback $B >/dev/null 2>&1; systemd-sysext merge; st reset
  race NEW /usr/bin/ocelado-update
  systemctl start transactional-update.service; o "NEW service alone $(systemctl show -p Result,ExecMainStatus transactional-update.service | tr '\n' ' ') ext: $(ov)"; st "NEW service alone"
  timeout -s INT 6 /usr/bin/ocelado-update run sleep 60 >/dev/null 2>&1; o "NEW interrupted rc=$? ext: $(ov)"; st "NEW interrupted"
  systemctl start --no-block transactional-update.service; sleep 2; systemctl stop transactional-update.service; o "NEW service stopped, ext: $(ov)"
  systemctl start --no-block transactional-update.service; sleep 2; systemctl kill -s KILL transactional-update.service; sleep 2; o "NEW service killed, ext: $(ov)"; st "after kill"
  /usr/bin/ocelado-update --help >/dev/null 2>&1; o "help rc=$?"
  journalctl -b --no-pager -o cat | grep -iE "avc.*denied" | grep -iE "ocelado|flock|sysext|transactional" | head -5
  sync; systemctl reboot; exit
fi
o "final boot: booted=$(bt) default=$(df) $(rpm -q odummy opick | tr '\n' ' ') failed units: $(systemctl --failed --no-legend | wc -l)"; o DONE; systemctl stop serial-getty@ttyS0; sleep 2; sed "s/^/LOG /" /var/lib/otest/log > /dev/ttyS0; sync; sleep 2; systemctl poweroff

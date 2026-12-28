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
  B=$(bt); zypper -n mr -e r2 >/dev/null; st "start"; systemctl cat transactional-update.service | grep ExecStart
  transactional-update -n pkg install opick >/dev/null; st "BEFORE-FIX pick pending"
  transactional-update cleanup dup reboot </dev/null >/tmp/l 2>&1; st "BEFORE-FIX after daily update"
  transactional-update rollback $B >/dev/null 2>&1; st "reset"
  transactional-update -n pkg install opick >/dev/null; st "FIX pick pending"
  systemctl start transactional-update.service; o "service: $(systemctl show -p Result,ExecMainStatus transactional-update.service | tr '\n' ' ')"; st "FIX after daily update"
  journalctl -u transactional-update.service --no-pager -o cat | grep -iE "ocelado-update|denied|error" | head
  systemctl start transactional-update.service; o "second run: $(systemctl show -p Result transactional-update.service)"; st "FIX second run, nothing new"
  D=$(df); transactional-update rollback $B >/dev/null 2>&1; systemctl start transactional-update.service; st "FIX nothing pending, only update"
  transactional-update rollback $D >/dev/null 2>&1; st "back"; ausearch -m avc -ts boot 2>/dev/null | grep -i "ocelado\|transactional" | head -5; sync; systemctl reboot; exit
fi
o "final boot: booted=$(bt) default=$(df) $(rpm -q odummy opick | tr '\n' ' ') failed units: $(systemctl --failed --no-legend | wc -l)"; o DONE; systemctl stop serial-getty@ttyS0; sleep 2; sed "s/^/LOG /" /var/lib/otest/log > /dev/ttyS0; sync; sleep 2; systemctl poweroff

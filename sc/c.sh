zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1; zypper -n in --no-recommends transactional-update >/tmp/i 2>&1; rpm -q transactional-update
cat /usr/lib/systemd/system/transactional-update.service /usr/lib/systemd/system/transactional-update.timer; cat /usr/etc/transactional-update.conf | grep -v '^#' | grep .
S=/usr/sbin/transactional-update; grep -nE "continue|BASE_SNAPSHOT|--drop-if|flock|LOCK|default snapshot|discard" $S | cut -c1-170 | head -60

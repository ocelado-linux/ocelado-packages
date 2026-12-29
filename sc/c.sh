zypper -n -q ar -G https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/openSUSE_Tumbleweed oc; zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1
echo "PUB"; zypper -n se -s -r oc -t package | grep -E "x86_64|noarch" | grep -vE "src|debug|kernel" | awk -F'|' '{print $2,$4}'
curl -sL https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/images/iso/ | grep -oE 'ocelado[^"<> ]*\.iso' | sort -u

zypper -n -q ar -G https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/openSUSE_Tumbleweed oc; zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1
echo "PUB"; zypper -n se -s -r oc ocelado-package ocelado-hello ocelado-release | grep -E "x86_64|noarch"

zypper -n -q ar -G https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/openSUSE_Tumbleweed oc; zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1
echo "PUB"; zypper -n se -s -r oc -t package irori | grep x86_64
zypper -n in --no-recommends irori irori-session irori-sign-in >/tmp/i 2>&1; echo "install rc $?"; grep -iE "problem|nothing provides" /tmp/i; rpm -q irori; ldd /usr/bin/irori | grep "not found"; irori-session --help | head -5; timeout 10 irori --version

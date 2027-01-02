zypper -n -q ar -G https://download.opensuse.org/repositories/games/openSUSE_Tumbleweed games; zypper -n -q ar -G https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/openSUSE_Tumbleweed oc
zypper -n -q --gpg-auto-import-keys ref >/dev/null 2>&1
echo "PUB $(grep VERSION_ID /etc/os-release)"; zypper lr | cut -c1-90; zypper -n se -s irori; zypper -n se -s ozyp ocelado-release | cut -c1-110
echo "== factory git"; for u in https://src.opensuse.org/pool/irori https://src.opensuse.org/games/irori https://build.opensuse.org/package/show/openSUSE:Factory/irori https://build.opensuse.org/package/show/games/irori; do echo "$u $(curl -s -o /dev/null -L -w '%{http_code}' $u)"; done
echo "== software search"; curl -sL "https://software.opensuse.org/search?q=irori&baseproject=ALL" | grep -oE '(openSUSE:|home:|games)[A-Za-z0-9:_.-]*' | sort | uniq -c | head -20
curl -s "https://src.opensuse.org/api/v1/repos/search?q=irori&limit=20" | grep -oE '"full_name":"[^"]*"' | sort -u

date -u
for u in https://download.opensuse.org/repositories/home:/Luthenis:/ogc-handheld/openSUSE_Tumbleweed; do
curl -sL $u/repodata/repomd.xml | grep -m1 -o '<revision>[0-9]*' ; zypper -n -q ar -G $u oc; done
zypper -n -q --gpg-auto-import-keys ref 2>&1 | tail -2
zypper -n se -s plymouth-theme-ocelado plymouth-theme-ibm patterns-ogc-handheld-base-core | cut -c1-150
zypper -n info --requires patterns-ogc-handheld-base-core | grep -i plym

#!/bin/bash
# Sign the unsigned kernel builds on OBS and hand the signatures to the
# kernel-*-signed packages (run by .github/workflows/sign-kernels.yml).
#
# For each family (tkg, ogc): when both kernel-<fam>:v2 and :v3 have built
# kernel-<fam>vN-unsigned and kernel-<fam>-signed does not pin those builds
# yet, download them, sign them (sign-kernel-rpm.sh) and commit to
# kernel-<fam>-signed the signature tarballs and the pinned versions.
#
# Env: OBS_PROJECT, OBS_API, SIGNING_KEY (file), SIGNING_CRT (file),
#      FAMILIES (default "tkg ogc"), FORCE=1 (re-sign even if pinned),
#      DRY_RUN=1 (sign but do not commit)
set -euo pipefail
OBS_PROJECT="${OBS_PROJECT:-home:Luthenis:ogc-handheld}"
OBS_API="${OBS_API:-https://api.opensuse.org}"
REPO=openSUSE_Tumbleweed
ARCH=x86_64
here=$(cd "$(dirname "$0")" && pwd)
osc() { command osc -A "$OBS_API" "$@"; }

# the certificate in the packages must be the one we sign with
for f in "$here"/../../kernel-{tkg,ogc}{,-signed}/ocelado-kernel-signing.crt; do
    cmp -s "$f" "$SIGNING_CRT" || { echo "ERROR: $f differs from the signing certificate" >&2; exit 1; }
done
[ "$(openssl x509 -in "$SIGNING_CRT" -noout -pubkey)" = "$(openssl pkey -in "$SIGNING_KEY" -pubout)" ] \
    || { echo "ERROR: signing key does not match the certificate" >&2; exit 1; }

# unsigned builds are not for users: never publish them
for p in kernel-tkg kernel-ogc; do
    meta=$(osc meta pkg "$OBS_PROJECT" "$p")
    if ! grep -q '<publish>' <<<"$meta"; then
        python3 -I -c 'import sys; m=sys.stdin.read(); print(m.replace("</package>", "  <publish>\n    <disable/>\n  </publish>\n</package>"), end="")' \
            <<<"$meta" > /tmp/meta.xml
        osc meta pkg "$OBS_PROJECT" "$p" -F /tmp/meta.xml
        echo "$p: publishing disabled"
    fi
done

state() {   # build state of package $1 (e.g. kernel-tkg:v3)
    osc results --xml -r "$REPO" -a "$ARCH" "$OBS_PROJECT" "$1" | python3 -I -c '
import sys, xml.etree.ElementTree as ET
r = ET.fromstring(sys.stdin.read()).find("result")
s = r.find("status")
print("dirty" if r.get("dirty") == "true" else s.get("code"))'
}
pin() {     # value of "%define $2" in the spec of $1 on OBS
    osc cat "$OBS_PROJECT" "$1" "$1.spec" 2>/dev/null | awk -v k="$2" '$1 == "%define" && $2 == k { print $3 }'
}

work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
status=0
for fam in ${FAMILIES:-tkg ogc}; do
    signed="kernel-$fam-signed"
    echo "== kernel-$fam"
    ok=1
    for fl in v2 v3; do
        st=$(state "kernel-$fam:$fl")
        echo "   kernel-$fam:$fl: $st"
        [ "$st" = succeeded ] || ok=
    done
    [ -n "$ok" ] || { echo "   waiting for the unsigned builds"; continue; }

    declare -A rpm evr
    for fl in v2 v3; do
        d="$work/$fam-$fl"; mkdir -p "$d"
        osc getbinaries -d "$d" "$OBS_PROJECT" "kernel-$fam:$fl" "$REPO" "$ARCH" >/dev/null
        rpm[$fl]=$(ls "$d"/kernel-"$fam$fl"-unsigned-[0-9]*."$ARCH".rpm | head -n1)
        evr[$fl]=$(rpm -qp --qf '%{VERSION}-%{RELEASE}' "${rpm[$fl]}")
    done
    kfull() { rpm -qpl "$1" | sed -n 's#^/usr/src/ocelado-kernel-unsigned/\([^/]*\)$#\1#p'; }
    k2=$(kfull "${rpm[v2]}"); k3=$(kfull "${rpm[v3]}")
    krel=${k3%-"$fam"v3}
    if [ "${k2%-"$fam"v2}" != "$krel" ]; then
        echo "   v2 ($k2) and v3 ($k3) are different kernels, waiting"; continue
    fi
    if [ -z "${FORCE:-}" ] && [ "$(pin "$signed" unsigned_evr_v2)" = "${evr[v2]}" ] \
       && [ "$(pin "$signed" unsigned_evr_v3)" = "${evr[v3]}" ]; then
        echo "   $signed already signs ${evr[v2]} / ${evr[v3]}"; continue
    fi

    for fl in v2 v3; do
        bash "$here/sign-kernel-rpm.sh" "${rpm[$fl]}" "$SIGNING_KEY" "$SIGNING_CRT" "$work/signatures-$fl.tar.zst"
    done

    kver=${krel%-*}; rel=${krel##*-}
    co="$work/$signed"
    osc checkout -o "$co" "$OBS_PROJECT" "$signed" >/dev/null
    for fl in v2 v3; do
        cp "$work/signatures-$fl.tar.zst" "$co/"
        (cd "$co" && osc add "signatures-$fl.tar.zst" >/dev/null 2>&1 || true)
    done
    python3 -I - "$co/$signed.spec" "$kver.$rel" "$kver" "$krel" "${evr[v2]}" "${evr[v3]}" <<'PY'
import re, sys
p, version, kver, krel, e2, e3 = sys.argv[1:]
s = open(p).read()
s = re.sub(r"(?m)^Version:.*$", "Version:        " + version, s, count=1)
for k, v in (("kver_signed", kver), ("krel_signed", krel), ("unsigned_evr_v2", e2), ("unsigned_evr_v3", e3)):
    s, n = re.subn(r"(?m)^%%define %s\s.*$" % k, "%%define %-17s %s" % (k, v), s)
    assert n == 1, k
open(p, "w").write(s)
PY
    (cd "$co" && osc diff | grep '^[-+][^-+]' || true)
    if [ -n "${DRY_RUN:-}" ]; then
        echo "   (dry run, not committed)"
    else
        (cd "$co" && osc commit -m "Signatures for kernel-$fam $krel (unsigned ${evr[v2]} / ${evr[v3]})") || status=1
    fi
    unset rpm evr
done
exit $status

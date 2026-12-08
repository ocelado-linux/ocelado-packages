#!/bin/bash
# Sign an unsigned Ocelado kernel (kernel-<flavor>-unsigned RPM built on OBS)
# with the Ocelado kernel signing key, detached: the result is a small
# signatures tarball that the kernel-*-signed OBS packages attach to the very
# same binaries (their BuildRequires pin this exact RPM).
#
#   sign-kernel-rpm.sh UNSIGNED.rpm SIGNING.key SIGNING.crt OUT.tar.zst
#
# Tarball contents:
#   manifest            name, evr, kfull, sha256 of every signed file
#   vmlinuz.p7          Authenticode signature (sbsign --detached)
#   modules/<path>.sig  bytes to append to each module: PKCS#7 + struct
#                       module_signature + "~Module signature appended~\n",
#                       the format of the kernel's scripts/sign-file
# Needs: rpm2cpio cpio sbsign sbverify openssl python3 zstd
set -euo pipefail
rpmfile=$(realpath "$1"); key=$(realpath "$2"); crt=$(realpath "$3"); out=$(realpath -m "$4")
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir root sig sig/modules
(cd root && rpm2cpio "$rpmfile" | cpio -idm --quiet)

name=$(rpm -qp --qf '%{NAME}' "$rpmfile" 2>/dev/null || true)
evr=$(rpm -qp --qf '%{VERSION}-%{RELEASE}' "$rpmfile" 2>/dev/null || true)
base=(root/usr/src/ocelado-kernel-unsigned/*)
[ ${#base[@]} = 1 ] && [ -d "${base[0]}" ] || { echo "unexpected RPM layout" >&2; exit 1; }
kfull=$(basename "${base[0]}")
moddir="${base[0]}/usr/lib/modules/$kfull"
[ -f "$moddir/vmlinuz" ] || { echo "no vmlinuz in $moddir" >&2; exit 1; }

# kernel: detached Authenticode signature, checked by shim against the CA
sbsign --key "$key" --cert "$crt" --detached --output sig/vmlinuz.p7 "$moddir/vmlinuz"
cp "$moddir/vmlinuz" vmlinuz.check
sbattach --attach sig/vmlinuz.p7 vmlinuz.check >/dev/null
sbverify --cert "$crt" vmlinuz.check >/dev/null

# modules: same bytes scripts/sign-file appends (CMS, sha512, no certs,
# no signed attributes, detached)
export key crt SIGDIR="$work/sig"
sign_one() {
    rel=${1#./}; out="$SIGDIR/modules/$rel.sig"
    mkdir -p "${out%/*}"
    openssl cms -sign -binary -noattr -nocerts -outform DER -md sha512 \
        -signer "$crt" -inkey "$key" -in "$rel" -out "$out.p7"
    python3 -I - "$out.p7" "$out" <<'PY'
import struct, sys
p7 = open(sys.argv[1], "rb").read()
# struct module_signature: algo, hash, id_type=PKEY_ID_PKCS7(2), signer_len,
# key_id_len, 3 pad bytes, sig_len (big endian)
trailer = p7 + struct.pack(">BBBBB3xI", 0, 0, 2, 0, 0, len(p7)) + b"~Module signature appended~\n"
open(sys.argv[2], "wb").write(trailer)
PY
    rm -f "$out.p7"
}
export -f sign_one
(cd "$moddir" && find kernel -name '*.ko' -print0 | xargs -0 -P "$(nproc)" -I{} bash -c 'sign_one "$@"' _ {})
nmod=$(cd "$moddir" && find kernel -name '*.ko' | wc -l)
nsig=$(find sig/modules -name '*.ko.sig' | wc -l)
[ "$nmod" = "$nsig" ] && [ "$nmod" -gt 0 ] || { echo "signed $nsig of $nmod modules" >&2; exit 1; }

# check a sample of modules the way the kernel does: PKCS#7 over the
# unsigned module, with the signing certificate
python3 -I - "$moddir" sig/modules "$crt" <<'PY'
import os, random, subprocess, sys, tempfile
moddir, sigdir, crt = sys.argv[1:4]
mods = []
for d, _, fs in os.walk(os.path.join(moddir, "kernel")):
    mods += [os.path.relpath(os.path.join(d, f), moddir) for f in fs if f.endswith(".ko")]
for rel in random.sample(mods, min(25, len(mods))):
    t = open(os.path.join(sigdir, rel + ".sig"), "rb").read()
    assert t.endswith(b"~Module signature appended~\n")
    n = int.from_bytes(t[-28 - 4:-28], "big")
    assert len(t) == n + 12 + 28, rel
    with tempfile.NamedTemporaryFile() as p7:
        p7.write(t[:n]); p7.flush()
        subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER",
                        "-in", p7.name, "-content", os.path.join(moddir, rel),
                        "-certfile", crt, "-nointern", "-noverify", "-out", os.devnull],
                       check=True, capture_output=True)
print(f"verified {min(25, len(mods))} of {len(mods)} module signatures")
PY

{
    echo "name $name"
    echo "evr $evr"
    echo "kfull $kfull"
    echo "signer $(openssl x509 -in "$crt" -noout -subject | sed 's/^subject=//')"
    (cd "$moddir" && sha256sum vmlinuz && find kernel -name '*.ko' -print0 | sort -z | xargs -0 sha256sum)
} > sig/manifest
tar -C sig -cf - manifest vmlinuz.p7 modules | zstd -q -19 -T0 -o "$out"
echo "$out: $name $evr ($kfull), $nmod modules"

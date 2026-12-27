#!/usr/bin/env bash
# Copy package folders of this repository to OBS and commit them there.
#   scripts/sync-to-obs.sh [package...]     (default: every synced package)
# Only adds and updates files: files deleted here are NOT deleted on OBS
# (remove them in the OBS web UI), so OBS-only files such as the repository
# signing key are kept.
# Needs osc configured with OBS credentials. DRY_RUN=1: show, do not commit.
set -euo pipefail

OBS_PROJECT="${OBS_PROJECT:-home:Luthenis:ogc-handheld}"
OBS_API="${OBS_API:-https://api.opensuse.org}"

# Packages whose sources live here. Not synced:
#   jupiter-hw-support, steam-jupiter-bootstrap
#       updated on OBS by ocelado-linux/ogc-kernel-updater-obs
#   ogc-handheld-image  build disabled, replaced by the installer
SYNCED="cargo-xwin deckifier irori openbnet ocelado-agama ocelado-installer ocelado-irori-input ocelado-plasma-fixes ocelado-release patterns-ogc-handheld plymouth-theme-ibm plymouth-theme-ocelado umu-launcher"

# Kernels: the spec body comes from here, but the updater
# (ogc-kernel-updater-obs) owns the version lines, the _service and the
# source tarballs on OBS. Those are kept as they are on OBS.
# kernel-*-signed: the version lines and signatures-*.tar.zst belong to the
# workflow sign-kernels.yml (scripts/secureboot/sign-obs-kernels.sh).
UPDATER_OWNED_FILES="_service"
VERSION_LINES='^(Version:|%define[[:space:]]+(ogcrev|tkgrel|tkgcommit|kver_signed|krel_signed|unsigned_evr_v2|unsigned_evr_v3)[[:space:]])'

# Copy spec $1 (this repo) to $2 (OBS checkout), keeping the version lines
# of $2.
merge_spec() {
    python3 -I - "$1" "$2" "$VERSION_LINES" <<'PY'
import re, sys
src, dst = sys.argv[1], sys.argv[2]
pattern = re.compile(sys.argv[3].replace("[[:space:]]", r"\s"))
def key(line):
    m = pattern.match(line)
    return " ".join(line.split()[:2]) if m and line.startswith("%define") else (line.split(":")[0] if m else None)
obs = {key(l): l for l in open(dst).read().splitlines(True) if key(l)}
out = [obs.get(key(l), l) if key(l) else l for l in open(src).read().splitlines(True)]
open(dst + ".new", "w").write("".join(out))
PY
}

cd "$(dirname "$0")/.."
pkgs="${*:-$SYNCED}"
msg="$(git log -1 --format='%s' 2>/dev/null || echo 'sync from GitHub')"
rev="$(git rev-parse --short HEAD 2>/dev/null || echo '?')"
msg="$msg (github.com/ocelado-linux/ocelado-packages@$rev)"

status=0
for p in $pkgs; do
    if ! grep -qw -- "$p" <<<"$SYNCED"; then
        echo "== $p: not synced from GitHub, skipped"; continue
    fi
    [ -d "$p" ] || { echo "== $p: no such folder" >&2; status=1; continue; }
    echo "== $p"
    work="$(mktemp -d)"
    if ! osc -A "$OBS_API" meta pkg "$OBS_PROJECT" "$p" >/dev/null 2>&1; then
        if [ -n "${DRY_RUN:-}" ]; then
            echo "   not on OBS yet (dry run, not created)"; rm -rf "$work"; continue
        fi
        printf '<package name="%s" project="%s">\n  <title>%s</title>\n  <description>Synced from github.com/ocelado-linux/ocelado-packages</description>\n</package>\n' \
            "$p" "$OBS_PROJECT" "$p" > "$work/meta.xml"
        osc -A "$OBS_API" meta pkg "$OBS_PROJECT" "$p" -F "$work/meta.xml" >/dev/null
        echo "   created on OBS"
    fi
    osc -A "$OBS_API" checkout -o "$work/pkg" "$OBS_PROJECT" "$p" >/dev/null
    for f in "$p"/*; do
        [ -f "$f" ] || continue
        b="$(basename "$f")"
        [ "$b" = obs-prepare.sh ] && continue
        case "$p" in kernel-*)
            if grep -qw -- "$b" <<<"$UPDATER_OWNED_FILES"; then continue; fi
            if [[ "$b" == *.spec && -e "$work/pkg/$b" ]]; then
                merge_spec "$f" "$work/pkg/$b"
                if cmp -s "$work/pkg/$b.new" "$work/pkg/$b"; then
                    rm -f "$work/pkg/$b.new"
                else
                    mv "$work/pkg/$b.new" "$work/pkg/$b"
                    echo "   changed  $b (version lines kept from OBS)"
                fi
                continue
            fi
        esac
        if [ ! -e "$work/pkg/$b" ]; then
            cp "$f" "$work/pkg/$b"; (cd "$work/pkg" && osc add "$b" >/dev/null)
            echo "   new      $b"
        elif ! cmp -s "$f" "$work/pkg/$b"; then
            cp "$f" "$work/pkg/$b"
            echo "   changed  $b"
        fi
    done
    # packages that build their sources here (e.g. vendored Rust crates)
    if [ -x "$p/obs-prepare.sh" ]; then
        "$p/obs-prepare.sh" "$work/pkg" || { status=1; rm -rf "$work"; continue; }
    fi
    if [ -z "$(cd "$work/pkg" && osc status)" ]; then
        echo "   up to date"
    elif [ -n "${DRY_RUN:-}" ]; then
        echo "   (dry run, not committed)"
    else
        (cd "$work/pkg" && osc -A "$OBS_API" commit --noservice -m "$msg") || status=1
    fi
    rm -rf "$work"
done
exit $status

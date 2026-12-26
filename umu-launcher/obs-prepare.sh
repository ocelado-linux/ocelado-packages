#!/usr/bin/env bash
# Run by scripts/sync-to-obs.sh with the OBS checkout as $1 (not copied to OBS).
# OBS build workers have no network, so the upstream source tarball and the
# vendored crates are made here and uploaded. VER is bumped by
# .github/workflows/update-upstreams.yml.
set -euo pipefail
VER=1.4.4
URL=https://github.com/Open-Wine-Components/umu-launcher.git
dst=$1

sed -i "s/^Version:.*/Version:        $VER/" "$dst/umu-launcher.spec"
if [ -e "$dst/umu-launcher-$VER.tar.gz" ] && [ -e "$dst/umu-launcher-$VER-vendor.tar.zst" ]; then
    echo "   sources for $VER already on OBS"
    exit 0
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch "$VER" "$URL" "$work/src"

( cd "$dst"
  for f in umu-launcher-*.tar.gz umu-launcher-*-vendor.tar.zst; do
      [ -e "$f" ] && osc rm -f "$f" >/dev/null
  done; true )

# without the git submodules: pyzstd and urllib3 come from openSUSE
git -C "$work/src" archive --format=tar --prefix="umu-launcher-$VER/" HEAD \
    | gzip -9n > "$dst/umu-launcher-$VER.tar.gz"

( cd "$work/src"
  mkdir -p .cargo
  cargo vendor --locked vendor > .cargo/config.toml
  tar --sort=name --mtime='@0' --owner=0 --group=0 --numeric-owner \
      -cf - vendor .cargo/config.toml \
      | zstd -10 -T0 -q -o "$dst/umu-launcher-$VER-vendor.tar.zst" )

( cd "$dst" && osc add "umu-launcher-$VER.tar.gz" "umu-launcher-$VER-vendor.tar.zst" >/dev/null )
echo "   sources: umu-launcher-$VER.tar.gz + umu-launcher-$VER-vendor.tar.zst"

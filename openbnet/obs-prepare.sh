#!/usr/bin/env bash
# Run by scripts/sync-to-obs.sh with the OBS checkout as $1 (not copied to OBS).
# OBS has no server-side cargo_vendor, so the source tarball and the vendored
# crates are made here and uploaded. Bump REV to update openbnet.
set -euo pipefail
REV=d04191c32d1c5f3e5fb2c0f37a40c92f5b4b8480
URL=https://github.com/GloriousEggroll/openbnet.git
dst=$1

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q "$URL" "$work/src"
git -C "$work/src" checkout -q "$REV"
ver="0.1.0+git$(git -C "$work/src" log -1 --format=%cd --date=format:%Y%m%d).$(git -C "$work/src" rev-parse --short=7 HEAD)"
sed -i "s/^Version:.*/Version:        $ver/" "$dst/openbnet.spec"

if [ -e "$dst/openbnet-$ver.tar.xz" ] && [ -e "$dst/vendor.tar.zst" ]; then
    echo "   sources for $ver already on OBS"; exit 0
fi
( cd "$dst"
  for f in _service openbnet-*.tar.xz vendor.tar.zst; do
      [ -e "$f" ] && osc rm -f "$f" >/dev/null
  done; true )

git -C "$work/src" archive --format=tar --prefix="openbnet-$ver/" "$REV" | xz -T0 > "$dst/openbnet-$ver.tar.xz"
# "vendored", not "vendor": the project has its own vendor/ (iced_winit)
( cd "$work/src"
  mkdir -p .cargo
  cargo vendor --locked --versioned-dirs vendored > .cargo/config.toml
  tar --sort=name --owner=0 --group=0 --numeric-owner -cf - .cargo/config.toml vendored \
      | zstd -19 -T0 -q -o "$dst/vendor.tar.zst" )
( cd "$dst" && osc add "openbnet-$ver.tar.xz" vendor.tar.zst >/dev/null )
echo "   sources: openbnet-$ver.tar.xz + vendor.tar.zst"

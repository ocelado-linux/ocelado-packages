#!/usr/bin/env bash
# Run by scripts/sync-to-obs.sh with the OBS checkout as $1 (not copied to OBS).
# OBS build workers have no network, so the upstream source tarball and the
# vendored crates are made here and uploaded. VER is bumped by
# .github/workflows/update-upstreams.yml.
set -euo pipefail
VER=0.25.0
URL=https://github.com/rust-cross/cargo-xwin.git
dst=$1

sed -i "s/^Version:.*/Version:        $VER/" "$dst/cargo-xwin.spec"
if [ -e "$dst/cargo-xwin-$VER.tar.gz" ] && [ -e "$dst/cargo-xwin-$VER-vendor.tar.zst" ]; then
    echo "   sources for $VER already on OBS"
    exit 0
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch "v$VER" "$URL" "$work/src"

( cd "$dst"
  for f in cargo-xwin-*.tar.gz cargo-xwin-*-vendor.tar.zst; do
      [ -e "$f" ] && osc rm -f "$f" >/dev/null
  done; true )

git -C "$work/src" archive --format=tar --prefix="cargo-xwin-$VER/" HEAD \
    | gzip -9n > "$dst/cargo-xwin-$VER.tar.gz"

( cd "$work/src"
  mkdir -p .cargo
  cargo vendor --locked vendor > .cargo/config.toml
  tar --sort=name --mtime='@0' --owner=0 --group=0 --numeric-owner \
      -cf - vendor .cargo/config.toml \
      | zstd -10 -T0 -q -o "$dst/cargo-xwin-$VER-vendor.tar.zst" )

( cd "$dst" && osc add "cargo-xwin-$VER.tar.gz" "cargo-xwin-$VER-vendor.tar.zst" >/dev/null )
echo "   sources: cargo-xwin-$VER.tar.gz + cargo-xwin-$VER-vendor.tar.zst"

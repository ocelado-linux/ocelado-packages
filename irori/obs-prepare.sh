#!/usr/bin/env bash
# Run by scripts/sync-to-obs.sh with the OBS checkout as $1 (not copied to OBS).
# OBS has no server-side cargo_vendor and its build workers have no network,
# so the source tarball and the ~1200 vendored crates are made here and
# uploaded. VER is bumped by .github/workflows/update-upstreams.yml.
set -euo pipefail
VER=1.6.8
URL=https://github.com/irori-app/irori.git
dst=$1

if [ -e "$dst/irori-$VER.tar.gz" ] && [ -e "$dst/irori-$VER-vendor.tar.zst" ]; then
    sed -i "s/^Version:.*/Version:        $VER/" "$dst/irori.spec"
    echo "   sources for $VER already on OBS"
    exit 0
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch "v$VER" "$URL" "$work/src"

( cd "$dst"
  for f in irori-*.tar.gz irori-*-vendor.tar.zst; do
      [ -e "$f" ] && osc rm -f "$f" >/dev/null
  done; true )

git -C "$work/src" archive --format=tar --prefix="irori-$VER/" HEAD \
    | gzip -9 > "$dst/irori-$VER.tar.gz"

# rust-toolchain.toml pins a channel that rustup would download; vendoring
# only reads Cargo.lock, so any recent cargo does.
export RUSTUP_TOOLCHAIN=stable
mkdir -p "$work/out/.cargo"
( cd "$work/src" && cargo vendor --locked "$work/out/vendor" > "$work/out/.cargo/config.toml" )
sed -i "s|$work/out/vendor|vendor|g" "$work/out/.cargo/config.toml"
# vendored .rs files with +x bits confuse rpm's shebang mangling
find "$work/out/vendor" -type f -name '*.rs' -exec chmod a-x {} +
( cd "$work/out"
  tar --sort=name --mtime='@0' --owner=0 --group=0 --numeric-owner \
      -cf - vendor .cargo/config.toml | zstd -10 -T0 -q -o "$dst/irori-$VER-vendor.tar.zst" )

sed -i "s/^Version:.*/Version:        $VER/" "$dst/irori.spec"
( cd "$dst" && osc add "irori-$VER.tar.gz" "irori-$VER-vendor.tar.zst" >/dev/null )
echo "   sources: irori-$VER.tar.gz + irori-$VER-vendor.tar.zst"

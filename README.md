# Ocelado Linux packages

Packaging sources of [Ocelado Linux](https://github.com/ocelado-linux), a
SteamOS-like openSUSE Tumbleweed for handhelds (Steam Deck, AOKZOE/OneXPlayer)
and desktop PCs. One folder per package of the OBS project
[home:Luthenis:ogc-handheld](https://build.opensuse.org/project/show/home:Luthenis:ogc-handheld).

| Package | What it is |
|---|---|
| `ocelado-release` | Branding (os-release, logo, wallpaper, GRUB theme), system setup, presets, kernel selection, GRUB default kernel |
| `ocelado-plasma-fixes` | Plasma session fixes (kde-baloo ordering cycle); `ocelado-baloo-off` |
| `patterns-ogc-handheld` | Patterns for each edition (base, KDE, Game Mode, Desktop, Desktop Minimal, Deck, AOKZOE) |
| `ocelado-agama` | Agama installer products and branding |
| `ocelado-installer` | Installer ISO: openSUSE's agama-installer image (agama-project/agama, `live/src`) with the Ocelado products |
| `deckifier` | Game Mode / Desktop Mode switching; sources in [ocelado-linux/deckifier](https://github.com/ocelado-linux/deckifier) |
| `kernel-ogc`, `kernel-tkg` (+ `-signed`) | Retired: Ocelado uses openSUSE's `kernel-default`. Kept here, not synced |
| `plymouth-theme-ocelado` | Default boot splash, made from the logo; two themes: `ocelado` and `ocelado-line` |
| `plymouth-theme-ibm` | Previous boot splash, optional |
| `jupiter-hw-support`, `steam-jupiter-bootstrap` | Steam Deck support |
| `ogc-handheld-image` | KIWI disk image (build disabled, replaced by the installer) |

Notes:

- `jupiter-hw-support`, `steam-jupiter-bootstrap`:
  versions and sources are updated on OBS by
  [ogc-kernel-updater-obs](https://github.com/ocelado-linux/ogc-kernel-updater-obs);
  OBS has the current values.
- Large or generated sources (kernel tarballs, the OBS signing key) are not
  stored here.
- Each package keeps its own `License:`; third-party content (e.g. the IBM
  Plymouth theme, GPL-3.0) keeps its license. Ocelado's own files: MIT.

## Changing a package

Edit the package folder here and push to `main`. The workflow
`.github/workflows/sync-to-obs.yml` sends the changed folders to OBS
(`scripts/sync-to-obs.sh`), which rebuilds them. To resend packages by hand:
Actions → *Sync packages to OBS* → **Run workflow** (empty = all).

Synced: `deckifier`, `ocelado-agama`, `ocelado-installer`,
`ocelado-plasma-fixes`, `ocelado-release`, `patterns-ogc-handheld`,
`plymouth-theme-ibm`, `plymouth-theme-ocelado`. For the kernels only the spec body comes from here: the
version lines, `_service` and source tarballs stay as the updater left them on
OBS. The sync only adds and updates
files; to delete a file, also delete it on OBS.

Needs the secrets `OBS_USER` and `OBS_PASSWORD` (organization or repository).

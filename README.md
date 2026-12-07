<div align="center">

<img src="system_files/usr/share/icons/hicolor/scalable/apps/firn.svg" width="120" alt="Firn logo: a white edelweiss on a forest green circle">

# Firn

**Solid ground, quietly ready.**

[![Build](https://github.com/robmaurizio/firn-linux/actions/workflows/build.yml/badge.svg)](https://github.com/robmaurizio/firn-linux/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/robmaurizio/firn-linux?label=release&color=22372C)](https://github.com/robmaurizio/firn-linux/releases)
[![Fedora Kinoite](https://img.shields.io/badge/base-Fedora%20Kinoite-22372C)](https://fedoraproject.org/atomic-desktops/kinoite/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-22372C)](LICENSE)

</div>

> **Firn** *(German)*: snow that has lasted through a season and packed down on
> its way to becoming glacier ice. Older than fresh snow, not yet ice. Settled.

Firn is a personal [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/)
image for a KDE Plasma workstation. It's stock Kinoite with a short list of
host packages, a few udev rules, a signed kernel module and its own look,
built twice a week by GitHub Actions. Everything else lives in Flatpaks,
distrobox and dotfiles, so the image stays small and updates stay atomic.

![The Firn Nadelstreu wallpaper](system_files/usr/share/wallpapers/Firn/contents/images/3440x1440.png)

## What's in the image

| | |
| --- | --- |
| **Base** | `quay.io/fedora/fedora-kinoite`, unmodified apart from what's listed here |
| **Host packages** | CLI tools, distrobox, Syncthing, WireGuard tools, ddcutil, espanso and the pieces Claude Code and Cowork need for their sandbox and local VM. The full list is in [`packages.txt`](packages.txt) |
| **Hardware** | `v4l2loopback` for the OBS virtual camera, built and signed during the image build. udev rules for Solaar, Vial keyboards and Logitech Litra lights, and DDC/CI so Plasma can dim external monitors |
| **Look** | [Reif](https://github.com/robmaurizio/reif) icon theme, four sage color schemes (Firn Edelweiss and Firn Tanne, light and dark, each with a neutral Schlicht variant), the Firn · Nadelstreu wallpaper, and the Inter, Inter Tight, Jost and JetBrains Mono Nerd fonts |
| **Identity** | Shows up as `Firn 26.12.05 (Fedora 45)` in About This System and the boot menu. `ID` and `VERSION_ID` stay Fedora's, so toolbox, distrobox and Flatpak behave normally |
| **`firn-news`** | Prints the release notes for every build newer than the one you're running |

Apps come from Flathub: [`flatpaks.txt`](flatpaks.txt) is the list
`scripts/post-install.sh` installs.

## Releases

Firn builds on **Wednesday and Saturday mornings** (Minneapolis time), on every
push to `main`, and on demand. A build only publishes when something actually
changed, either a package version or the repo itself, so quiet weeks don't make
empty releases.

- **Versions** are dates: `YY.MM.DD`, with `.1`, `.2` for extra builds on the same day
- **Release notes** list the commits, the version changes for key packages
  (kernel, Plasma, Qt, Mesa, systemd) and the full package diff
- **New Fedora releases** wait 28 days after Kinoite marks them stable. Then
  Firn switches over automatically. If the first build on the new release
  fails, that run falls back to the current release and tries again next time

## Using it

Firn is built for one person's hardware and habits, and it's shared as-is.
Feel free to try it, but forking it is probably the better way to use it (see below).

From any Fedora Atomic desktop:

```bash
rpm-ostree rebase ostree-unverified-registry:ghcr.io/robmaurizio/firn-linux:latest
systemctl reboot
```

If Secure Boot is on, enroll the module signing key so the kernel accepts
`v4l2loopback`, then reboot and follow the blue MOK screen:

```bash
sudo mokutil --import /etc/pki/akmods/certs/public_key.der
systemctl reboot
```

Then, once:

- Run `scripts/post-install.sh` as your user to add Flathub, install the apps, start the user services and give Flatpak OBS the Reif tray icons
- Pick **Reif** under System Settings › Colors & Themes › Icons, a **Firn** scheme under Colors, and **Firn · Nadelstreu** under both Wallpaper and Login Screen
- Run `firn-news` any time to see what changed before you update

Quick checks after the first boot:

```bash
modinfo -F signer v4l2loopback            # module is present and signed
ls -l /dev/video10                         # OBS virtual camera node
getcap "$(command -v espanso-wayland)"     # cap_dac_override=p
ddcutil detect                             # external monitors answer DDC/CI
```

## Fork it

Most of what makes Firn useful is the plumbing: the build script, the
twice-weekly schedule, the publish-only-on-change check, the Fedora hold and
the release notes. To make your own:

1. **Fork the repo** and edit `packages.txt`, `flatpaks.txt`, `system_files/`
   and the branding. Rename it so the image name follows.
2. **Make a module signing key** (on your machine, never in git):

   ```bash
   mkdir -p keys
   podman run --rm -v "$PWD/keys:/out:Z" quay.io/fedora/fedora:45 bash -c \
     'dnf5 install -y akmods openssl && kmodgenca -a && \
      cp /etc/pki/akmods/private/private_key.priv /etc/pki/akmods/certs/public_key.der /out/'
   cp keys/public_key.der secureboot/public_key.der
   gh secret set AKMOD_SIGNING_KEY < keys/private_key.priv
   ```

   Keep `keys/private_key.priv` somewhere safe and offline. `keys/` is git-ignored.
3. **Run the workflow** from the Actions tab. A $0 budget for Actions and
   Packages in your GitHub billing settings guarantees it never costs anything.

If you keep your image private, the machine needs a classic token with only
`read:packages` (GHCR doesn't take fine-grained tokens), saved with
`sudo podman login --authfile /etc/ostree/auth.json ghcr.io` before rebasing.

### Repo layout

| Path | What it does |
| --- | --- |
| `Containerfile` | Starts from Kinoite and runs the build script |
| `build_files/build.sh` | Repos, packages, espanso capability, signed kernel module, fonts, branding, icons |
| `build_files/vendor/` | The Reif icon theme, vendored as a built tarball |
| `packages.txt` | Host RPMs, one per line. Comments go on their own line |
| `flatpaks.txt` | Flathub apps for `post-install.sh` |
| `system_files/` | Copied into `/`: udev rules, module config, fonts, color schemes, wallpaper, `firn-news` |
| `secureboot/public_key.der` | Public half of the module signing key |
| `ci/` | Fedora hold state and the release-note watchlist |
| `scripts/ci/` | Version, Fedora hold and release-note scripts used by the workflow |
| `branding/` | Source SVGs for the Firn mark |

The CI scripts can be tested without CI:

```bash
python3 scripts/ci/fedora_target.py decide --state /tmp/hold.json --today 2027-05-20
```

### When a build fails

- **Unknown package name** in `packages.txt`: fix the name and push. Inline
  comments aren't supported, so keep comments on their own line
- **`kernel-devel-<version>` not found**: the base image's kernel briefly got
  ahead of the mirrors. Re-run later
- **Unsigned module**: the secret must hold the full PEM block, and
  `secureboot/public_key.der` must come from the same key pair
- **espanso has no build for a new Fedora**: check the
  [COPR](https://copr.fedorainfracloud.org/coprs/eclipseo/espanso/) or use the Terra repo

## License

The build code in this repo (Containerfile, scripts, workflows, configs) is
licensed under the [Apache License 2.0](LICENSE). Some files carry their own terms:

- **Fonts** in `system_files/usr/share/fonts/` are under the SIL Open Font
  License. See the `OFL.txt` next to each family
- **Reif icon theme** (`build_files/vendor/`) is a modified version of
  [Kaze](https://github.com/2O48/Kaze), licensed under the GNU GPL v3.0 like
  Kaze itself. Its source is at [robmaurizio/reif](https://github.com/robmaurizio/reif)
- **The Firn name and branding** (the edelweiss mark, `branding/`, the Firn
  icons and wallpaper) aren't covered by the Apache License. All rights
  reserved. Apache-2.0 grants no trademark rights, so forks need their own name and look

<div align="center">
<br>
<img src="system_files/usr/share/icons/hicolor/scalable/apps/firn-small.svg" width="28" alt="">
<br>
<sub>Part of <b>maurizio.ooo</b></sub>
</div>

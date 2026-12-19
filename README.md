<div align="center">

<img src="system_files/usr/share/icons/hicolor/scalable/apps/firn.svg" width="120" alt="Firn logo: a snow cap and North Star above sage and blue strata in a rounded hexagon">

# Firn

**Solid ground, quietly ready.**

[![Build](https://github.com/robmaurizio/firn-linux/actions/workflows/build.yml/badge.svg)](https://github.com/robmaurizio/firn-linux/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/robmaurizio/firn-linux?label=release&color=22372C)](https://github.com/robmaurizio/firn-linux/releases)
[![Fedora Kinoite](https://img.shields.io/badge/base-Fedora%20Kinoite-22372C)](https://fedoraproject.org/atomic-desktops/kinoite/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-22372C)](LICENSE)

</div>

Firn is a custom [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/)
image. It's close to stock Kinoite with a short list of host packages, a few udev rules, a signed kernel module for OBS Studio and its own look.
Everything else lives in Flatpaks, distrobox and dotfiles so the image stays small and updates stay atomic.
The image is built daily around 5:00 US Central time.

![The Firn Nadelstreu wallpaper](system_files/usr/share/wallpapers/Firn/contents/images/3440x1440.png)

## What's in the image

| | |
| --- | --- |
| **Base** | `quay.io/fedora/fedora-kinoite`, unmodified apart from what's listed here |
| **Host packages** | CLI tools, distrobox, Syncthing, WireGuard tools, ddcutil, espanso and the pieces Claude Code and Cowork need for their sandbox and local VM. The full list is in [`packages.txt`](packages.txt) |
| **Hardware** | `v4l2loopback` for the OBS virtual camera, built and signed during the image build. udev rules for Solaar, Vial keyboards and Logitech Litra lights, plus `firn-litra`, which turns a Litra on while a real webcam is in use (the OBS Virtual Camera doesn't count) |
| **Look** | Four sage color schemes (Firn Edelweiss and Firn Tanne, light and dark, each with a neutral Schlicht variant), the Firn · Nadelstreu wallpaper (plus a holiday set: Stechpalme, Strohsterne, Lichterkette and Päckchen), and the Inter, Inter Tight, Jost and JetBrains Mono Nerd fonts |
| **Identity** | Shows up as `Firn {VERSION} (Fedora 45)` |
| **`firn-news`** | One summary of everything since the build you're running: important updates first (kernel, Plasma, Wayland, security-sensitive packages, v4l2loopback), then Firn's own changes. No sign-in needed |

Apps come from Flathub: [`flatpaks.txt`](flatpaks.txt) is the list
`scripts/post-install.sh` installs.

## Releases

A build publishes only when there's a change to upstream packages by Red Hat or the repo itself (by me).

- **Versions** are dates: `YY.MM.DD`
- **Release notes** open with the important updates (kernel, Plasma, Wayland
  and graphics, security-sensitive packages, v4l2loopback), then Firn's own
  changes (`packages.txt`, `flatpaks.txt`, commits), then the full package diff
- **Extra protection** around Fedora major version releases. The repo waits 28 days after the Kinoite team marks a new major version as stable. Builds of the previous version will continue until the time comes for Firn to switch. This should provide ample time for initial issues to be sorted before making the move.

## Using it

I build this for myself to have a hard-to-break, fresh, and reliable system that feels like home. It's shared as-is.
You can certainly try it; works great! Probably best to fork it though.

Run this command from the vanilla Kinoite image:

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

Then:

- Run `scripts/post-install.sh` as your user to add Flathub, install the apps, start the user services
- Pick a **Firn** scheme under System Settings › Colors & Themes › Colors, and **Firn · Nadelstreu** under both Wallpaper and Login Screen
- Run `firn-news` any time to see what changed before you update

After the first boot:

```bash
modinfo -F signer v4l2loopback            # module is present and signed
ls -l /dev/video10                         # OBS virtual camera
getcap "$(command -v espanso-wayland)"     # cap_dac_override=p
ddcutil detect                             # external monitors answer DDC/CI
```

## Fork it

Most of what makes Firn useful is the plumbing: the build script, the
daily schedule, the Fedora hold and the release notes. To make your own:

1. **Fork the repo** and edit `packages.txt`, `flatpaks.txt`, `system_files/`
   and the branding. Rename it so the image name follows.
2. **Make a module signing key** (never in git):

   ```bash
   mkdir -p keys
   podman run --rm -v "$PWD/keys:/out:Z" quay.io/fedora/fedora:45 bash -c \
     'dnf5 install -y akmods openssl && kmodgenca -a && \
      cp /etc/pki/akmods/private/private_key.priv /etc/pki/akmods/certs/public_key.der /out/'
   cp keys/public_key.der secureboot/public_key.der
   gh secret set AKMOD_SIGNING_KEY < keys/private_key.priv
   ```

   Keep `keys/private_key.priv` somewhere safe and offline. `keys/` is git-ignored.
3. **Run the workflow** from the Actions tab.

If you keep your image private, the machine needs a classic access token with only
`read:packages` (GH doesn't take any other kind of tokens), saved with
`sudo podman login --authfile /etc/ostree/auth.json ghcr.io` before rebasing.

### Repo layout

| Path | What it does |
| --- | --- |
| `Containerfile` | Starts from Kinoite and runs the build script |
| `build_files/build.sh` | Repos, packages, espanso capability, signed kernel module, fonts, branding |
| `packages.txt` | Host RPMs, one per line. Comments go on their own line |
| `flatpaks.txt` | Flathub apps for `post-install.sh` |
| `system_files/` | Copied into `/`: udev rules, module config, fonts, color schemes, wallpaper, `firn-news` |
| `secureboot/public_key.der` | Public half of the module signing key |
| `ci/` | Fedora hold state and the release-note watchlist |
| `scripts/ci/` | Version, Fedora hold and release-note scripts used by the workflow |
| `branding/` | Source SVGs for the Firn mark, plus the generators for the Nadelstreu, Stechpalme and holiday wallpapers (`branding/holiday/render.sh` re-renders the holiday set) |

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
- **Firn name and branding** (the Firn mark, `branding/`, the Firn
  icons and wallpaper) aren't covered by the Apache License. All rights
  reserved. Apache-2.0 grants no trademark rights. Forks need their own name and look.

<div align="center">
<br>
<img src="system_files/usr/share/icons/hicolor/scalable/apps/firn.svg" width="28" alt="">
<br>
</div>

# Kinoite custom image

A private, daily-built Fedora Kinoite image: stock Kinoite plus a short list of
host packages, a signed `v4l2loopback` module, and the udev rules for Solaar,
Vial and Litra. Everything else lives in Flatpaks, a distrobox, and your dotfiles.

Nothing in this repo has been test-built yet. The first CI run is the real test,
so expect to fix a package name or two (see "Likely first-run failures").

## Layout

| Path | What it does |
| --- | --- |
| `Containerfile` | Starts from `quay.io/fedora/fedora-kinoite` and runs the build script |
| `build_files/build.sh` | Repos, packages, espanso capability, 1Password, signed kernel module |
| `packages.txt` | Plain RPM list (comments allowed) |
| `flatpaks.txt` | Flatpak apps, installed per user by `scripts/post-install.sh` |
| `system_files/` | Copied into `/` in the image (udev rules, module config) |
| `secureboot/public_key.der` | Public half of your module signing key |
| `.github/workflows/build.yml` | Daily build, pushes to `ghcr.io` |

## One-time setup

### 1. Make a module signing key (on your machine, not in git)

```bash
mkdir -p keys
podman run --rm -v "$PWD/keys:/out:Z" quay.io/fedora/fedora:45 bash -c \
  'dnf5 install -y akmods openssl && kmodgenca -a && \
   cp /etc/pki/akmods/private/private_key.priv /etc/pki/akmods/certs/public_key.der /out/'
cp keys/public_key.der secureboot/public_key.der
```

Store `keys/private_key.priv` in 1Password. `keys/` is git-ignored.

### 2. Create the private repo and add the secret

```bash
gh repo create kinoite-image --private --source=. --push
gh secret set AKMOD_SIGNING_KEY < keys/private_key.priv
```

Then in GitHub billing settings, set a $0 budget for Actions and Packages so
nothing can ever charge you. Run the workflow once from the Actions tab.

### 3. Make a token for the machine to pull the private image

Create a classic personal access token with only `read:packages`. GHCR does not
support fine-grained tokens. Keep it in 1Password.

## Install on the machine

1. Install stock Fedora Kinoite (btrfs, LUKS) and boot it.
2. Authenticate to GHCR for rpm-ostree:

   ```bash
   sudo podman login --authfile /etc/ostree/auth.json ghcr.io
   ```

3. Rebase onto your image (replace the owner and name):

   ```bash
   rpm-ostree rebase ostree-unverified-registry:ghcr.io/OWNER/kinoite-image:latest
   systemctl reboot
   ```

4. Enroll the signing key so Secure Boot accepts the module, then reboot and
   follow the blue MOK screen:

   ```bash
   sudo mokutil --import /etc/pki/akmods/certs/public_key.der
   systemctl reboot
   ```

5. Run `scripts/post-install.sh` as your user, then restore dotfiles.

Image signing (cosign) is left out on purpose: it is a private image pulled over
authenticated TLS to one machine. Add it later if you want.

## Not in the image, by design

- **NinjaOne agent:** get the Linux installer from your console and install it
  by hand. Do not commit the installer or its org-specific filename.
- **Dev toolchain** (cmake, cargo, Qt and KF6 `-dev` packages): put these in a
  distrobox.
- **Claude Desktop:** keep installing it rootlessly under `~/.local`.
- **zsh, Ghostty, Klassy:** dropped for now.

## Checks after first boot

```bash
modinfo v4l2loopback | grep -E 'signer|filename'   # signed module present
ls -l /dev/video10                                  # OBS virtual camera node
getcap "$(command -v espanso-wayland)"              # cap_dac_override=p
ls -l /opt/1Password/1password                      # symlink resolves
udevadm test /sys/class/hidraw/hidraw0 2>&1 | grep -i uaccess
```

Then plug in the MX Master (Bolt/Bluetooth), Vial keyboard and Litra and confirm
each works, and confirm 3440x1440 at 100Hz in Display settings.

## Likely first-run failures

- **A package name that does not exist** in `packages.txt` (candidates:
  `solaar-udev`, `plasma-nm-openvpn`, `plasma-nm-openconnect`, `rsms-inter-fonts`).
  Fix the name and re-run.
- **1Password `%post` errors.** This RPM has broken ostree installs twice in 2026.
  Pin a known-good version or switch to the Flatpak until it is fixed upstream.
- **espanso COPR has no build for your Fedora version.** Check
  `copr.fedorainfracloud.org/coprs/eclipseo/espanso`, or use the Terra repo.
- **`kernel-devel-<ver>` not found.** The base image kernel can briefly be newer
  than what the mirrors carry. Re-run the build later.
- **Unsigned module error.** Check that the secret holds the full PEM block and
  that `secureboot/public_key.der` came from the same key pair.
- **Litra does not respond.** Adjust the product IDs in
  `system_files/usr/lib/udev/rules.d/70-litra.rules` and install whatever
  tool you use to drive it.

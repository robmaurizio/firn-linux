#!/usr/bin/bash
# Image build script. Runs once inside the Containerfile RUN step.
# Anything that fails here fails the CI build, so your desktop never sees it.
set -euo pipefail

CTX=/ctx
FEDORA=$(rpm -E %fedora)

KVER=""
for d in /usr/lib/modules/*/; do KVER=$(basename "$d"); done
[ -n "$KVER" ] || { echo "ERROR: no kernel found in /usr/lib/modules" >&2; exit 1; }
echo "Building for Fedora ${FEDORA}, kernel ${KVER}"

# ---------------------------------------------------------------------------
# 1. Repositories
# ---------------------------------------------------------------------------
dnf5 install -y dnf5-plugins \
    "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-${FEDORA}.noarch.rpm"

# espanso (unofficial COPR; also packaged in Terra if this one lags)
dnf5 -y copr enable eclipseo/espanso

# 1Password official repo
rpm --import https://downloads.1password.com/linux/keys/1password.asc
cat >/etc/yum.repos.d/1password.repo <<'EOF'
[1password]
name=1Password Stable Channel
baseurl=https://downloads.1password.com/linux/rpm/stable/$basearch
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://downloads.1password.com/linux/keys/1password.asc
EOF

# ---------------------------------------------------------------------------
# 2. Plain package list
# ---------------------------------------------------------------------------
grep -vE '^\s*(#|$)' "${CTX}/packages.txt" | xargs dnf5 install -y

# ---------------------------------------------------------------------------
# 3. espanso (Wayland build needs cap_dac_override to read input devices)
# ---------------------------------------------------------------------------
dnf5 install -y espanso espanso-wayland
ESPANSO_BIN=$(command -v espanso-wayland || true)
[ -n "$ESPANSO_BIN" ] || { echo "ERROR: espanso-wayland not found" >&2; exit 1; }
setcap "cap_dac_override+p" "$ESPANSO_BIN"
dnf5 -y copr disable eclipseo/espanso

# ---------------------------------------------------------------------------
# 4. 1Password (best effort: this RPM has broken ostree installs before)
#    If this step fails after a 1Password update, pin the version in the
#    dnf5 line below, or fall back to the Flatpak/distrobox until it is fixed.
# ---------------------------------------------------------------------------
# Fixed GIDs so file ownership survives image updates.
groupadd -f -g 1500 onepassword
groupadd -f -g 1600 onepassword-cli
# On ostree systems /opt -> /var/opt and /usr/local -> /var/usrlocal; make sure
# the targets exist so the package scriptlets don't trip over dangling links.
mkdir -p /var/opt /var/usrlocal/bin

dnf5 install -y 1password 1password-cli

# /var does not ship in the image, so relocate the app under /usr and
# recreate the /opt link at boot.
if [ -d /var/opt/1Password ]; then
    mv /var/opt/1Password /usr/lib/1Password
fi
printf 'L /opt/1Password - - - - /usr/lib/1Password\n' >/usr/lib/tmpfiles.d/onepassword.conf
printf 'g onepassword 1500\ng onepassword-cli 1600\n' >/usr/lib/sysusers.d/onepassword.conf

# ---------------------------------------------------------------------------
# 5. v4l2loopback kernel module, signed with YOUR key (OBS virtual camera)
# ---------------------------------------------------------------------------
[ -s /run/secrets/akmod_key ] || { echo "ERROR: akmod_key secret missing" >&2; exit 1; }
[ -s "${CTX}/secureboot/public_key.der" ] || { echo "ERROR: secureboot/public_key.der missing" >&2; exit 1; }

# Fedora 44+ refuses to build akmods as root, and the akmod package's %post
# scriptlet tries exactly that, which fails the whole dnf transaction. So:
# install the akmod package with scriptlets disabled, then build the kmod RPM
# ourselves as the unprivileged 'akmods' user and install the result.
dnf5 install -y akmods "kernel-devel-${KVER}"
dnf5 install -y --setopt=tsflags=noscripts akmod-v4l2loopback

install -Dm640 -g akmods /run/secrets/akmod_key /etc/pki/akmods/private/private_key.priv
install -Dm644 "${CTX}/secureboot/public_key.der" /etc/pki/akmods/certs/public_key.der

SRPM=""
for f in /usr/src/akmods/v4l2loopback-kmod-*.src.rpm; do SRPM=$f; done
[ -f "$SRPM" ] || { echo "ERROR: v4l2loopback kmod source RPM not found" >&2; exit 1; }

KMOD_OUT=/tmp/kmod-out
install -d -o akmods -g akmods "$KMOD_OUT"
cd /tmp
runuser -u akmods -- akmodsbuild --kernels "${KVER}" --outputdir "$KMOD_OUT" "$SRPM"
dnf5 install -y "${KMOD_OUT}"/kmod-v4l2loopback-*.rpm
depmod -a "${KVER}"

KO=$(find "/usr/lib/modules/${KVER}" -name 'v4l2loopback.ko*' | head -n1)
[ -n "$KO" ] || { echo "ERROR: v4l2loopback module was not built" >&2; exit 1; }
SIGNER=$(modinfo -F signer "$KO" || true)
[ -n "$SIGNER" ] || { echo "ERROR: v4l2loopback module is unsigned" >&2; exit 1; }
echo "v4l2loopback signed by: ${SIGNER}"

# The private key must never ship in the image.
rm -f /etc/pki/akmods/private/private_key.priv
dnf5 remove -y akmod-v4l2loopback akmods "kernel-devel-${KVER}"

# ---------------------------------------------------------------------------
# 6. JetBrainsMono Nerd Font
# ---------------------------------------------------------------------------
# Pinned: bump NERD_FONTS_VERSION and NERD_FONTS_SHA256 together.
# Get the new checksum with:
#   curl -fsSL <url> | sha256sum
NERD_FONTS_VERSION=v3.5.1
NERD_FONTS_SHA256=04d5e8f903693f9dd13e16f867e994834e681eb3c72c0d337a770dcda09010cf
FONT_DIR=/usr/share/fonts/jetbrains-mono-nerd
install -d "$FONT_DIR"
curl -fsSL -o /tmp/JetBrainsMono.tar.xz \
  "https://github.com/ryanoasis/nerd-fonts/releases/download/${NERD_FONTS_VERSION}/JetBrainsMono.tar.xz"
echo "${NERD_FONTS_SHA256}  /tmp/JetBrainsMono.tar.xz" | sha256sum -c - \
  || { echo "ERROR: JetBrainsMono.tar.xz checksum mismatch" >&2; exit 1; }
tar -xJf /tmp/JetBrainsMono.tar.xz -C "$FONT_DIR"
rm -f /tmp/JetBrainsMono.tar.xz
fc-cache -f "$FONT_DIR"


# ---------------------------------------------------------------------------
# 7. Firn: name, version, logo, brand fonts
#    Only NAME, VERSION, PRETTY_NAME, VARIANT and LOGO change, plus the standard
#    IMAGE_ID/IMAGE_VERSION fields. ID and VERSION_ID stay Fedora's so
#    toolbox, distrobox, Flatpak and scripts keep working.
# ---------------------------------------------------------------------------
: "${FIRN_VERSION:?ERROR: FIRN_VERSION is not set}"
OSR=$(readlink -f /usr/lib/os-release)
sed -i -E '/^(NAME|VERSION|PRETTY_NAME|VARIANT|LOGO|IMAGE_ID|IMAGE_VERSION)=/d' "$OSR"
cat >>"$OSR" <<EOF
# Firn: Solid ground, quietly ready.
NAME="Firn"
VERSION="${FIRN_VERSION} (Fedora ${FEDORA})"
PRETTY_NAME="Firn ${FIRN_VERSION} (Fedora ${FEDORA})"
VARIANT="Firn"
LOGO=firn
IMAGE_ID=firn
IMAGE_VERSION=${FIRN_VERSION}
EOF
# Fail the build if the edit didn't take or broke Fedora's identity.
(
  . /usr/lib/os-release
  [ "$ID" = fedora ] && [ "$VERSION_ID" = "$FEDORA" ] && [ "$NAME" = Firn ] && [ "$VERSION" = "${FIRN_VERSION} (Fedora ${FEDORA})" ] \
    && [ "$IMAGE_VERSION" = "$FIRN_VERSION" ] && [ "$LOGO" = firn ]
) || { echo "ERROR: os-release check failed" >&2; cat /usr/lib/os-release >&2; exit 1; }
echo "os-release: $(. /usr/lib/os-release; echo "$PRETTY_NAME")"

# System Settings > About this System reads this file, not os-release, for the
# logo. Fedora's copy points at its own logo. UseOSReleaseVersion shows VERSION
# ("26.12.05 (Fedora 45)") in the title instead of the bare VERSION_ID.
cat >/etc/xdg/kcm-about-distrorc <<'EOF'
[General]
LogoPath=/usr/share/icons/hicolor/scalable/apps/firn.svg
Variant=Solid ground, quietly ready.
Website=https://github.com/robmaurizio/kinoite-image/releases
UseOSReleaseVersion=true
EOF

for f in /usr/share/fonts/jost/Jost-Variable.ttf /usr/share/fonts/inter-tight/InterTight-Variable.ttf \
         /usr/share/icons/hicolor/scalable/apps/firn.svg /usr/share/wallpapers/Firn/metadata.json; do
  [ -s "$f" ] || { echo "ERROR: missing $f (system_files not copied?)" >&2; exit 1; }
done
fc-cache -f /usr/share/fonts/jost /usr/share/fonts/inter-tight
FAMILIES=$(fc-list : family)
grep -q 'Inter Tight' <<<"$FAMILIES" || { echo "ERROR: Inter Tight not registered" >&2; exit 1; }
grep -q 'Jost' <<<"$FAMILIES" || { echo "ERROR: Jost not registered" >&2; exit 1; }
if command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -f /usr/share/icons/hicolor || true
fi

# ---------------------------------------------------------------------------
# 7b. Kaze Next icon theme (vendored tarball; swap the file to update)
#     The tarball stores owner-only permissions, so fix ownership and modes
#     or nobody but root could read the icons.
# ---------------------------------------------------------------------------
KAZE_TARBALL=""
for f in "${CTX}"/build_files/vendor/Kaze-Next-*-theme.tar.gz; do KAZE_TARBALL=$f; done
[ -f "$KAZE_TARBALL" ] || { echo "ERROR: Kaze Next tarball not found in build_files/vendor" >&2; exit 1; }
echo "Installing $(basename "$KAZE_TARBALL")"
rm -rf /usr/share/icons/Kaze-Next
tar -xzf "$KAZE_TARBALL" -C /usr/share/icons --no-same-owner
[ -s /usr/share/icons/Kaze-Next/index.theme ] || { echo "ERROR: Kaze-Next/index.theme missing after extract" >&2; exit 1; }
chown -R -h root:root /usr/share/icons/Kaze-Next
find /usr/share/icons/Kaze-Next -type d -exec chmod 755 {} +
find /usr/share/icons/Kaze-Next -type f -exec chmod 644 {} +
BROKEN=$(find /usr/share/icons/Kaze-Next -xtype l | head -n 5)
[ -z "$BROKEN" ] || echo "WARNING: broken icon symlinks, e.g.: ${BROKEN}"
if command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -f /usr/share/icons/Kaze-Next || true
fi

# ---------------------------------------------------------------------------
# 8. Services
# ---------------------------------------------------------------------------
systemctl --global enable syncthing.service

# ---------------------------------------------------------------------------
# 9. Cleanup
# ---------------------------------------------------------------------------
dnf5 clean all
rm -rf /var/cache/* /var/log/* /var/tmp/* /var/usrlocal /var/lib/dnf /tmp/*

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
FONT_DIR=/usr/share/fonts/jetbrains-mono-nerd
install -d "$FONT_DIR"
curl -fsSL -o /tmp/JetBrainsMono.tar.xz \
  https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.tar.xz
tar -xJf /tmp/JetBrainsMono.tar.xz -C "$FONT_DIR"
rm -f /tmp/JetBrainsMono.tar.xz
fc-cache -f "$FONT_DIR"


# ---------------------------------------------------------------------------
# 7. Services
# ---------------------------------------------------------------------------
systemctl --global enable syncthing.service

# ---------------------------------------------------------------------------
# 8. Cleanup
# ---------------------------------------------------------------------------
dnf5 clean all
rm -rf /var/cache/* /var/log/* /var/tmp/* /var/usrlocal /var/lib/dnf /tmp/*

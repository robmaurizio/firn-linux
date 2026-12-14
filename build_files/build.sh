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
# 4. v4l2loopback kernel module, signed with YOUR key (OBS virtual camera)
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
# 5. JetBrainsMono Nerd Font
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
# 5b. litra-autotoggle: Litra lights follow the webcam
#     Not packaged for Fedora, so the upstream release binary is pinned here.
#     Bump LITRA_AUTOTOGGLE_VERSION and LITRA_AUTOTOGGLE_SHA256 together:
#       curl -fsSL <url> | sha256sum
#     Device access comes from udev/rules.d/70-litra.rules (uaccess), and the
#     user service from systemd/user/litra-autotoggle.service.
# ---------------------------------------------------------------------------
LITRA_AUTOTOGGLE_VERSION=v1.4.1
LITRA_AUTOTOGGLE_SHA256=6f4152fdc3b07c33aa15339eee7829abf59980125570523d958d16b3d20ce886
curl -fsSL -o /tmp/litra-autotoggle \
  "https://github.com/timrogers/litra-autotoggle/releases/download/${LITRA_AUTOTOGGLE_VERSION}/litra-autotoggle_${LITRA_AUTOTOGGLE_VERSION}_linux-amd64"
echo "${LITRA_AUTOTOGGLE_SHA256}  /tmp/litra-autotoggle" | sha256sum -c - \
  || { echo "ERROR: litra-autotoggle checksum mismatch" >&2; exit 1; }
install -Dm755 /tmp/litra-autotoggle /usr/bin/litra-autotoggle
rm -f /tmp/litra-autotoggle
# MIT requires the license to travel with the binary, so it ships in the image.
curl -fsSL -o /tmp/litra-autotoggle-LICENSE \
  "https://raw.githubusercontent.com/timrogers/litra-autotoggle/${LITRA_AUTOTOGGLE_VERSION}/LICENSE.md"
grep -q 'MIT License' /tmp/litra-autotoggle-LICENSE \
  || { echo "ERROR: litra-autotoggle license text not found" >&2; exit 1; }
install -Dm644 /tmp/litra-autotoggle-LICENSE /usr/share/licenses/litra-autotoggle/LICENSE
rm -f /tmp/litra-autotoggle-LICENSE
/usr/bin/litra-autotoggle --help >/dev/null \
  || { echo "ERROR: litra-autotoggle does not run (missing library?)" >&2; exit 1; }
[ -s /usr/lib/systemd/user/litra-autotoggle.service ] \
  || { echo "ERROR: litra-autotoggle user service missing" >&2; exit 1; }
[ -s /usr/lib/udev/rules.d/70-litra.rules ] \
  || { echo "ERROR: Litra udev rule missing" >&2; exit 1; }


# ---------------------------------------------------------------------------
# 6. Firn: name, version, logo, brand fonts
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
Website=https://github.com/robmaurizio/firn-linux/releases
UseOSReleaseVersion=true
EOF

# fastfetch: Firn's edelweiss logo and brand colours as the system default.
# /etc/xdg is only a fallback, so anyone's own ~/.config/fastfetch still wins.
install -Dm644 /usr/share/firn/fastfetch/config.jsonc /etc/xdg/fastfetch/config.jsonc
command -v fastfetch >/dev/null || { echo "ERROR: fastfetch not installed" >&2; exit 1; }
[ -s /usr/share/firn/fastfetch/logo.txt ] || { echo "ERROR: missing fastfetch logo" >&2; exit 1; }
python3 -m json.tool /etc/xdg/fastfetch/config.jsonc >/dev/null \
  || { echo "ERROR: fastfetch config is not valid JSON" >&2; exit 1; }
fastfetch --config /etc/xdg/fastfetch/config.jsonc --pipe >/dev/null \
  || { echo "ERROR: fastfetch rejected the Firn config" >&2; exit 1; }
fastfetch --list-config-paths 2>/dev/null | grep -q '/etc/xdg' \
  || echo "WARNING: fastfetch may not read /etc/xdg; run 'fastfetch --list-config-paths' to check" >&2

# Saal sound theme as the default. kwriteconfig6 adds the key to Fedora's
# /etc/xdg/kdeglobals without touching its other settings. It's only a default:
# anyone who picks another theme in System Settings keeps their choice.
SAAL=/usr/share/sounds/Saal
[ -s "$SAAL/index.theme" ] || { echo "ERROR: Saal sound theme missing" >&2; exit 1; }
SAAL_COUNT=$(find "$SAAL/stereo" -name '*.oga' | wc -l)
[ "$SAAL_COUNT" -ge 48 ] || { echo "ERROR: Saal has only ${SAAL_COUNT} sounds (expected 48)" >&2; exit 1; }
kwriteconfig6 --file /etc/xdg/kdeglobals --group Sound --key Theme Saal
[ "$(kreadconfig6 --file /etc/xdg/kdeglobals --group Sound --key Theme)" = Saal ] \
  || { echo "ERROR: Saal not set as the default sound theme" >&2; exit 1; }

# Application launcher: the edelweiss instead of the Fedora logo.
# Fedora's look-and-feel sets the launcher icon in small setup scripts that run
# when a launcher is first added. Appending our own writeConfig makes it win
# without depending on what Fedora's lines say. Existing launchers are handled
# once per user by plasma/shells/.../updates/firn-launcher-icon.js.
[ -s /usr/share/icons/hicolor/scalable/apps/firn-launcher.svg ] \
  || { echo "ERROR: missing firn-launcher icon" >&2; exit 1; }
LNF_SCRIPTS=/usr/share/plasma/look-and-feel/org.fedoraproject.fedora.desktop/contents/plasmoidsetupscripts
if [ -d "$LNF_SCRIPTS" ]; then
  for w in org.kde.plasma.kickoff org.kde.plasma.kicker org.kde.plasma.kickerdash; do
    f="$LNF_SCRIPTS/$w.js"
    [ -e "$f" ] || continue
    printf '\n// Firn: new application launchers get the edelweiss.\napplet.currentConfigGroup = ["General"];\napplet.writeConfig("icon", "firn-launcher");\n' >>"$(readlink -f "$f")"
  done
  grep -q firn-launcher "$LNF_SCRIPTS/org.kde.plasma.kickoff.js" \
    || { echo "ERROR: launcher icon not set in Fedora's kickoff setup script" >&2; exit 1; }
else
  echo "WARNING: Fedora look-and-feel not found; new launchers keep the stock icon" >&2
fi

# Firn splash screen (the edelweiss lockup) as the default. kwriteconfig6 adds
# to Fedora's /etc/xdg/ksplashrc rather than replacing it. If the splash ever
# misbehaves: System Settings > Colors & Themes > Splash Screen > None.
SPLASH=/usr/share/plasma/look-and-feel/ooo.maurizio.firn
for f in metadata.json contents/splash/Splash.qml contents/splash/images/edelweiss.svg; do
  [ -s "$SPLASH/$f" ] || { echo "ERROR: splash is missing $f" >&2; exit 1; }
done
kwriteconfig6 --file /etc/xdg/ksplashrc --group KSplash --key Engine KSplashQML
kwriteconfig6 --file /etc/xdg/ksplashrc --group KSplash --key Theme ooo.maurizio.firn
[ "$(kreadconfig6 --file /etc/xdg/ksplashrc --group KSplash --key Theme)" = ooo.maurizio.firn ] \
  || { echo "ERROR: Firn splash not set as the default" >&2; exit 1; }

for f in /usr/share/fonts/jost/Jost-Variable.ttf /usr/share/fonts/inter-tight/InterTight-Variable.ttf \
         /usr/share/icons/hicolor/scalable/apps/firn.svg /usr/share/wallpapers/Firn/metadata.json \
         /usr/share/color-schemes/FirnEdelweiss.colors /usr/share/color-schemes/FirnEdelweissSchlicht.colors \
         /usr/share/color-schemes/FirnTanne.colors /usr/share/color-schemes/FirnTanneSchlicht.colors; do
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
# 7. Services
# ---------------------------------------------------------------------------
systemctl --global enable syncthing.service
systemctl --global enable litra-autotoggle.service

# ---------------------------------------------------------------------------
# 8. Cleanup
# ---------------------------------------------------------------------------
dnf5 clean all
rm -rf /var/cache/* /var/log/* /var/tmp/* /var/usrlocal /var/lib/dnf /tmp/*

#!/usr/bin/bash
# Run once as your normal user after the first boot into the custom image.
# Safe to re-run.
set -euo pipefail

REPO_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

# Flathub (Fedora's default remote is filtered, so add the real one)
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo

grep -vE '^\s*(#|$)' "${REPO_DIR}/flatpaks.txt" | xargs flatpak install --user -y flathub

# Syncthing runs as a user service (enabled globally by the image)
systemctl --user enable --now syncthing.service

# espanso: register its user service (the binary already has its capability set)
espanso service register || true
systemctl --user enable --now espanso-wayland.service || true

# Reif's OBS tray icons: Flatpak OBS looks them up inside its own sandbox, which can't
# see /usr/share/icons, so copy them into the sandbox's hicolor theme. Then Plasma draws
# the Reif ring instead of the OBS logo. Restart OBS afterwards.
REIF=/usr/share/icons/Reif/scalable/status
if flatpak info --user com.obsproject.Studio >/dev/null 2>&1 && [ -f "$REIF/obs-tray.svg" ]; then
  OBS_ICONS="$HOME/.var/app/com.obsproject.Studio/data/icons/hicolor/scalable/status"
  mkdir -p "$OBS_ICONS"
  for n in obs-tray obs-tray-active obs-tray-paused; do cp -L "$REIF/$n.svg" "$OBS_ICONS/$n.svg"; done
fi

echo "Done. Remaining manual steps: pick Reif in System Settings > Colors & Themes > Icons, enroll the MOK key, add the printer, add dotfiles."

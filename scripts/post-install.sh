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

echo "Done. Remaining manual steps: enroll the MOK key, add the printer, restore dotfiles."

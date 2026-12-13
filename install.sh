#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(id -u)" == 0 ]]; then echo "Run as the regular audio user, not root." >&2; exit 1; fi
for cmd in python3 ffmpeg pw-play wpctl bluetoothctl systemctl; do command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }; done
units="$HOME/.config/systemd/user"
lib="$HOME/.local/lib/owntone-echo"
cfg="$HOME/.config/owntone-echo"
mkdir -p "$units" "$lib" "$cfg"
# Refuse to overwrite an active or installed custom setup.
for f in systemd/*; do
  dst="$units/${f##*/}"
  if [[ -e "$dst" || -L "$dst" ]]; then
    echo "Existing unit $dst; back it up, stop/disable it and move it aside first." >&2
    exit 1
  fi
done
install -m 644 scripts/*.py "$lib/"
install -m 755 scripts/echo-audio.sh "$lib/"
install -m 644 systemd/* "$units/"
if [[ ! -e "$cfg/settings.env" ]]; then
  install -m 600 config/settings.env.example "$cfg/settings.env"
fi
systemctl --user daemon-reload
echo "Installed templates. Edit $cfg/settings.env and follow INSTALL.md before enabling services."

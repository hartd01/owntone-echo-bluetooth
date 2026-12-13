#!/usr/bin/env bash
set -euo pipefail
if [[ "$(id -u)" == 0 ]]; then echo "Run as the regular audio user." >&2; exit 1; fi
cd "$(dirname "$0")"
systemctl --user disable --now echo-reconnect.timer echo-volume-sync.service || true
systemctl --user stop echo-reconnect.service echo-audio.service || true
# Remove only unchanged repository-installed files; preserve customized ones.
for f in systemd/*; do
  dst="$HOME/.config/systemd/user/${f##*/}"
  if cmp -s "$f" "$dst"; then rm -- "$dst"; elif [[ -e "$dst" ]]; then echo "Preserving modified $dst"; fi
done
for f in scripts/*; do
  dst="$HOME/.local/lib/owntone-echo/${f##*/}"
  if cmp -s "$f" "$dst"; then rm -- "$dst"; elif [[ -e "$dst" ]]; then echo "Preserving modified $dst"; fi
done
systemctl --user daemon-reload
echo "Local settings retained. Follow UNINSTALL.md for optional FIFO and WirePlumber rollback."

#!/usr/bin/env bash
set -euo pipefail
: "${ECHO_MAC:?Missing ECHO_MAC}"
: "${ECHO_FIFO:?Missing ECHO_FIFO}"
gain="${ECHO_GAIN_DB:-12}"
[[ "$gain" =~ ^-?[0-9]+([.][0-9]+)?$ ]] || exit 2
test -p "$ECHO_FIFO"
prefix="bluez_output.${ECHO_MAC^^}"
prefix="${prefix//:/_}."
target="$(wpctl status -n | awk -v p="$prefix" 'index($0,"Sinks:"){s=1;next} s && /[├└]─/ && /:$/ {s=0} s {for(i=1;i<=NF;i++) if(index($i,p)==1){print $i;exit}}')"
test -n "$target"
# This pipeline runs only while requested by the controller.
ffmpeg -hide_banner -loglevel error -f s16le -ar 44100 -ac 2 \
  -i "$ECHO_FIFO" -af "volume=${gain}dB,alimiter=limit=0.8:level=false" \
  -f s16le -c:a pcm_s16le - | \
  pw-play --target="$target" --rate=44100 --channels=2 --format=s16 -

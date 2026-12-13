# Troubleshooting

## Echo paired but Dummy Output only

Inspect the user WirePlumber logs and Bluetooth daemon logs. The original machine had both GDM and regular-user WirePlumber processes, with "Address already in use" and "RegisterProfile() failed: org.bluez.Error.NotPermitted". The per-user logind override plus disabling GDM Bluetooth management resolved the conflict. These errors alone do not prove the cause. See INSTALL.md for the version-specific fix.

## Playback timer advances but no sound

Check Bluetooth and audio graph:

```sh
wpctl status -n
systemctl --user status echo-audio.service --no-pager
sudo fuser -v /opt/owntone/cache/echo-audio.fifo
journalctl --user -u echo-audio.service -n 40 --no-pager
```

Confirm a single reader and OwnTone writer. Verify the sink and stream are not muted using wpctl get-volume with their actual IDs. Test direct audio with a tone and normal music. The original ambience recording was initially nearly inaudible, although a 5-second capture had nonzero RMS. Increasing speaker volume and adding 12 dB software gain with a limiter fixed the perceived loudness. Do not assume the audio format or Bluetooth link is broken just because quiet ambience is inaudible.

For an optional raw capture, first stop the timer and audio bridge so there is only one reader, select the Echo in OwnTone and play:

```sh
timeout 8s head -c 882000 /opt/owntone/cache/echo-audio.fifo > /tmp/echo-capture.raw
ffmpeg -y -f s16le -ar 44100 -ac 2 -i /tmp/echo-capture.raw /tmp/echo-capture.wav
```

882000 bytes is five seconds of 44.1 kHz 16-bit stereo PCM. Pause OwnTone, reconnect Bluetooth manually if needed, and test the capture with pw-play. Restore the timer afterwards.

## OwnTone volume slider does nothing

FIFO output does not implement native Bluetooth volume control. Check /api/outputs for the selected Echo and verify the volume changes when moving the slider. Confirm output ID, name and MAC in settings.env. Check:

```sh
journalctl --user -u echo-volume-sync.service -n 40 --no-pager
```

Volume sync is one-way; Alexa volume changes are not reflected in OwnTone. Gain applies only to the Echo bridge. To change gain, edit settings.env and restart the bridge while the Echo is playing, or pause/resume.

## Echo fails to connect or disconnect

```sh
journalctl --user -u echo-reconnect.service -n 50 --no-pager
systemctl --user list-timers --all
curl -fsS http://127.0.0.1:3689/api/player
curl -fsS http://127.0.0.1:3689/api/outputs
```

The controller requires state "play" and selected=true for the configured FIFO. Check that the Echo is not occupied by a different Bluetooth source. Pair/trust again only if the saved pairing is missing. Reconnection can take several seconds.

## After reboot or upgrade

Confirm lingering, enabled timer/volume service, Docker restart policy, media mounts, saved pairing, and actual playback. The original test verified startup status and idle disconnection after reboot; audible post-reboot playback was not separately confirmed.

WirePlumber 0.5+ changed configuration format. Review and migrate the 0.4 Lua overrides before a distribution upgrade. Do not upgrade the working host solely for this project.

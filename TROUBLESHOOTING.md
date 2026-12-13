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

## Bluetooth connection fails after reboot

Observed on Ubuntu 24.04 with BlueZ 5.72-0ubuntu5.8 and an Intel Bluetooth adapter. Pairing, trust, firmware initialization and A2DP endpoint registration survived reboot, but connect requests timed out or returned `br-connection-unknown`. Restarting Bluetooth and WirePlumber did not reliably restore connectivity. Power-cycling the adapter restored the connection and the PipeWire sink. The underlying cause has not been conclusively identified.

Pause OwnTone and stop the timer and controller before manual recovery. This power cycle disconnects **all** devices on the selected Bluetooth adapter; do not perform it while other Bluetooth devices are in use.

```sh
systemctl --user stop echo-reconnect.timer
systemctl --user stop echo-reconnect.service
systemctl --user stop echo-audio.service
bluetoothctl power off
sleep 5
bluetoothctl power on
sleep 3
bluetoothctl --timeout 30 connect AA:BB:CC:DD:EE:FF
bluetoothctl info AA:BB:CC:DD:EE:FF
wpctl status -n
```

Replace the example address with your Echo's MAC. Verify Connected: yes and the corresponding PipeWire sink. Restore the timer while playback is paused; the controller should release Bluetooth. Select the Echo and test play/pause repeatedly.

BlueZ 5.72 on the tested host does not accept a profile as a second argument to bluetoothctl connect. A direct Device1.ConnectProfile call also failed with br-connection-unknown before the power cycle. No re-pairing or package downgrade was necessary. Automatic adapter resets are intentionally not implemented.

## Audio bridge hangs when playback is paused

The original service could remain deactivating while FFmpeg was blocked reading the FIFO, causing the controller's 20-second stop command to time out before disconnecting Bluetooth. The packaged service now includes:

```ini
[Service]
TimeoutStopSec=5s
KillMode=control-group
SendSIGKILL=yes
```

For existing installations, create a drop-in instead of replacing a customized unit:

```sh
systemctl --user stop echo-reconnect.timer
systemctl --user stop echo-reconnect.service
mkdir -p ~/.config/systemd/user/echo-audio.service.d
cat > ~/.config/systemd/user/echo-audio.service.d/shutdown.conf <<'EOF'
[Service]
TimeoutStopSec=5s
KillMode=control-group
SendSIGKILL=yes
EOF
systemctl --user daemon-reload
systemctl --user stop echo-audio.service
systemctl --user reset-failed echo-audio.service
systemctl --user start echo-reconnect.timer
```

If the old stop job remains stuck, use `systemctl --user kill --signal=SIGKILL echo-audio.service` to terminate only the bridge's processes, then stop the service and reset its failed state. A nonzero exit or forced shutdown in the logs can be expected if the FIFO reader cannot exit gracefully; do not kill unrelated FFmpeg processes.

After recovery, verify that the bridge is inactive and the Echo disconnected while paused. Test repeated play/pause from OwnTone. Both automatic connection and disconnection, including audible playback, were confirmed on the original machine after the adapter recovery and shutdown fix. A fresh reboot without manual intervention still needs validation.

## After reboot or upgrade

Confirm lingering, enabled timer/volume service, Docker restart policy, media mounts, saved pairing, and actual playback. The original test verified startup status and idle disconnection after reboot. Audible playback and repeated on-demand operation were restored after the adapter power cycle and shutdown fix; a fresh unattended reboot remains unverified.

WirePlumber 0.5+ changed configuration format. Review and migrate the 0.4 Lua overrides before a distribution upgrade. Do not upgrade the working host solely for this project.

# OwnTone Echo Bluetooth

Use an Amazon Echo Dot Max as a selectable OwnTone speaker on a Linux host, without replacing the existing OwnTone Docker image or interfering with native AirPlay outputs.

## Features

- OwnTone FIFO output → FFmpeg (+12 dB gain, peak limiter) → PipeWire → Bluetooth A2DP.
- On-demand connection: connect only when the Echo output is selected and OwnTone is playing; release on pause, stop or deselection.
- One-way synchronization of the Echo's OwnTone volume slider to its PipeWire sink.
- User systemd services with lingering enabled; no SSH terminal required.
- No cloud skill, public HTTP endpoint, subscription or additional hardware required.

## Tested baseline

The original setup was tested on Ubuntu 24.04 LTS, PipeWire 1.0.5, WirePlumber 0.4.17, Docker-hosted OwnTone, Intel Bluetooth and an Echo Dot Max. Direct audio, live FIFO playback, amplification, volume synchronization and on-demand connection/disconnection worked on that machine. Following a reboot, Docker, the timer and volume service were active and the Echo remained disconnected while idle. Post-reboot Bluetooth reconnection initially failed; power-cycling the adapter restored connectivity. A five-second shutdown timeout resolved a second issue with a stuck FIFO audio bridge. Audible playback and automatic play/pause connection and disconnection were confirmed afterward. A fresh unattended reboot with the fix remains unverified. See [Troubleshooting](TROUBLESHOOTING.md).

This repository generalizes that configuration into reusable templates and scripts. The packaged installer and additional error-handling changes have not been run on the original server. Review and test before installing, particularly on a different distribution or WirePlumber version.

## Quick start

1. Read [INSTALL.md](INSTALL.md). Pair the Echo and verify direct PipeWire playback.
2. Configure the shared FIFO and OwnTone output, using [config/owntone-fifo.conf](config/owntone-fifo.conf).
3. Run `bash install.sh` as the regular Linux audio user to install the user services and a local settings file. Edit the settings as instructed; enable the services only after checking the device identifiers.
4. Select Echo Dot Max in OwnTone, press Play, and adjust its slider. Pause to release Bluetooth.

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) and [UNINSTALL.md](UNINSTALL.md).

## Architecture

```text
OwnTone Docker (existing)
  |-- AirPlay 2 ---------> HomePod / Apple TV (unchanged)
  |
  +-- FIFO PCM ----------> FFmpeg gain + limiter
                            |
                            +--> PipeWire --> Bluetooth Echo

OwnTone local API --> on-demand controller --> Bluetooth + audio service
                  --> volume sync ---------> Echo sink only
```

## Caveats

- Bluetooth startup can take several seconds; initial audio may be missed.
- Bluetooth and AirPlay are not guaranteed to play in sync.
- Gain is applied to all audio routed through the Echo bridge, not just ambience. Start with a low speaker volume when playing music.
- The volume sync is one-way; Alexa volume changes do not update the OwnTone slider.
- The on-demand controller intentionally releases the server's Echo Bluetooth connection while idle; it does not call any playback-start API.
- Repeat mode is controlled by OwnTone. If repeat is enabled, playback can continue until paused.
- WirePlumber 0.5+ uses a different configuration format; do not copy the included 0.4 Lua files into a newer release without reviewing its documentation.

## References

- [OwnTone documentation](https://owntone.github.io/owntone-server/)
- [OwnTone source code](https://github.com/owntone/owntone-server)
- [PipeWire](https://pipewire.org/)
- [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/)
- [FFmpeg audio filters](https://ffmpeg.org/ffmpeg-filters.html)

Independent community configuration; not affiliated with Amazon or OwnTone.

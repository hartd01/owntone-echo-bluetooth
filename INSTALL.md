# Installation

This guide assumes Ubuntu 24.04, WirePlumber 0.4.x, an existing healthy OwnTone Docker container named `owntone`, and a regular Linux user who will run the audio services. Do not run the user service commands with sudo. Substitute your own paths and device IDs. If migrating an existing custom setup, back up its service files and scripts first and stop the old timer/bridge before installing.

## 1. Check prerequisites

```sh
bluetoothctl list
bluetoothctl show
rfkill list
systemctl is-active bluetooth
wpctl status -n
wireplumber --version
command -v ffmpeg pw-play python3
sudo docker inspect owntone --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
```

If missing on Ubuntu 24.04, install needed packages: `sudo apt install bluez pipewire pipewire-pulse wireplumber libspa-0.2-bluetooth ffmpeg python3`. Review apt's proposed changes first; do not install standalone PulseAudio over an existing PipeWire stack.

## 2. Pair the Echo

Say "Alexa, pair Bluetooth". Run `bluetoothctl`, then enter commands one at a time:

```text
agent on
default-agent
power on
pairable on
scan on
```

Locate the Echo's MAC address. Substitute it for the example address below.

```text
pair AA:BB:CC:DD:EE:FF
trust AA:BB:CC:DD:EE:FF
connect AA:BB:CC:DD:EE:FF
scan off
pairable off
info AA:BB:CC:DD:EE:FF
exit
```

Accept A2DP and AVRCP authorization prompts for your Echo. Verify Paired, Trusted, Connected are yes.

## 3. Resolve the headless Bluetooth issue if necessary

If `wpctl status` lists only Dummy Output despite a connected Echo, inspect `journalctl --user -u wireplumber`, `sudo journalctl -u bluetooth`, and `loginctl list-sessions`. On the tested machine, the GDM login session was competing for Bluetooth profiles.

**Only for WirePlumber 0.4.x**, from the repository root:

```sh
mkdir -p ~/.config/wireplumber/bluetooth.lua.d
cp -n config/wireplumber-user.lua ~/.config/wireplumber/bluetooth.lua.d/80-disable-logind.lua
systemctl --user restart wireplumber
```

If GDM is present and competing, temporarily stop it (this logs out any local graphical sessions; do not do this if someone is using the desktop). Preserve any existing overrides.

```sh
sudo systemctl stop gdm3
gdm_home=$(getent passwd gdm | cut -d: -f6)
test -n "$gdm_home"
sudo -u gdm mkdir -p "$gdm_home/.config/wireplumber/bluetooth.lua.d"
sudo -u gdm tee "$gdm_home/.config/wireplumber/bluetooth.lua.d/80-disable-bluetooth.lua" < config/wireplumber-gdm.lua
systemctl --user restart wireplumber
bluetoothctl disconnect AA:BB:CC:DD:EE:FF
bluetoothctl connect AA:BB:CC:DD:EE:FF
wpctl status -n
sudo systemctl start gdm3
```

Verify the Echo is still listed after GDM restarts. The override affects only GDM, not the existing AirPlay devices. Do not use these Lua snippets with WirePlumber 0.5 or later.

## 4. Verify direct audio

Generate a quiet 3-second test tone and play it through the Echo (substitute the exact node name from wpctl):

```sh
ffmpeg -y -f lavfi -i 'sine=frequency=440:duration=3' -af volume=0.25 /tmp/echo-test.wav
pw-play --target=bluez_output.AA_BB_CC_DD_EE_FF.1 /tmp/echo-test.wav
```

Start with moderate volume. If you hear the tone, test a regular music file too. Quiet nature recordings may need more gain.

## 5. Add the FIFO to the existing container

The tested container had these bind mounts:

| Host | Container |
| --- | --- |
| /opt/owntone/config | /etc/owntone |
| /opt/owntone/cache | /var/cache/owntone |
| User's media directory | /srv/media (read-only) |

It uses host networking, and the OwnTone process UID/GID matches the Linux audio user. Check your own settings; no replacement of the container is necessary if the cache mount already exists.

```sh
sudo mkfifo -m 660 /opt/owntone/cache/echo-audio.fifo
sudo chown "$(id -u):$(id -g)" /opt/owntone/cache/echo-audio.fifo
sudo docker exec owntone ls -l /var/cache/owntone/echo-audio.fifo
sudo cp -a /opt/owntone/config/owntone.conf "/opt/owntone/config/owntone.conf.bak-$(date +%Y%m%d-%H%M%S)"
```

If the FIFO already exists, verify it with `test -p` instead of recreating it. Check that the container's OwnTone process can read/write it. Never create a regular file in place of the pipe.

Inspect the config and add the contents of `config/owntone-fifo.conf` **once**, outside other sections. Adapt the container path if your mount differs. Restart only OwnTone:

```sh
sudo docker restart owntone
sudo docker logs --tail 40 owntone
curl -fsS http://127.0.0.1:3689/api/outputs | python3 -m json.tool
curl -fsS http://127.0.0.1:3689/api/player | python3 -m json.tool
```

Record the Echo output ID and name; do not assume ID 100 for all deployments. Verify the slider changes the API volume. OwnTone FIFO uses 44.1 kHz signed 16-bit stereo PCM in the tested build.

## 6. Install the user services

From the cloned repository:

```sh
bash install.sh
nano ~/.config/owntone-echo/settings.env
```

Set the actual MAC, output ID/name, FIFO host path, API URL and gain. Default gain is +12 dB, with a limiter; use 0 dB for ordinary music initially. Keep settings local and untracked.

Pause OwnTone. If replacing an earlier setup, stop and disable the old echo-reconnect.timer, echo-volume-sync.service and echo-audio.service before enabling the new versions. Do not run two FIFO readers.

```sh
sudo loginctl enable-linger "$(id -un)"
systemctl --user daemon-reload
systemctl --user enable --now echo-volume-sync.service echo-reconnect.timer
systemctl --user status echo-reconnect.timer echo-volume-sync.service --no-pager
```

Do not enable echo-audio.service directly: the controller starts/stops it only on demand.

## 7. Validate

- With OwnTone paused, the Echo is disconnected.
- Select only Echo and press Play; allow several seconds for connection.
- Confirm audible playback, then adjust the Echo slider.
- Pause; confirm disconnect. Resume and test again.
- Select an AirPlay speaker only; ensure it works independently.
- Reboot when convenient with OwnTone paused, and repeat all tests without starting a manual bridge.

```sh
loginctl show-user "$(id -un)" -p Linger
systemctl --user is-active echo-reconnect.timer echo-volume-sync.service
systemctl --user status echo-audio.service --no-pager
wpctl status -n
sudo docker ps
```

The bridge is expected to be inactive while idle. No playback-start requests are sent by these scripts.

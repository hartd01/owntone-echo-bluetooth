#!/usr/bin/env python3
"""One-shot controller; never starts playback in OwnTone."""
import time
from echo_common import MAC, api, output, run, sink, set_volume

SERVICE = "echo-audio.service"

def main():
    echo = output()
    wanted = bool(echo and echo["selected"] and api("player")["state"] == "play")
    connected = "Connected: yes" in run("bluetoothctl", "info", MAC).stdout
    if not wanted:
        run("systemctl", "--user", "stop", SERVICE)
        if connected:
            run("bluetoothctl", "disconnect", MAC)
            print("Echo released: playback inactive.")
        return
    if not connected:
        run("systemctl", "--user", "stop", SERVICE)
        print("Connecting Echo for OwnTone playback...")
        run("bluetoothctl", "connect", MAC, timeout=20)
        time.sleep(2)
    device = sink()
    if not device:
        run("systemctl", "--user", "stop", SERVICE)
        return
    # Recheck intent after potentially slow Bluetooth connection.
    echo = output()
    if not echo or not echo["selected"] or api("player")["state"] != "play":
        run("systemctl", "--user", "stop", SERVICE)
        run("bluetoothctl", "disconnect", MAC, check=False)
        return
    if run("systemctl", "--user", "is-active", SERVICE, check=False).stdout.strip() != "active":
        set_volume(device, echo["volume"])
        run("systemctl", "--user", "start", SERVICE)
        print("Echo audio bridge started.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # API failure must not start a new stream. Stop the bridge on failure.
        run("systemctl", "--user", "stop", SERVICE, check=False)
        print(f"Echo controller: {exc}", flush=True)
        raise SystemExit(1)

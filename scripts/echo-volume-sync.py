#!/usr/bin/env python3
"""Mirror OwnTone output volume to the Echo sink only."""
import time
from echo_common import api, output, sink, set_volume

last = None
last_error = None
while True:
    try:
        echo = output()
        device = sink() if echo and echo["selected"] and api("player")["state"] == "play" else None
        if device:
            volume = max(0, min(100, int(echo["volume"])))
            current = (device, volume)
            if last != current:
                set_volume(device, volume)
                print(f"Echo volume set to {volume}%", flush=True)
                last = current
        else:
            last = None
        last_error = None
    except Exception as exc:
        last = None
        if str(exc) != last_error:
            print(f"Volume sync: {exc}", flush=True)
            last_error = str(exc)
    time.sleep(1)

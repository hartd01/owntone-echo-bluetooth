"""Shared helpers for OwnTone Echo services (Python standard library only)."""
import json
import os
import re
import subprocess
import urllib.request

MAC = os.environ["ECHO_MAC"].upper()
if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", MAC):
    raise ValueError("Invalid ECHO_MAC")
PREFIX = "bluez_output." + MAC.replace(":", "_") + "."
API = os.environ.get("OWNTONE_API", "http://127.0.0.1:3689/api/").rstrip("/") + "/"
OUTPUT_ID = os.environ.get("ECHO_OUTPUT_ID", "100")
OUTPUT_NAME = os.environ.get("ECHO_OUTPUT_NAME", "Echo Dot Max")

def run(*args, check=True, timeout=15):
    return subprocess.run(args, capture_output=True, text=True,
                          check=check, timeout=timeout)

def api(endpoint):
    with urllib.request.urlopen(API + endpoint, timeout=3) as response:
        return json.load(response)

def output():
    return next((o for o in api("outputs")["outputs"]
                 if str(o["id"]) == OUTPUT_ID
                 and o["name"] == OUTPUT_NAME
                 and o["type"] == "fifo"), None)

def sink():
    status = run("wpctl", "status", "-n").stdout
    # Match only the Sinks section, not a similarly named stream.
    in_sinks = False
    for line in status.splitlines():
        if "Sinks:" in line:
            in_sinks = True
            continue
        if in_sinks and re.search(r"(?:├─|└─)\s+[^:]+:", line):
            break
        if in_sinks:
            m = re.search(r"(\d+)\.\s+(" + re.escape(PREFIX) + r"\S+)", line)
            if m:
                return m.group(1), m.group(2)
    return None

def set_volume(device, value):
    volume = max(0, min(100, int(value)))
    run("wpctl", "set-volume", device[0], str(volume) + "%")

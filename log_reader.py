"""Reads watchdog.log and turns each line into a dictionary that the window can use."""
import re
from datetime import datetime, timedelta

CHECKS = ("GOOD", "BAD", "IGNORE")      # lines that are the result of a check
MINUTES_WITHOUT_DATA = 15               # after this, the last check is no longer the current status


def find_number(name, text):
    """The number written after a word: find_number("latency", "loss 0%, latency 63 ms") -> 63.0"""
    m = re.search(rf"\b{name} ([\d.]+)", text)
    return float(m.group(1)) if m else None


def find_band(text):
    """'5 GHz' if the text has 'Wi-Fi 5 GHz'; None if it does not."""
    m = re.search(r"Wi-Fi ([\d.]+ GHz)", text)
    return m.group(1) if m else None


def parse_line(line):
    """Turns a line of the log (without its date) into a dictionary."""
    parts = line.split("|")
    text = parts[0]
    text = text.strip()
    words = text.split()
    kind = words[0]
    latency = find_number("latency", text)
    loss = find_number("loss", text)
    download = find_number("download", text)
    band = find_band(line)
    return {
        "kind": kind,
        "text": text,
        "loss": loss,
        "latency": latency,
        "download": download,
        "band": band,
    }


def read_log(paths, since):
    """Entries of the log files from a given moment on, oldest first."""
    entries = []
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue    # the file does not exist yet
        for line in lines:
            try:
                moment = datetime.fromisoformat(line[:19])
            except ValueError:
                continue    # not a line of the log
            if moment >= since and line[19:].strip():
                entries.append({"time": moment, **parse_line(line[19:].strip())})
    return entries


def last_check(entries):
    """The most recent check, or None."""
    return next((e for e in reversed(entries) if e["kind"] in CHECKS), None)


def last_measured(entries, name):
    """The most recent entry that has a value, for example "latency"; None if there is none."""
    return next((e for e in reversed(entries) if e[name] is not None), None)


def current_status(entries, now):
    """'good', 'bad', 'ignore', 'restarting' or 'no_data'"""
    check = last_check(entries)
    limit = now - timedelta(minutes=MINUTES_WITHOUT_DATA)
    for e in reversed(entries):
        if e is check or e["time"] < limit:
            break
        if e["kind"] == "RESTART":
            return "restarting"
    if check is None or check["time"] < limit:
        return "no_data"
    return check["kind"].lower()

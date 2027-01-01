"""Tests of the log reader. They use sample lines, not the real log."""
from datetime import datetime, timedelta

import pytest

from log_reader import current_status, find_number, last_check, last_measured, parse_line, read_log

HOME = "  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms"
NOW = datetime(2026, 12, 30, 20, 20)


def entry(kind, minutes_ago):
    return {"kind": kind, "time": NOW - timedelta(minutes=minutes_ago)}


# ---------- parse_line: from text to dictionary ----------
def test_parse_line_with_every_value():
    line = "GOOD    loss 0%, latency 63 ms, download 19.4 Mbps" + HOME
    assert parse_line(line) == {
        "kind": "GOOD",
        "text": "GOOD    loss 0%, latency 63 ms, download 19.4 Mbps",
        "loss": 0,
        "latency": 63,
        "download": 19.4,
        "band": "5 GHz",
    }


def test_parse_line_without_speed_test():
    result = parse_line("BAD     loss 20%, latency 135 ms  (1/3)" + HOME)
    assert result["kind"] == "BAD"
    assert result["loss"] == 20
    assert result["download"] is None


def test_parse_line_of_a_restart():
    result = parse_line("RESTART under way: the router has stopped answering")
    assert result["kind"] == "RESTART"
    assert result["text"] == "RESTART under way: the router has stopped answering"
    assert result["latency"] is None
    assert result["band"] is None


def test_loss_at_home_is_not_internet_loss():
    result = parse_line("GOOD    network in use at 5.1 Mbps  | Wi-Fi 2.4 GHz, router 5 ms (loss 10%)")
    assert result["loss"] is None
    assert result["band"] == "2.4 GHz"


# ---------- read_log ----------
def test_read_log_joins_files_and_skips_what_is_not_valid(tmp_path):
    old, new = tmp_path / "watchdog.previous.log", tmp_path / "watchdog.log"
    old.write_text("2026-12-28 10:00:00  GOOD    loss 0%, latency 50 ms\n"
                   "2026-12-30 10:00:00  GOOD    loss 0%, latency 60 ms\n", encoding="utf-8")
    new.write_text("half a line\n\n2026-12-30 10:05:00  BAD     no internet  (1/3)\n", encoding="utf-8")
    entries = read_log([old, tmp_path / "missing.log", new], NOW - timedelta(hours=24))
    assert [e["kind"] for e in entries] == ["GOOD", "BAD"]
    assert entries[0]["time"] == datetime(2026, 12, 30, 10, 0)


# ---------- current_status ----------
@pytest.mark.parametrize("entries, expected", [
    ([], "no_data"),
    ([entry("GOOD", 4)], "good"),
    ([entry("GOOD", 9), entry("BAD", 4)], "bad"),
    ([entry("GOOD", 4), entry("WARNING", 3)], "good"),
    ([entry("GOOD", 40)], "no_data"),
    ([entry("BAD", 2), entry("RESTART", 1)], "restarting"),
    ([entry("RESTART", 14), entry("GOOD", 3)], "good"),
    ([entry("BAD", 41), entry("RESTART", 40)], "no_data"),
])
def test_current_status(entries, expected):
    assert current_status(entries, NOW) == expected


def test_last_check_ignores_warnings():
    entries = [entry("GOOD", 9), entry("WARNING", 4)]
    assert last_check(entries) is entries[0]


def test_find_number_reads_the_traffic_of_a_busy_network():
    assert find_number("in use at", "GOOD    network in use at 11.5 Mbps") == 11.5
    assert find_number("in use at", "GOOD    loss 0%, latency 63 ms") is None


def test_last_measured_skips_entries_without_the_value():
    entries = [{"latency": 60.0}, {"latency": 63.0}, {"latency": None}]
    assert last_measured(entries, "latency") is entries[1]
    assert last_measured([{"latency": None}], "latency") is None

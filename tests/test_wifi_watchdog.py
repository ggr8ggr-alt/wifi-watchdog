"""Tests of the logic: they do not touch the network, the router or Windows."""
import json
import re

import pytest

import wifi_watchdog as ww
from messages import MESSAGES


def make_result(router=0, loss=0, latency=90, traffic=0.1, mbps=None):
    """Builds a sample measurement with the same shape measure() returns."""
    return {"router": (router, 5), "internet": (loss, latency),
            "traffic": traffic, "mbps": mbps, "band": "5 GHz",
            "home": {"gateway": (0, 3), "router": (0, 5)}}


# ---------- reading what Windows answers ----------
def test_ping_counts_only_real_replies():
    text = ("Reply from 1.1.1.1: bytes=32 time=80ms TTL=57\n"
            "Request timed out.\n"
            "Respuesta desde 1.1.1.1: bytes=32 tiempo=100ms TTL=57\n"
            "Tiempo de espera agotado para esta solicitud.\n")
    assert ww.read_ping(text, 4) == (50, 90)


def test_ping_without_replies():
    assert ww.read_ping("Request timed out.\n", 4) == (100, None)


def test_read_ssids_ignores_bssid():
    text = "    SSID                   : HOME\n    BSSID                  : 00:11:22:33:44:55\n"
    assert ww.read_ssids(text) == ["HOME"]


@pytest.mark.parametrize("profile", ["HOME", "HOME 2"])
def test_on_network_when_windows_hides_the_ssid(monkeypatch, profile):
    monkeypatch.setattr(ww, "output", lambda *a: "")
    monkeypatch.setattr(ww, "powershell", lambda code: profile + "\n")
    monkeypatch.setattr(ww, "WIFI_NAME", "HOME")
    assert ww.on_network()
    monkeypatch.setattr(ww, "WIFI_NAME", "OTHER")
    assert not ww.on_network()


def test_not_on_network_without_configuration(monkeypatch):
    monkeypatch.setattr(ww, "WIFI_NAME", "")
    assert not ww.on_network()


@pytest.mark.parametrize("line, expected", [
    ("    Banda                  : 5 GHz", "5 GHz"), ("    Banda                  : 2,4 GHz", "2.4 GHz"),
    ("    Band                   : 2.4 GHz  ", "2.4 GHz"), ("    Canal: 48", None)])
def test_read_band(line, expected):
    text = f"    Descripción            : Example 5 GHz Adapter\n{line}\n    Canal: 48\n"
    assert ww.read_band(text) == expected


def test_gateway_is_the_default_route_with_the_lowest_metric():
    text = ("  Destino de red     Máscara de red   Puerta de enlace   Interfaz   Métrica\n"
            "          0.0.0.0          0.0.0.0     192.168.2.1    192.168.2.50     35\n"
            "          0.0.0.0          0.0.0.0       10.9.0.1        10.9.0.2     50\n"
            "  Rutas persistentes:\n"
            "          0.0.0.0          0.0.0.0       10.0.0.1       1\n  1.1.1.1  2\n")
    assert ww.read_gateway(text) == "192.168.2.1"
    assert ww.read_gateway("") is None


@pytest.mark.parametrize("gateway, names", [
    ("192.168.2.1", ["gateway", "router"]), ("192.168.1.1", ["router"]), (None, ["router"])])
def test_measure_checks_every_router_at_home(monkeypatch, gateway, names):
    route = f"  0.0.0.0  0.0.0.0  {gateway}  192.168.2.50  35\n" if gateway else ""
    monkeypatch.setattr(ww, "ROUTER", "192.168.1.1")
    monkeypatch.setattr(ww, "probe_router", lambda n: (0, 5))
    monkeypatch.setattr(ww, "output", lambda c: {"route": route, "netsh": "  Band : 5 GHz\n"}.get(c[0], ""))
    replies = {"1.1.1.1": (100, None), "8.8.8.8": (0, 70), "192.168.2.1": (0, 3), "192.168.1.1": (0, 5)}
    monkeypatch.setattr(ww, "pings", lambda targets, n: [replies[t] for t in targets])
    r = ww.measure(False)
    assert (r["internet"], r["band"], list(r["home"])) == ((0, 70), "5 GHz", names)
    assert r["home"]["router"] == (0, 5)


# ---------- good, bad or ignore ----------
def test_healthy_line():
    assert ww.evaluate(make_result(mbps=8.0))[0] == "good"


def test_no_internet():
    assert ww.evaluate(make_result(loss=100, latency=None)) == ("bad", "no internet")


def test_bad_loss_latency_or_speed():
    assert ww.evaluate(make_result(loss=ww.MAX_PACKET_LOSS + 1))[0] == "bad"
    assert ww.evaluate(make_result(latency=ww.MAX_LATENCY + 1))[0] == "bad"
    assert ww.evaluate(make_result(mbps=ww.MIN_SPEED - 0.1))[0] == "bad"


def test_network_in_use_is_not_a_failure():
    assert ww.evaluate(make_result(latency=900, traffic=50))[0] == "good"


def test_silent_router_is_ignored():
    assert ww.evaluate(make_result(router=100))[0] == "ignore"


def test_home_details():
    r = make_result()
    assert ww.home_details(r) == "  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms"
    r.update(band=None, home={"gateway": (15, 83), "router": (100, None)})
    assert ww.home_details(r) == "  | gateway 83 ms (loss 15%), router no reply"


def test_router_identity():
    saved = {"mac": "aa-bb-cc-dd-ee-ff", "web": "MERCUSYS|True"}
    assert ww.is_same_router(saved, dict(saved))
    assert not ww.is_same_router(saved, {"mac": "11-22-33-44-55-66", "web": "MERCUSYS|True"})
    # without a MAC address, the web page signature decides
    assert ww.is_same_router(saved, {"mac": None, "web": "MERCUSYS|True"})


# ---------- when it restarts ----------
@pytest.fixture
def watchdog(monkeypatch, tmp_path):
    """Program with a fake clock and router. run(minutes, result) simulates one check."""
    clock = {"now": 1_000_000.0}
    restarts = []
    for name, file in (("DATA", ""), ("STATE", "state.json"), ("LOG", "watchdog.log")):
        monkeypatch.setattr(ww, name, tmp_path / file)
    monkeypatch.setattr(ww.time, "time", lambda: clock["now"])
    monkeypatch.setattr(ww, "on_network", lambda: True)
    monkeypatch.setattr(ww, "restart_router", lambda: restarts.append(clock["now"]))

    def run(minutes, result):
        clock["now"] += minutes * 60
        monkeypatch.setattr(ww, "measure", lambda with_speed: result)
        ww.check()
        return len(restarts)
    return run


def test_restarts_on_the_third_failure_in_a_row(watchdog):
    bad = make_result(loss=50)
    assert [watchdog(5, bad) for _ in range(3)] == [0, 0, 1]


def test_a_good_check_resets_the_counter(watchdog):
    bad, good = make_result(loss=50), make_result()
    assert [watchdog(5, r) for r in (bad, bad, good, bad, bad)] == [0] * 5


def test_failures_before_sleep_do_not_count(watchdog):
    bad = make_result(loss=50)
    assert [watchdog(m, bad) for m in (5, 5, 60, 5)] == [0] * 4


def test_never_restarts_in_a_loop(watchdog):
    bad = make_result(loss=50)
    # a whole day failing: 3 restarts at most
    assert [watchdog(5, bad) for _ in range(24 * 12)][-1] == ww.MAX_RESTARTS_PER_DAY


# ---------- languages and installer ----------
def test_every_text_exists_in_both_languages():
    def blanks(text):
        return sorted(re.findall(r"{(\w+)}", text))
    english, spanish = MESSAGES["en"], MESSAGES["es"]
    assert english.keys() == spanish.keys()
    for key in english:
        assert blanks(english[key]) == blanks(spanish[key]), key


@pytest.mark.parametrize("answer, saved, expected", [
    ("1", "en", "en"), ("2", "en", "es"), ("", "en", "en"), ("", "es", "es"), ("1", "es", "en")])
def test_language_choice(monkeypatch, answer, saved, expected):
    monkeypatch.setattr(ww, "LANGUAGE", saved)
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    assert ww.ask_language() == expected


@pytest.mark.parametrize("choice, language, yes, end", [
    ("1", "en", "y", "Done."), ("2", "es", "s", "Listo.")])
def test_install(monkeypatch, tmp_path, capsys, choice, language, yes, end):
    """Whole installation with a fake router and a fake Windows."""
    class Router:
        def get_firmware(self):
            return type("Firmware", (), {"model": "TEST-4G"})

        def logout(self):
            pass

    restarts = []
    answers = iter([choice, "HOME", "", "", yes])
    for name, file in (("DATA", ""), ("STATE", "state.json"), ("LOG", "watchdog.log"),
                       ("CONFIG", "config.json"), ("SECRET", "credentials.bin")):
        monkeypatch.setattr(ww, name, tmp_path / file)
    for name, value in (("LANGUAGE", "en"), ("WIFI_NAME", ""), ("ROUTER", "192.168.1.1")):
        monkeypatch.setattr(ww, name, value)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(ww.getpass, "getpass", lambda prompt: "secret")
    monkeypatch.setattr(ww, "connected_networks", lambda: ["HOME"])
    monkeypatch.setattr(ww, "probe_router", lambda n: (0, 3))
    monkeypatch.setattr(ww, "router_identity", lambda: {"mac": "aa", "web": None})
    monkeypatch.setattr(ww, "connect", lambda client, user, password: Router())
    monkeypatch.setattr(ww, "dpapi", lambda data, encrypt: data)
    monkeypatch.setattr(ww, "restart_router", lambda: restarts.append(1) or True)
    monkeypatch.setattr(ww, "create_task", lambda: "TASK_OK")
    ww.install()
    assert json.loads((tmp_path / "config.json").read_text()) == {
        "language": language, "wifi_name": "HOME", "router_ip": "192.168.1.1"}
    assert restarts == [1]
    assert end in capsys.readouterr().out

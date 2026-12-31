"""Monitors the home internet connection and restarts the router when it degrades.

  wifi_watchdog.py install   asks for the language, the Wi-Fi and the password, and creates the task
  wifi_watchdog.py status    takes one measurement and shows it, without restarting anything
  wifi_watchdog.py           a normal check (what the scheduled task runs)
"""
import ctypes
import getpass
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import http.client
import urllib.request
from datetime import datetime
from pathlib import Path

from messages import MESSAGES

# ---------------- SETTINGS ----------------
MINUTES_BETWEEN_CHECKS = 5      # if you change it, run install.cmd again
MAX_PACKET_LOSS = 15            # % of lost packets
MAX_LATENCY = 300               # average ms
MIN_SPEED = 2.0                 # download Mbps; 0 = do not measure speed
TEST_MB = 100                   # maximum MB downloaded by each speed test
TEST_SECONDS = 30               # the download stops when it reaches this time
DOWNLOADS = 4                   # parallel downloads, as fast.com does
MINUTES_BETWEEN_SPEED_TESTS = 30
FAILURES_BEFORE_RESTART = 3     # failed checks in a row before restarting
HOURS_BETWEEN_RESTARTS = 2
MAX_RESTARTS_PER_DAY = 3
# ------------------------------------------

DATA = Path(os.environ.get("LOCALAPPDATA", ".")) / "wifi-watchdog"
STATE, SECRET, LOG = DATA / "state.json", DATA / "credentials.bin", DATA / "watchdog.log"
CONFIG = DATA / "config.json"   # language, Wi-Fi name and router address, written by install.cmd
TARGETS = ("1.1.1.1", "8.8.8.8")
BUSY_TRAFFIC = 2.0              # Mbps: above this, you are using the network yourself
CLIENTS = ("TPLinkMRClient", "TPLinkMRClientGCM", "TPLinkMR600Client", "TPLinkMR200Client")
NO_WINDOW = 0x08000000


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_json(path, data):
    DATA.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


WIFI_NAME = read_json(CONFIG).get("wifi_name", "")
ROUTER = read_json(CONFIG).get("router_ip", "192.168.1.1")
PORT = read_json(CONFIG).get("router_port", 80)
LANGUAGE = read_json(CONFIG).get("language", "en")
RESTART = read_json(CONFIG).get("restart", True)   # False = only monitor


def msg(key, **values):
    """Text in the chosen language, with its {blanks} filled in."""
    return MESSAGES[LANGUAGE][key].format(**values)


def log(text):
    DATA.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        LOG.replace(LOG.with_suffix(".previous.log"))
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)


def start(command):
    return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="oem",
                            errors="replace", creationflags=NO_WINDOW)


def output(command, limit=60):
    p = start(command)
    try:
        return p.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        return ""


def powershell(code):
    return output(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code])


# ---------- network ----------
def read_ssids(text):
    return [s.strip() for s in re.findall(r"^\s*SSID\s*:[ \t]*(.*)$", text, re.M)]


def connected_networks():
    ssids = read_ssids(output(["netsh", "wlan", "show", "interfaces"]))
    if ssids:
        return ssids
    # Windows 11 can hide the SSID if location is turned off
    profiles = powershell("(Get-NetConnectionProfile).Name").splitlines()
    names = [p.strip() for p in profiles if p.strip()]
    # Windows sometimes adds a number to the name ("HOME 2"), so it is also returned without it
    return names + [re.sub(r" \d+$", "", n) for n in names]


def on_network():
    return bool(WIFI_NAME) and WIFI_NAME in connected_networks()


def read_band(text):
    """Wi-Fi band ('2.4 GHz', '5 GHz'...), or None if Windows does not show it."""
    m = re.search(r":\s*(2[.,]4|5|6)\s*GHz\s*$", text, re.M)
    return f"{m.group(1).replace(',', '.')} GHz" if m else None


def read_gateway(text):
    """First router on the way out to the internet (the default route with the lowest metric)."""
    routes = re.findall(r"^ *0\.0\.0\.0 +0\.0\.0\.0 +([\d.]+) +[\d.]+ +(\d+)", text, re.M)
    return min(routes, key=lambda x: int(x[1]))[0] if routes else None


def probe_router(n):
    """(% of failures, average ms) connecting to the router's web page; does not rely on ping."""
    ms = []
    for i in range(n):
        if i:
            time.sleep(0.3)
        t = time.monotonic()
        try:
            socket.create_connection((ROUTER, PORT), timeout=2).close()
            ms.append((time.monotonic() - t) * 1000)
        except OSError:
            pass
    return round(100 * (1 - len(ms) / n)), (sum(ms) / len(ms) if ms else None)


def router_identity():
    """MAC address of the router or, if Windows does not give it, the signature of its web page."""
    m = re.search(r"(?:[0-9a-f]{2}-){5}[0-9a-f]{2}", output(["arp", "-a", ROUTER]), re.I)
    return {"mac": m.group(0).lower() if m else None, "web": web_signature()}


def web_signature():
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with direct.open(f"http://{ROUTER}/", timeout=10) as r:
            html = r.read(500_000).decode("utf-8", "replace")
    except OSError:
        return None
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    return f"{title.group(1).strip() if title else ''}|{'mercusys' in html.lower()}"


def is_same_router(saved, current):
    if saved["mac"] and current["mac"]:
        return saved["mac"] == current["mac"]
    return bool(saved["web"]) and saved["web"] == current["web"]


def read_ping(text, sent):
    """Returns (% lost, average ms). Only lines with TTL= count."""
    ms = [int(m.group(1)) for l in text.splitlines() if "TTL=" in l.upper()
          for m in [re.search(r"[=<]\s*(\d+)\s*ms", l)] if m]
    return round(100 * (1 - len(ms) / sent)), (sum(ms) / len(ms) if ms else None)


def pings(targets, n):
    ps = [start(["ping", "-n", str(n), "-w", "2000", t]) for t in targets]
    return [read_ping(p.communicate()[0], n) for p in ps]


def network_bytes():
    for l in output(["netstat", "-e"]).splitlines():
        m = re.search(r"(\d+)\s+(\d+)\s*$", l)
        if m:
            return int(m.group(1)) + int(m.group(2))
    return 0


def download(parts, i, stop, warnings):
    """One of the parallel downloads. Adds what it receives to parts[i]."""
    con = http.client.HTTPSConnection("speed.cloudflare.com", timeout=10)
    try:
        while not stop.is_set():
            # in 10 MB parts, because requesting 100 MB at once failed
            con.request("GET", "/__down?bytes=10000000", headers={"User-Agent": "Mozilla/5.0"})
            r = con.getresponse()
            if r.status != 200:
                warnings.append(f"response {r.status}")
                break
            while not stop.is_set():
                chunk = r.read(16384)
                if not chunk:
                    break
                parts[i] += len(chunk)
    except (OSError, http.client.HTTPException) as e:
        warnings.append(type(e).__name__)
    finally:
        con.close()


def measure_speed():
    """Download Mbps adding up several downloads; None if it could not be measured."""
    parts, warnings, stop = [0] * DOWNLOADS, [], threading.Event()
    threads = [threading.Thread(target=download, args=(parts, i, stop, warnings), daemon=True)
               for i in range(DOWNLOADS)]
    for t in threads:
        t.start()
    marks, deadline = [], time.monotonic() + TEST_SECONDS
    while (time.monotonic() < deadline and sum(parts) < TEST_MB * 1e6
           and any(t.is_alive() for t in threads)):
        time.sleep(0.2)
        if sum(parts):
            marks.append((time.monotonic(), sum(parts)))
    stop.set()
    if warnings:
        log(f"WARNING speed test failures: {', '.join(warnings)}")
    if len(marks) < 2:
        return None
    # leaves out the first 2 MB (the ramp-up) if at least 1 MB more arrives afterwards
    end = marks[-1]
    begin = next((m for m in marks if m[1] >= 2e6), marks[0])
    if end[1] - begin[1] < 1e6:
        begin = marks[0]
    return (end[1] - begin[1]) * 8 / 1e6 / (end[0] - begin[0])


def measure(with_speed):
    r = {"router": probe_router(5), "band": read_band(output(["netsh", "wlan", "show", "interfaces"]))}
    gateway = read_gateway(output(["route", "print", "-4"]))
    # without a second router at home, the gateway is the router itself
    home = {"gateway": gateway, "router": ROUTER} if gateway not in (None, ROUTER) else {"router": ROUTER}
    before, t = network_bytes(), time.monotonic()
    # it is enough for one of the two targets to answer well
    results = pings([*TARGETS, *home.values()], 20)
    r["internet"] = min(results[:len(TARGETS)], key=lambda x: (x[0], x[1] or 9999))
    r["home"] = dict(zip(home, results[len(TARGETS):]))
    r["traffic"] = max(0, network_bytes() - before) * 8 / 1e6 / (time.monotonic() - t)
    free = r["traffic"] < BUSY_TRAFFIC
    r["mbps"] = (measure_speed() if with_speed and MIN_SPEED and free
                 and r["internet"][0] < 100 else None)
    return r


def evaluate(r):
    """('good' | 'bad' | 'ignore', reason)"""
    if r["router"][0] >= 60:
        return "ignore", "the router barely answers"
    if r["internet"][0] == 100:
        return "bad", "no internet"
    loss, ms = r["internet"]
    if r["traffic"] >= BUSY_TRAFFIC:
        return "good", f"network in use at {r['traffic']:.1f} Mbps"
    details = f"loss {loss}%, latency {ms:.0f} ms"
    if r["mbps"] is not None:
        details += f", download {r['mbps']:.1f} Mbps"
    bad = (loss > MAX_PACKET_LOSS or ms > MAX_LATENCY
           or (r["mbps"] is not None and r["mbps"] < MIN_SPEED))
    return ("bad" if bad else "good"), details


def home_details(r):
    """Wi-Fi band and response of each router at home. Only for the log: it decides nothing."""
    parts = [f"Wi-Fi {r['band']}"] if r["band"] else []
    for name, (loss, ms) in r["home"].items():
        parts.append(f"{name} no reply" if ms is None
                     else f"{name} {ms:.0f} ms" + (f" (loss {loss}%)" if loss else ""))
    return "  | " + ", ".join(parts)


# ---------- password encrypted with your Windows user (DPAPI) ----------
class Blob(ctypes.Structure):
    _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]


def dpapi(data, encrypt):
    function = getattr(ctypes.WinDLL("crypt32", use_last_error=True),
                       "CryptProtectData" if encrypt else "CryptUnprotectData")
    function.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(Blob)]
    function.restype = ctypes.c_int
    buf = ctypes.create_string_buffer(data, len(data))
    src, dst = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    if not function(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(dst.p, dst.n)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
        free(ctypes.cast(dst.p, ctypes.c_void_p))


# ---------- router ----------
def connect(client, user, password):
    import tplinkrouterc6u
    r = getattr(tplinkrouterc6u, client)(f"http://{ROUTER}", password, user, timeout=15)
    r.authorize()
    return r


def find_client(user, password):
    """Name of the library client that can log in to this router, or None."""
    for client in CLIENTS:
        try:
            show_model(connect(client, user, password))
            return client
        except Exception as e:
            print(f"  {client}: {type(e).__name__}: {str(e)[:150]}")
            if "wrong password" in str(e).lower():
                sys.exit(msg("wrong_password"))
            time.sleep(2)
    print(msg("trying_more"))
    try:
        from tplinkrouterc6u import TplinkRouterProvider
        found = TplinkRouterProvider.get_client(f"http://{ROUTER}", password, user, timeout=15)
        disconnect(found)
        client = type(found).__name__
        # logs in again exactly as restart_router() will do
        show_model(connect(client, user, password))
        return client
    except Exception as e:
        print(f"  {type(e).__name__}: {str(e)[:150]}")
        return None


def show_model(r):
    try:
        print(msg("connected", model=r.get_firmware().model or "router"))
    finally:
        disconnect(r)


def disconnect(r):
    try:
        r.logout()
    except Exception:
        pass


def restart_router():
    """Restarts the router and verifies that it really stops answering."""
    s = json.loads(dpapi(SECRET.read_bytes(), False))
    if not is_same_router(s["id"], router_identity()):
        log(f"NOT restarting: the device at {ROUTER} is not the router from the installation")
        return False
    try:
        r = connect(s["client"], s["user"], s["password"])
    except Exception as e:
        log(f"NOT restarting: could not log in to the router ({type(e).__name__}: {e})")
        return False
    try:
        r.reboot()
    except Exception as e:
        log(f"Warning while requesting the restart ({type(e).__name__}); checking if it went down")
    end = time.monotonic() + 90
    while time.monotonic() < end:
        if probe_router(3)[0] == 100:
            log("RESTART under way: the router has stopped answering")
            return True
        time.sleep(2)
    log("The router did not restart: it kept answering for 90 seconds")
    disconnect(r)
    return False


# ---------- commands ----------
def check():
    s, now = read_json(STATE), time.time()
    if not on_network():
        if s.get("failures"):
            save_json(STATE, {**s, "failures": 0})
        return
    attempts = [t for t in s.get("attempts", []) if now - t < 86400]
    if attempts and now - attempts[-1] < 600:
        return  # just restarted: let it boot
    # if the computer has been asleep, old failures do not count
    recent = now - s.get("last_check", 0) < MINUTES_BETWEEN_CHECKS * 60 * 3
    failures = s.get("failures", 0) if recent else 0
    due = bool(failures) or now - s.get("last_speed", 0) >= MINUTES_BETWEEN_SPEED_TESTS * 60
    r = measure(due)
    verdict, reason = evaluate(r)
    failures = {"bad": failures + 1, "good": 0, "ignore": failures}[verdict]
    log(f"{verdict.upper():8}{reason}"
        + (f"  ({failures}/{FAILURES_BEFORE_RESTART})" if verdict == "bad" and RESTART else "")
        + home_details(r))
    s = {"failures": failures, "attempts": attempts, "last_check": now,
         "last_speed": now if r["mbps"] is not None else s.get("last_speed", 0)}
    if RESTART and verdict == "bad" and failures >= FAILURES_BEFORE_RESTART:
        if len(attempts) >= MAX_RESTARTS_PER_DAY:
            log("Not restarting: maximum attempts in 24 hours reached")
        elif attempts and now - attempts[-1] < HOURS_BETWEEN_RESTARTS * 3600:
            log("Not restarting: the last attempt is too recent")
        else:
            # saved beforehand, so that a failure can never cause a restart loop
            s.update(failures=0, attempts=attempts + [now])
            save_json(STATE, s)
            restart_router()
    save_json(STATE, s)


def create_task():
    py = Path(sys.executable).with_name("pythonw.exe")
    q = lambda p: str(p).replace("'", "''")
    return powershell(
        "$ErrorActionPreference='Stop';"
        f"$a=New-ScheduledTaskAction -Execute '{q(py)}' -Argument '\"{q(Path(__file__).resolve())}\"';"
        "$t=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) "
        f"-RepetitionInterval (New-TimeSpan -Minutes {MINUTES_BETWEEN_CHECKS});"
        "$s=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
        "-StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10);"
        "Register-ScheduledTask -TaskName wifi-watchdog -Action $a -Trigger $t -Settings $s -Force|Out-Null;"
        "'TASK_OK'")


def ask_language():
    default = "2" if LANGUAGE == "es" else "1"
    answer = input(f"Language / Idioma: 1 = English, 2 = Español [Enter / Intro = {default}]: ").strip()
    return "es" if (answer or default) == "2" else "en"


def ask_restart_mode():
    default = "1" if RESTART else "2"
    return (input(msg("ask_mode", default=default)).strip() or default) != "2"


def install_restart(settings):
    """Asks for the router password, checks it and offers to test the restart."""
    identity = router_identity()
    if not (identity["mac"] or identity["web"]):
        sys.exit(msg("no_identity"))
    print(msg("close_page"))
    user = input(msg("ask_user")).strip() or "admin"
    password = getpass.getpass(msg("ask_password"))
    client = find_client(user, password)
    if not client:
        sys.exit(msg("no_login"))
    save_json(CONFIG, settings)
    SECRET.write_bytes(dpapi(json.dumps(
        {"client": client, "user": user, "password": password, "id": identity}).encode(), True))
    if input(msg("ask_restart")).strip().lower() in ("y", "yes", "s", "si", "sí"):
        save_json(STATE, {"attempts": [time.time()]})
        if not restart_router():
            sys.exit(msg("test_failed"))


def install():
    global LANGUAGE, WIFI_NAME, ROUTER, PORT, RESTART
    LANGUAGE = ask_language()
    networks = connected_networks()
    if not networks:
        sys.exit(msg("connect_first"))
    default = WIFI_NAME or networks[0]
    WIFI_NAME = input(msg("ask_wifi", default=default)).strip() or default
    if not on_network():
        sys.exit(msg("wrong_wifi", wifi=WIFI_NAME))
    RESTART = ask_restart_mode()
    default = (read_json(CONFIG).get("router_ip")
               or read_gateway(output(["route", "print", "-4"])) or ROUTER)
    ROUTER = input(msg("ask_router", default=default)).strip() or default
    # some routers only offer a secure web page (443); the restart needs port 80
    for PORT in (80,) if RESTART else (80, 443):
        if probe_router(3)[0] < 100:
            break
    else:
        print(msg("no_router", router=ROUTER))
        print(powershell("Get-NetIPConfiguration | ForEach-Object { $_.InterfaceAlias + "
                         f"'  IP: ' + $_.IPv4Address.IPAddress + '  {msg('gateway')}: ' "
                         "+ $_.IPv4DefaultGateway.NextHop }"))
        sys.exit(msg("check_address"))
    settings = {"language": LANGUAGE, "wifi_name": WIFI_NAME, "router_ip": ROUTER,
                "router_port": PORT, "restart": RESTART}
    if RESTART:
        install_restart(settings)
    else:
        save_json(CONFIG, settings)
        SECRET.unlink(missing_ok=True)   # the password is not needed
    res = create_task()
    if "TASK_OK" not in res:
        sys.exit(msg("task_failed") + "\n" + res)
    print("\n" + msg("done", minutes=MINUTES_BETWEEN_CHECKS, log=LOG))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "install":
        install()
    elif not WIFI_NAME:
        log("ERROR   not configured: run install.cmd")
    elif command == "status":
        print(msg("on_network" if on_network() else "off_network", wifi=WIFI_NAME))
        print(msg("measuring"))
        result = measure(True)
        print(": ".join(evaluate(result)) + home_details(result))
    else:
        try:
            check()
        except Exception as e:
            log(f"ERROR   {type(e).__name__}: {e}")

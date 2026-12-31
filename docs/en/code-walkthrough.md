# `wifi_watchdog.py` explained line by line

**English** · [Español](../es/codigo-explicado.md)

For readers who are not familiar with Python. No programming knowledge is needed: the first section explains the ideas that keep coming up, and the rest goes through the file from top to bottom.

## How to read this guide

- Each code block is a piece of the real program, with its line numbers. The table below it explains every line.
- The numbers in the first column of each table are the line numbers of the block above it.
- Line numbers match versions 1.4 and 1.5, where this file is the same. If you add or remove lines, they will no longer match.
- If you only want the general idea, read "Settings", `evaluate` and `check`. The parts marked as **advanced** can be skipped.

## The minimum Python you need

| What you see | What it means |
|---|---|
| `x = 5` | Stores the value 5 under the name `x`. This is a **variable**. |
| `x == 5` | Asks whether `x` is 5. A single `=` stores; a double `==` compares. |
| `"hello"` | Text. It always goes inside quotes. |
| `# note` | A comment for people. Python ignores it. |
| `"""text"""` | Text that spans several lines. At the start of a function it describes what the function does. |
| `def add(a, b):` | Defines a **function**: named instructions that run when they are called. `a` and `b` are the data it receives. |
| `return x` | Ends the function and hands `x` to whoever called it. |
| Leading spaces | Shows which lines belong to which block. In Python it is mandatory. |
| `if / elif / else` | If… / otherwise, if… / in any other case. |
| `for x in items:` | Repeats the block once for each item. |
| `while condition:` | Repeats while the condition is true. |
| `[1, 2, 3]` | A **list** of values. `items[0]` is the first and `items[-1]` the last. |
| `(1, 2)` | A **tuple**: like a list, but it cannot be changed. |
| `{"a": 1}` | A **dictionary**: labelled values. `d["a"]` returns 1. |
| `f"Hello {x}"` | Text in which `{x}` is replaced by the value of `x`. |
| `try / except` | Tries something; if it raises an error, does what `except` says instead of stopping. |
| `None` | "Nothing" or "no data". |
| `True / False` | True / false. A 0, an empty text or an empty list count as false. |
| `a.b()` | Uses the tool `b` that belongs to `a`. |
| `[f(x) for x in items]` | Builds a new list by applying `f` to each item. |
| `A if c else B` | Is A if `c` is true; otherwise, B. |

## 1. Introduction and imports

### Program description

```python
  1  """Monitors the home internet connection and restarts the router when it degrades.
  2
  3    wifi_watchdog.py install   asks for the language, the Wi-Fi and the password, and creates the task
  4    wifi_watchdog.py status    takes one measurement and shows it, without restarting anything
  5    wifi_watchdog.py           a normal check (what the scheduled task runs)
  6  """
```

| Line | What it does |
|---|---|
| 1-6 | Descriptive text. It sums up what the program is for and the three ways to run it. It does nothing by itself. |

### Tools it uses

`import` loads tools that come with Python, so they don't have to be written from scratch.

```python
  7  import ctypes
  8  import getpass
  9  import json
 10  import os
 11  import re
 12  import socket
 13  import subprocess
 14  import sys
 15  import threading
 16  import time
 17  import http.client
 18  import urllib.request
 19  from datetime import datetime
 20  from pathlib import Path
 21
 22  from messages import MESSAGES
```

| Line | What it does |
|---|---|
| 7 | `ctypes`: gives access to internal Windows functions. Here, to encrypt the password. |
| 8 | `getpass`: asks for a password without showing it on screen. |
| 9 | `json`: saves and reads data in a simple text format. |
| 10 | `os`: reads system information, such as the user's folder. |
| 11 | `re`: searches for patterns in text (**regular expressions**). |
| 12 | `socket`: opens basic network connections. |
| 13 | `subprocess`: runs other programs, such as `ping`. |
| 14 | `sys`: gives access to the command that started the program, and can end it. |
| 15 | `threading`: does several things at once. Here, several downloads. |
| 16 | `time`: measures time and pauses. |
| 17 | `http.client`: keeps a web connection open. Used to measure speed. |
| 18 | `urllib.request`: opens web pages. Used to recognise the router. |
| 19 | Takes from `datetime` only the piece that gives the date and time. |
| 20 | Takes `Path` from `pathlib`, which handles file and folder paths. |
| 22 | Takes the English and Spanish texts from `messages.py`, the other file of the program. |

## 2. Settings and fixed values

### Settings

The values you can change. By convention, upper-case names are not modified while the program runs.

```python
 24  # ---------------- SETTINGS ----------------
 25  MINUTES_BETWEEN_CHECKS = 5      # if you change it, run install.cmd again
 26  MAX_PACKET_LOSS = 15            # % of lost packets
 27  MAX_LATENCY = 300               # average ms
 28  MIN_SPEED = 2.0                 # download Mbps; 0 = do not measure speed
 29  TEST_MB = 100                   # maximum MB downloaded by each speed test
 30  TEST_SECONDS = 30               # the download stops when it reaches this time
 31  DOWNLOADS = 4                   # parallel downloads, as fast.com does
 32  MINUTES_BETWEEN_SPEED_TESTS = 30
 33  FAILURES_BEFORE_RESTART = 3     # failed checks in a row before restarting
 34  HOURS_BETWEEN_RESTARTS = 2
 35  MAX_RESTARTS_PER_DAY = 3
 36  # ------------------------------------------
```

| Line | What it does |
|---|---|
| 24 | Comment that marks the start of the settings. |
| 25 | Minutes between checks. The Windows task uses it, so you have to reinstall if you change it. |
| 26 | Maximum percentage of lost packets. Above it, the check fails. |
| 27 | Maximum average response time, in milliseconds. |
| 28 | Minimum download speed, in Mbps. With 0 it is not measured. |
| 29 | Maximum megabytes downloaded by each speed test. |
| 30 | Maximum seconds that test lasts. |
| 31 | How many downloads run at the same time. |
| 32 | Minutes between speed tests. |
| 33 | How many failed checks in a row are needed to restart. |
| 34 | Minimum hours between two restart attempts. |
| 35 | Maximum restart attempts in 24 hours. |
| 36 | Comment that closes the settings. |

### Internal values

There is normally no need to touch these.

```python
 38  DATA = Path(os.environ.get("LOCALAPPDATA", ".")) / "wifi-watchdog"
 39  STATE, SECRET, LOG = DATA / "state.json", DATA / "credentials.bin", DATA / "watchdog.log"
 40  CONFIG = DATA / "config.json"   # language, Wi-Fi name and router address, written by install.cmd
 41  TARGETS = ("1.1.1.1", "8.8.8.8")
 42  BUSY_TRAFFIC = 2.0              # Mbps: above this, you are using the network yourself
 43  CLIENTS = ("TPLinkMRClient", "TPLinkMRClientGCM", "TPLinkMR600Client", "TPLinkMR200Client")
 44  NO_WINDOW = 0x08000000
```

| Line | What it does |
|---|---|
| 38 | Data folder. Asks Windows where `LOCALAPPDATA` is and adds `wifi-watchdog`. The `/` joins parts of a path. The dot is the current folder, in case Windows gives no answer. |
| 39 | Creates three variables at once with the paths of the state file, the encrypted password and the log. |
| 40 | Path of the file with the language and your home details: the Wi-Fi name and the router address. It is kept out of the code so that they are not uploaded to GitHub. |
| 41 | Internet servers to ping: one from Cloudflare and one from Google. |
| 42 | From 2 Mbps of traffic upwards, you are considered to be using the network. |
| 43 | The four ways of talking to the router that the installer will try. |
| 44 | The code Windows understands as "don't open a window". `0x` means it is written in hexadecimal. |

### `read_json` and `save_json`: read and save data

The program closes after each check. With these functions it reads and saves what it has to remember, as well as your network details.

```python
 47  def read_json(path):
 48      try:
 49          return json.loads(path.read_text(encoding="utf-8"))
 50      except (OSError, ValueError):
 51          return {}
 52
 53
 54  def save_json(path, data):
 55      DATA.mkdir(parents=True, exist_ok=True)
 56      path.write_text(json.dumps(data), encoding="utf-8")
 57
 58
 59  WIFI_NAME = read_json(CONFIG).get("wifi_name", "")
 60  ROUTER = read_json(CONFIG).get("router_ip", "192.168.1.1")
 61  PORT = read_json(CONFIG).get("router_port", 80)
 62  LANGUAGE = read_json(CONFIG).get("language", "en")
 63  RESTART = read_json(CONFIG).get("restart", True)   # False = only monitor
```

| Line | What it does |
|---|---|
| 47 | Defines the read function, which receives the path of the file. |
| 48-49 | Reads the file and turns it into a dictionary. |
| 50-51 | If it doesn't exist or is damaged, returns an empty dictionary. |
| 54 | Defines the save function, which receives the path and the data. |
| 55 | Creates the data folder if it doesn't exist. |
| 56 | Turns the data into text and saves it. |
| 59 | Name of the Wi-Fi being monitored. If the program is not installed yet, it is empty. |
| 60 | Address of the router. If none is saved, uses `192.168.1.1`, the most common one. |
| 61 | Port of the router's web page: 80 unless another one is saved. |
| 62 | Language chosen during installation: `en` or `es`. If none is saved, English. |
| 63 | Whether to restart (`True`) or only monitor (`False`). |

### `msg`: a text in the chosen language

The texts are in `messages.py`, in two dictionaries with the same labels: one in English (`en`) and one in Spanish (`es`). The program asks for `done` and doesn't need to know which language it is in.

```python
 66  def msg(key, **values):
 67      """Text in the chosen language, with its {blanks} filled in."""
 68      return MESSAGES[LANGUAGE][key].format(**values)
```

| Line | What it does |
|---|---|
| 66 | Receives the label of the text (`key`) and the data to fill it in. `**values` accepts any number of named values. |
| 67 | Description of the function. |
| 68 | Finds the language, then the text, and `format` replaces each blank, such as `{wifi}`, with its value. |

## 3. Utilities

### `log`: write to the log

Receives a text and adds it to the log with the date.

```python
 71  def log(text):
 72      DATA.mkdir(parents=True, exist_ok=True)
 73      if LOG.exists() and LOG.stat().st_size > 1_000_000:
 74          LOG.replace(LOG.with_suffix(".previous.log"))
 75      line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}"
 76      with LOG.open("a", encoding="utf-8") as f:
 77          f.write(line + "\n")
 78      print(line)
```

| Line | What it does |
|---|---|
| 71 | Defines the function `log`, which receives `text`. |
| 72 | Creates the data folder. `exist_ok=True` avoids an error if it already exists. |
| 73 | Checks whether the log exists and is larger than 1 MB. The `_` only make the number easier to read. |
| 74 | If so, renames it to `watchdog.previous.log`, replacing the previous one. |
| 75 | Prepares the line: date, time and the text. `%Y-%m-%d %H:%M:%S` is year-month-day and hour:minute:second. |
| 76 | Opens the file in `"a"` mode (append). `with` closes it automatically at the end. `utf-8` is the way the characters are stored. |
| 77 | Writes the line. `\n` is a line break. |
| 78 | Also shows it on screen, if there is a window. |

### `start`: start a Windows program

```python
 81  def start(command):
 82      return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
 83                              stderr=subprocess.STDOUT, text=True, encoding="oem",
 84                              errors="replace", creationflags=NO_WINDOW)
```

| Line | What it does |
|---|---|
| 81 | Receives the command to run, for example `ping`. |
| 82 | Starts it without waiting for it to finish. Sends it no keyboard input and collects what it writes. |
| 83 | Merges error messages with the rest and treats it all as text, using the character set of the Windows console (`oem`). |
| 84 | If a strange character appears, replaces it instead of failing, and opens no window. |

### `output`: start a program and wait for its answer

```python
 87  def output(command, limit=60):
 88      p = start(command)
 89      try:
 90          return p.communicate(timeout=limit)[0]
 91      except subprocess.TimeoutExpired:
 92          p.kill()
 93          return ""
```

| Line | What it does |
|---|---|
| 87 | Receives the command and a time limit, which is 60 seconds unless stated otherwise. |
| 88 | Starts the program with the previous function. |
| 89 | Begins an attempt that could fail. |
| 90 | Waits for it to finish and returns what it wrote. `[0]` picks the text. |
| 91 | If it goes over the time limit… |
| 92 | …closes that program… |
| 93 | …and returns an empty text. |

### `powershell`: run PowerShell code

```python
 96  def powershell(code):
 97      return output(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code])
```

| Line | What it does |
|---|---|
| 96 | Receives the code to run. |
| 97 | Calls PowerShell with that code. `-NoProfile` skips your personal configuration; `-ExecutionPolicy Bypass` allows it for this call only, without changing Windows. |

## 4. Network: where am I and how is it doing?

### `read_ssids`: find the Wi-Fi name

The SSID is the name of the Wi-Fi network.

```python
100  # ---------- network ----------
101  def read_ssids(text):
102      return [s.strip() for s in re.findall(r"^\s*SSID\s*:[ \t]*(.*)$", text, re.M)]
```

| Line | What it does |
|---|---|
| 100 | Comment that separates sections. |
| 101 | Receives the text Windows gives about the Wi-Fi. |
| 102 | Finds the lines that start with `SSID :` and keeps what comes after. `strip()` removes extra spaces. Requiring the line to start that way avoids confusion with `BSSID`, which is something else. |

### `connected_networks`: which networks am I connected to?

```python
105  def connected_networks():
106      ssids = read_ssids(output(["netsh", "wlan", "show", "interfaces"]))
107      if ssids:
108          return ssids
109      # Windows 11 can hide the SSID if location is turned off
110      profiles = powershell("(Get-NetConnectionProfile).Name").splitlines()
111      names = [p.strip() for p in profiles if p.strip()]
112      # Windows sometimes adds a number to the name ("HOME 2"), so it is also returned without it
113      return names + [re.sub(r" \d+$", "", n) for n in names]
```

| Line | What it does |
|---|---|
| 105 | Receives nothing. Returns a list of names. |
| 106 | Runs `netsh wlan show interfaces`, which describes the Wi-Fi, and extracts the names. |
| 107-108 | If it found any, returns them and ends. |
| 109 | Comment: Windows 11 can hide the name. |
| 110 | Plan B: asks PowerShell for the names of the connected networks and splits them into lines. |
| 111 | Removes extra spaces and empty lines. |
| 112-113 | Returns the names as they are and also without the final number, because Windows sometimes creates names such as `HOME 2`. |

### `on_network`: am I on the configured Wi-Fi?

```python
116  def on_network():
117      return bool(WIFI_NAME) and WIFI_NAME in connected_networks()
```

| Line | What it does |
|---|---|
| 116 | Receives nothing. Returns true or false. |
| 117 | True if there is a configured Wi-Fi **and** it is among the connected ones. |

### `read_band` and `read_gateway`: which band am I on and what is my first router?

Both look for one value inside a text given by Windows. They help to tell which part of the home network has a problem.

```python
120  def read_band(text):
121      """Wi-Fi band ('2.4 GHz', '5 GHz'...), or None if Windows does not show it."""
122      m = re.search(r":\s*(2[.,]4|5|6)\s*GHz\s*$", text, re.M)
123      return f"{m.group(1).replace(',', '.')} GHz" if m else None
124
125
126  def read_gateway(text):
127      """First router on the way out to the internet (the default route with the lowest metric)."""
128      routes = re.findall(r"^ *0\.0\.0\.0 +0\.0\.0\.0 +([\d.]+) +[\d.]+ +(\d+)", text, re.M)
129      return min(routes, key=lambda x: int(x[1]))[0] if routes else None
```

| Line | What it does |
|---|---|
| 120 | Receives the text of `netsh wlan show interfaces`. |
| 121 | Description of the function. |
| 122 | Finds a line ending in 2.4, 5 or 6 GHz. It doesn't look for the word "Band" because it changes with the language of Windows. |
| 123 | Returns the band, always with a point (`2.4 GHz`), or `None` if it is not there. |
| 126 | Receives the Windows routing table. |
| 127 | Description of the function. |
| 128 | Finds the default routes, which start with `0.0.0.0 0.0.0.0`, and takes the gateway and the metric of each. |
| 129 | Returns the gateway with the lowest metric, which is the one Windows uses. If there is none, `None`. |

### `probe_router`: does the router answer?

Tries to connect several times to its web page.

```python
132  def probe_router(n):
133      """(% of failures, average ms) connecting to the router's web page; does not rely on ping."""
134      ms = []
135      for i in range(n):
136          if i:
137              time.sleep(0.3)
138          t = time.monotonic()
139          try:
140              socket.create_connection((ROUTER, PORT), timeout=2).close()
141              ms.append((time.monotonic() - t) * 1000)
142          except OSError:
143              pass
144      return round(100 * (1 - len(ms) / n)), (sum(ms) / len(ms) if ms else None)
```

| Line | What it does |
|---|---|
| 132 | Receives `n`, the number of attempts. |
| 133 | Description of the function. |
| 134 | Empty list that will hold the times, in milliseconds. |
| 135 | Repeats `n` times. `i` counts up from 0. |
| 136-137 | On every attempt except the first, waits 0.3 seconds beforehand. |
| 138 | Starts the stopwatch. |
| 139 | Begins the attempt. |
| 140 | Connects to the router's web page, on the saved port (normally 80), with a 2-second limit, and closes straight away. |
| 141 | If it works, records the time. Multiplies by 1000 to go from seconds to milliseconds. |
| 142-143 | If it fails, does nothing (`pass`): since that time is missing from the list, it will count as a failure. |
| 144 | Returns two values: the percentage of failures and the average time, or `None` if it never answered. `len` counts items and `sum` adds them up. |

### `router_identity`: recognise your router

```python
147  def router_identity():
148      """MAC address of the router or, if Windows does not give it, the signature of its web page."""
149      m = re.search(r"(?:[0-9a-f]{2}-){5}[0-9a-f]{2}", output(["arp", "-a", ROUTER]), re.I)
150      return {"mac": m.group(0).lower() if m else None, "web": web_signature()}
```

| Line | What it does |
|---|---|
| 147 | Receives nothing. |
| 148 | Description of the function. |
| 149 | Asks Windows for the router's **MAC** address, its factory number, using `arp`. The pattern looks for six pairs of digits or letters separated by hyphens, such as `a1-b2-c3-d4-e5-f6`. |
| 150 | Returns a dictionary with the MAC, if found, and the signature of its web page. |

### `web_signature`: a second way to recognise it

```python
153  def web_signature():
154      direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
155      try:
156          with direct.open(f"http://{ROUTER}/", timeout=10) as r:
157              html = r.read(500_000).decode("utf-8", "replace")
158      except OSError:
159          return None
160      title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
161      return f"{title.group(1).strip() if title else ''}|{'mercusys' in html.lower()}"
```

| Line | What it does |
|---|---|
| 153 | Receives nothing. |
| 154 | Prepares a direct connection, without going through intermediaries (**proxy**). |
| 155 | Begins the attempt. |
| 156 | Opens the router's page, with a 10-second limit. |
| 157 | Reads at most 500,000 bytes and turns them into text. |
| 158-159 | If that is not possible, returns `None`. |
| 160 | Finds the page title, which is what goes between `<title>` and `</title>`. |
| 161 | Returns the title and whether the word "mercusys" appears, separated by `\|`. |

### `is_same_router`: is it the one from the installation?

```python
164  def is_same_router(saved, current):
165      if saved["mac"] and current["mac"]:
166          return saved["mac"] == current["mac"]
167      return bool(saved["web"]) and saved["web"] == current["web"]
```

| Line | What it does |
|---|---|
| 164 | Receives the identity saved during installation and the current one. |
| 165-166 | If it has the MAC of both, answers whether they are equal. |
| 167 | If either MAC is missing, compares the web signature. `bool(...)` requires a saved signature to exist. |

### `read_ping`: interpret the ping output

```python
170  def read_ping(text, sent):
171      """Returns (% lost, average ms). Only lines with TTL= count."""
172      ms = [int(m.group(1)) for l in text.splitlines() if "TTL=" in l.upper()
173            for m in [re.search(r"[=<]\s*(\d+)\s*ms", l)] if m]
174      return round(100 * (1 - len(ms) / sent)), (sum(ms) / len(ms) if ms else None)
```

| Line | What it does |
|---|---|
| 170 | Receives the text produced by `ping` and how many packets were sent. |
| 171 | Description of the function. |
| 172 | Goes through the lines containing `TTL=`, which only appears in real replies, and saves the number of milliseconds. |
| 173 | Finds that number: it comes after `=` or `<` and before `ms`. If there is none, discards the line. |
| 174 | Returns the percentage lost and the average, as in line 144. |

### `pings`: ping several places at once

```python
177  def pings(targets, n):
178      ps = [start(["ping", "-n", str(n), "-w", "2000", t]) for t in targets]
179      return [read_ping(p.communicate()[0], n) for p in ps]
```

| Line | What it does |
|---|---|
| 177 | Receives the destinations and the number of packets. |
| 178 | Starts one `ping` per destination without waiting, so they run at the same time. `-n` is the count and `-w` `2000` the milliseconds to wait. |
| 179 | Waits for them to finish and returns the result of each. |

### `network_bytes`: how much the PC has transferred

```python
182  def network_bytes():
183      for l in output(["netstat", "-e"]).splitlines():
184          m = re.search(r"(\d+)\s+(\d+)\s*$", l)
185          if m:
186              return int(m.group(1)) + int(m.group(2))
187      return 0
```

| Line | What it does |
|---|---|
| 182 | Receives nothing. |
| 183 | Runs `netstat -e`, which shows the network totals, and goes through its lines. |
| 184 | Looks for a line ending in two numbers: bytes received and sent. |
| 185-186 | At the first one it finds, returns the sum of both. |
| 187 | If it finds none, returns 0. |

### `download`: one of the parallel downloads

Several copies of this function run at once, each in its own **thread** (a parallel task). They save nothing to disk.

```python
190  def download(parts, i, stop, warnings):
191      """One of the parallel downloads. Adds what it receives to parts[i]."""
192      con = http.client.HTTPSConnection("speed.cloudflare.com", timeout=10)
193      try:
194          while not stop.is_set():
195              # in 10 MB parts, because requesting 100 MB at once failed
196              con.request("GET", "/__down?bytes=10000000", headers={"User-Agent": "Mozilla/5.0"})
197              r = con.getresponse()
198              if r.status != 200:
199                  warnings.append(f"response {r.status}")
200                  break
201              while not stop.is_set():
202                  chunk = r.read(16384)
203                  if not chunk:
204                      break
205                  parts[i] += len(chunk)
206      except (OSError, http.client.HTTPException) as e:
207          warnings.append(type(e).__name__)
208      finally:
209          con.close()
```

| Line | What it does |
|---|---|
| 190 | Receives the list where received data is counted, which download this is, the stop signal and the list of failures. |
| 191 | Description of the function. |
| 192 | Prepares a secure connection to Cloudflare's speed test server. If 10 seconds pass without an answer, it raises an error. |
| 193 | Begins the attempt. |
| 194 | Repeats until the stop signal is given. |
| 195 | Comment about the next line. |
| 196 | Requests a 10 MB part. `User-Agent` is the name it introduces itself with, as a browser does. |
| 197 | Receives the beginning of the response. |
| 198-200 | Code 200 means "OK". If a different one arrives, records it as a failure and ends (`break`). |
| 201 | Reads data until the stop signal is given. |
| 202 | Reads a chunk of up to 16,384 bytes. It replaces the previous one, which is discarded. |
| 203-204 | If nothing else arrives, this part is finished and it requests another. |
| 205 | Adds the size of the chunk to its slot in the list. `+=` means "add to what was there". |
| 206-207 | If the connection drops, records the type of error. |
| 208-209 | Always closes the connection, whether or not there was an error. |

### `measure_speed`: measure the download speed

Starts all the downloads, regularly checks how much they have received in total and works out the rate.

```python
212  def measure_speed():
213      """Download Mbps adding up several downloads; None if it could not be measured."""
214      parts, warnings, stop = [0] * DOWNLOADS, [], threading.Event()
215      threads = [threading.Thread(target=download, args=(parts, i, stop, warnings), daemon=True)
216                 for i in range(DOWNLOADS)]
217      for t in threads:
218          t.start()
219      marks, deadline = [], time.monotonic() + TEST_SECONDS
220      while (time.monotonic() < deadline and sum(parts) < TEST_MB * 1e6
221             and any(t.is_alive() for t in threads)):
222          time.sleep(0.2)
223          if sum(parts):
224              marks.append((time.monotonic(), sum(parts)))
225      stop.set()
```

| Line | What it does |
|---|---|
| 212 | Receives nothing. |
| 213 | Description of the function. |
| 214 | Prepares one slot set to zero per download, an empty list for failures and the stop signal. |
| 215-216 | Creates the threads, one per download. `daemon=True` lets the program close without waiting for them. |
| 217-218 | Starts them. |
| 219 | Prepares an empty list of readings and works out the time limit. |
| 220-221 | Repeats while there is time left, the megabytes in `TEST_MB` have not been reached and at least one download is still alive. `1e6` is one million. |
| 222 | Waits 0.2 seconds. |
| 223-224 | If anything has arrived, records the time and the total received by all of them. |
| 225 | Gives the stop signal to all of them at once. |

```python
226      if warnings:
227          log(f"WARNING speed test failures: {', '.join(warnings)}")
228      if len(marks) < 2:
229          return None
230      # leaves out the first 2 MB (the ramp-up) if at least 1 MB more arrives afterwards
231      end = marks[-1]
232      begin = next((m for m in marks if m[1] >= 2e6), marks[0])
233      if end[1] - begin[1] < 1e6:
234          begin = marks[0]
235      return (end[1] - begin[1]) * 8 / 1e6 / (end[0] - begin[0])
```

| Line | What it does |
|---|---|
| 226-227 | If there were failures, writes them to the log. |
| 228-229 | With fewer than two readings it cannot be calculated: returns "no data". |
| 230 | Comment about the next lines. |
| 231 | Takes the last reading as the end. |
| 232 | Takes the first reading with 2 MB or more as the start, to leave out the ramp-up. If there is none, uses the very first. |
| 233-234 | If less than 1 MB arrived from there on, uses the first reading. |
| 235 | Calculates the Mbps: bytes received between start and end, times 8 gives bits, divided by one million gives megabits, divided by the seconds elapsed. |

### `measure`: gather all the measurements

```python
238  def measure(with_speed):
239      r = {"router": probe_router(5), "band": read_band(output(["netsh", "wlan", "show", "interfaces"]))}
240      gateway = read_gateway(output(["route", "print", "-4"]))
241      # without a second router at home, the gateway is the router itself
242      home = {"gateway": gateway, "router": ROUTER} if gateway not in (None, ROUTER) else {"router": ROUTER}
243      before, t = network_bytes(), time.monotonic()
244      # it is enough for one of the two targets to answer well
245      results = pings([*TARGETS, *home.values()], 20)
246      r["internet"] = min(results[:len(TARGETS)], key=lambda x: (x[0], x[1] or 9999))
247      r["home"] = dict(zip(home, results[len(TARGETS):]))
248      r["traffic"] = max(0, network_bytes() - before) * 8 / 1e6 / (time.monotonic() - t)
249      free = r["traffic"] < BUSY_TRAFFIC
250      r["mbps"] = (measure_speed() if with_speed and MIN_SPEED and free
251                   and r["internet"][0] < 100 else None)
252      return r
```

| Line | What it does |
|---|---|
| 238 | Receives whether speed should be measured this time. |
| 239 | Creates the dictionary `r` with the result of 5 router probes and the Wi-Fi band. |
| 240 | Finds the gateway, the first router your connection goes through. |
| 241-242 | Prepares the list of routers at home. If the gateway is a different device, such as a mesh Wi-Fi system, both are measured; otherwise, only the router. |
| 243 | Records the bytes transferred so far and the time. |
| 244 | Comment about the next lines. |
| 245 | Sends 20 pings at once to the two Internet destinations and the routers at home. The `*` unpacks one list inside another. |
| 246 | Of the first two results, the Internet ones, keeps the best: `min` picks the one with the least loss and, if tied, the shortest time. `lambda` is a small function that says what to compare. |
| 247 | Saves the other results with the name of each router. `zip` pairs them up. |
| 248 | Calculates how much the PC used the network during those pings, in Mbps. |
| 249 | `free` is true if that usage is below 2 Mbps. |
| 250-251 | Measures speed only if it is due, it is not disabled, the network is free and there is Internet. Otherwise, saves `None`. |
| 252 | Returns all the measurements. |


### `evaluate`: good or bad?

This is where the criteria are. It stops at the first `return` that applies, so the order matters.

```python
255  def evaluate(r):
256      """('good' | 'bad' | 'ignore', reason)"""
257      if r["router"][0] >= 60:
258          return "ignore", "the router barely answers"
259      if r["internet"][0] == 100:
260          return "bad", "no internet"
261      loss, ms = r["internet"]
262      if r["traffic"] >= BUSY_TRAFFIC:
263          return "good", f"network in use at {r['traffic']:.1f} Mbps"
264      details = f"loss {loss}%, latency {ms:.0f} ms"
265      if r["mbps"] is not None:
266          details += f", download {r['mbps']:.1f} Mbps"
267      bad = (loss > MAX_PACKET_LOSS or ms > MAX_LATENCY
268             or (r["mbps"] is not None and r["mbps"] < MIN_SPEED))
269      return ("bad" if bad else "good"), details
```

| Line | What it does |
|---|---|
| 255 | Receives the measurements. |
| 256 | Description: returns a verdict and its reason. |
| 257-258 | If 60% or more of the router probes fail, "ignore". |
| 259-260 | If 100% of the pings are lost, "bad": there is no Internet. |
| 261 | Splits loss and latency into two variables. |
| 262-263 | If your PC was using the network, "good", and shows the rate with one decimal (`:.1f`). |
| 264 | Prepares the text with the measurements. `:.0f` means no decimals. |
| 265-266 | If speed was measured, adds it to the text. |
| 267-268 | `bad` is true if loss is too high, **or** latency is too high, **or** the measured speed is below the minimum. |
| 269 | Returns the verdict and the text. |

### `home_details`: what is happening at home

```python
272  def home_details(r):
273      """Wi-Fi band and response of each router at home. Only for the log: it decides nothing."""
274      parts = [f"Wi-Fi {r['band']}"] if r["band"] else []
275      for name, (loss, ms) in r["home"].items():
276          parts.append(f"{name} no reply" if ms is None
277                       else f"{name} {ms:.0f} ms" + (f" (loss {loss}%)" if loss else ""))
278      return "  | " + ", ".join(parts)
```

| Line | What it does |
|---|---|
| 272 | Receives the measurements. |
| 273 | Description: it only prepares text for the log, it decides nothing. |
| 274 | Starts a list with the Wi-Fi band, if known. |
| 275 | Goes through the routers measured: name, loss and time. |
| 276-277 | Adds its average time, and the loss only if there is any. If it never answered, `no reply`. |
| 278 | Joins the parts with commas and separates them from the rest of the line with `|`. |

## 5. Encrypting the password (advanced)

This is the hardest part because it talks directly to Windows. The idea is simple: data goes in and comes out encrypted, or the other way round. Only your Windows user can decrypt it.

### `Blob`: the format Windows understands

```python
281  # ---------- password encrypted with your Windows user (DPAPI) ----------
282  class Blob(ctypes.Structure):
283      _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]
```

| Line | What it does |
|---|---|
| 281 | Comment that separates sections. |
| 282 | `class` defines a custom data type, here with the shape Windows asks for. |
| 283 | It has two parts: `n`, the size, and `p`, the memory address where the data is. |

### `dpapi`: encrypt or decrypt

```python
286  def dpapi(data, encrypt):
287      function = getattr(ctypes.WinDLL("crypt32", use_last_error=True),
288                         "CryptProtectData" if encrypt else "CryptUnprotectData")
289      function.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
290                           ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(Blob)]
291      function.restype = ctypes.c_int
292      buf = ctypes.create_string_buffer(data, len(data))
293      src, dst = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
294      if not function(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
295          raise ctypes.WinError(ctypes.get_last_error())
296      try:
297          return ctypes.string_at(dst.p, dst.n)
298      finally:
299          free = ctypes.WinDLL("kernel32").LocalFree
300          free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
301          free(ctypes.cast(dst.p, ctypes.c_void_p))
```

| Line | What it does |
|---|---|
| 286 | Receives the data and whether to encrypt (`True`) or decrypt (`False`). |
| 287-288 | Takes the encrypt or decrypt function from Windows, as needed. |
| 289-290 | Declares what types of data that function receives. |
| 291 | Declares that it returns a number: 0 if it failed. |
| 292 | Copies the data to an area of memory. |
| 293 | Prepares two `Blob`: an input one with that data and an empty one for the result. |
| 294-295 | Calls Windows. If it fails, `raise` triggers an error with Windows' explanation. The `1` asks it not to show any windows. |
| 296-297 | Copies the result and returns it. |
| 298-301 | `finally` always runs, whether or not there was an error. It frees the memory Windows reserved. |

## 6. Talking to the router

### `connect`: log in

```python
304  # ---------- router ----------
305  def connect(client, user, password):
306      import tplinkrouterc6u
307      r = getattr(tplinkrouterc6u, client)(f"http://{ROUTER}", password, user, timeout=15)
308      r.authorize()
309      return r
```

| Line | What it does |
|---|---|
| 304 | Comment that separates sections. |
| 305 | Receives the client type, the user name and the password. |
| 306 | Loads the router library. It is done here so that it is loaded only when needed. |
| 307 | Creates the connection with the chosen type. `getattr` finds a tool by its name. |
| 308 | Logs in. If the password is wrong, it raises an error. |
| 309 | Returns the connection, ready to use. |

### `find_client`: how do you talk to this router?

Each family of routers logs in differently. This function finds the way that works.

```python
312  def find_client(user, password):
313      """Name of the library client that can log in to this router, or None."""
314      for client in CLIENTS:
315          try:
316              show_model(connect(client, user, password))
317              return client
318          except Exception as e:
319              print(f"  {client}: {type(e).__name__}: {str(e)[:150]}")
320              if "wrong password" in str(e).lower():
321                  sys.exit(msg("wrong_password"))
322              time.sleep(2)
323      print(msg("trying_more"))
324      try:
325          from tplinkrouterc6u import TplinkRouterProvider
326          found = TplinkRouterProvider.get_client(f"http://{ROUTER}", password, user, timeout=15)
327          disconnect(found)
328          client = type(found).__name__
329          # logs in again exactly as restart_router() will do
330          show_model(connect(client, user, password))
331          return client
332      except Exception as e:
333          print(f"  {type(e).__name__}: {str(e)[:150]}")
334          return None
```

| Line | What it does |
|---|---|
| 312 | Receives user name and password. |
| 313 | Description of the function. |
| 314 | Tries the four client types of the 4G family one by one. |
| 315-317 | Tries to log in. If it can, shows the model and returns the name of the client; with `return` it tries no more. |
| 318-319 | If it fails, shows the reason, up to 150 characters. |
| 320-321 | If the router says the password is wrong, ends, so as not to lock it with more attempts. |
| 322 | Waits 2 seconds before trying the next one. |
| 323 | If none worked, says that it will try other models. |
| 324 | Begins the attempt. |
| 325-326 | Uses the library's detector, which tries every model it knows. |
| 327 | Closes the session the detector may have opened. |
| 328 | Keeps the name of the client found. |
| 329 | Comment about the next lines. |
| 330-331 | Logs in again with that name, just as the restart will do. If it works here, it will work later. |
| 332-334 | If it doesn't recognise the router, shows the reason and returns `None`. |

### `show_model`: show the model

```python
337  def show_model(r):
338      try:
339          print(msg("connected", model=r.get_firmware().model or "router"))
340      finally:
341          disconnect(r)
```

| Line | What it does |
|---|---|
| 337 | Receives an open session. |
| 338-339 | Shows the router model. |
| 340-341 | `finally` always runs, whether or not there was an error: it logs out, because these routers only allow one session at a time. |

### `disconnect`: log out

```python
344  def disconnect(r):
345      try:
346          r.logout()
347      except Exception:
348          pass
```

| Line | What it does |
|---|---|
| 344 | Receives the connection. |
| 345-346 | Tries to log out. |
| 347-348 | If it fails, no problem: the router will close the session by itself. |

### `restart_router`: restart and verify it

```python
351  def restart_router():
352      """Restarts the router and verifies that it really stops answering."""
353      s = json.loads(dpapi(SECRET.read_bytes(), False))
354      if not is_same_router(s["id"], router_identity()):
355          log(f"NOT restarting: the device at {ROUTER} is not the router from the installation")
356          return False
357      try:
358          r = connect(s["client"], s["user"], s["password"])
359      except Exception as e:
360          log(f"NOT restarting: could not log in to the router ({type(e).__name__}: {e})")
361          return False
362      try:
363          r.reboot()
364      except Exception as e:
365          log(f"Warning while requesting the restart ({type(e).__name__}); checking if it went down")
366      end = time.monotonic() + 90
367      while time.monotonic() < end:
368          if probe_router(3)[0] == 100:
369              log("RESTART under way: the router has stopped answering")
370              return True
371          time.sleep(2)
372      log("The router did not restart: it kept answering for 90 seconds")
373      disconnect(r)
374      return False
```

| Line | What it does |
|---|---|
| 351 | Receives nothing. Returns whether the restart worked. |
| 352 | Description of the function. |
| 353 | Reads the encrypted file, decrypts it and turns it into a dictionary. |
| 354-356 | If it is not the same router as in the installation, writes it to the log and stops **without sending the password**. |
| 357-358 | Tries to log in. |
| 359-361 | If it can't, logs the error and ends. `type(e).__name__` is the type of error. |
| 362-363 | Requests the restart. |
| 364-365 | If there is an error it is logged, but the function continues: the router may switch off before answering. |
| 366 | Works out the deadline: 90 seconds from now. |
| 367 | Repeats until then. |
| 368-370 | If the router answers none of 3 probes, it has gone down: logs it and returns true. |
| 371 | If it still answers, waits 2 seconds and looks again. |
| 372-374 | If the 90 seconds pass and it is still on, logs it, logs out and returns false. |

## 7. `check`: the heart of the program

This is what Windows runs every 5 minutes. It decides whether to measure, what to log and whether to restart.

### First part: is a measurement needed?

```python
377  # ---------- commands ----------
378  def check():
379      s, now = read_json(STATE), time.time()
380      if not on_network():
381          if s.get("failures"):
382              save_json(STATE, {**s, "failures": 0})
383          return
384      attempts = [t for t in s.get("attempts", []) if now - t < 86400]
385      if attempts and now - attempts[-1] < 600:
386          return  # just restarted: let it boot
387      # if the computer has been asleep, old failures do not count
388      recent = now - s.get("last_check", 0) < MINUTES_BETWEEN_CHECKS * 60 * 3
389      failures = s.get("failures", 0) if recent else 0
390      due = bool(failures) or now - s.get("last_speed", 0) >= MINUTES_BETWEEN_SPEED_TESTS * 60
```

| Line | What it does |
|---|---|
| 377 | Comment that separates sections. |
| 378 | Receives nothing. |
| 379 | Loads the memory into `s` (for *state*) and the current time into `now`, in seconds. |
| 380 | If you are not on the configured Wi-Fi… |
| 381-382 | …and there were accumulated failures, sets them to zero. `{**s, "failures": 0}` is a copy of `s` with that value changed. |
| 383 | Ends without measuring. |
| 384 | Takes the previous restart attempts and keeps those from the last 24 hours (86,400 seconds). |
| 385-386 | If the last one was less than 10 minutes ago (600 seconds), ends to let the router boot. |
| 387 | Comment about the next lines. |
| 388 | `recent` is true if the last check was less than 15 minutes ago: 5 minutes × 60 seconds × 3. |
| 389 | Recovers the failures in a row only if the last check is recent. Otherwise, starts at 0. |
| 390 | `due` is true if there are accumulated failures or 30 minutes have passed since the last speed test. |

```python
391      r = measure(due)
392      verdict, reason = evaluate(r)
393      failures = {"bad": failures + 1, "good": 0, "ignore": failures}[verdict]
394      log(f"{verdict.upper():8}{reason}"
395          + (f"  ({failures}/{FAILURES_BEFORE_RESTART})" if verdict == "bad" and RESTART else "")
396          + home_details(r))
397      s = {"failures": failures, "attempts": attempts, "last_check": now,
398           "last_speed": now if r["mbps"] is not None else s.get("last_speed", 0)}
```

| Line | What it does |
|---|---|
| 391 | Takes the measurements. |
| 392 | Evaluates them and gets a verdict and a reason. |
| 393 | Updates the counter: "bad" adds one, "good" sets it to 0 and "ignore" leaves it as is. |
| 394-396 | Logs the result in upper case, padded to 8 characters so that it lines up. If it is bad, adds the counter, for example `(2/3)`. The home details go at the end. |
| 397-398 | Prepares the new memory: failures, attempts, time of this check and time of the last speed test. |

### Second part: is a restart needed?

```python
399      if RESTART and verdict == "bad" and failures >= FAILURES_BEFORE_RESTART:
400          if len(attempts) >= MAX_RESTARTS_PER_DAY:
401              log("Not restarting: maximum attempts in 24 hours reached")
402          elif attempts and now - attempts[-1] < HOURS_BETWEEN_RESTARTS * 3600:
403              log("Not restarting: the last attempt is too recent")
404          else:
405              # saved beforehand, so that a failure can never cause a restart loop
406              s.update(failures=0, attempts=attempts + [now])
407              save_json(STATE, s)
408              restart_router()
409      save_json(STATE, s)
```

| Line | What it does |
|---|---|
| 399 | Only continues if this check is bad and there have been 3 or more in a row. |
| 400-401 | If the maximum of 3 attempts in 24 hours has been reached, logs it and does not restart. |
| 402-403 | If the last attempt was less than 2 hours ago (multiplied by 3600 to convert to seconds), it doesn't restart either. |
| 404 | In any other case, restarts. |
| 405 | Comment about the next lines. |
| 406-407 | Sets the failures to 0, adds this attempt and saves it **before** restarting. That way the limits hold even if something fails. |
| 408 | Restarts the router. |
| 409 | Saves the memory. It is outside the `if`, so it always happens when this point is reached. |

## 8. Installation

### `create_task`: schedule it in Windows (advanced)

Prepares a text with PowerShell code and runs it. The pieces `$a`, `$t` and `$s` are PowerShell variables.

```python
412  def create_task():
413      py = Path(sys.executable).with_name("pythonw.exe")
414      q = lambda p: str(p).replace("'", "''")
415      return powershell(
416          "$ErrorActionPreference='Stop';"
417          f"$a=New-ScheduledTaskAction -Execute '{q(py)}' -Argument '\"{q(Path(__file__).resolve())}\"';"
418          "$t=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) "
419          f"-RepetitionInterval (New-TimeSpan -Minutes {MINUTES_BETWEEN_CHECKS});"
420          "$s=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
421          "-StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10);"
422          "Register-ScheduledTask -TaskName wifi-watchdog -Action $a -Trigger $t -Settings $s -Force|Out-Null;"
423          "'TASK_OK'")
```

| Line | What it does |
|---|---|
| 412 | Receives nothing. |
| 413 | Finds `pythonw.exe`, the windowless Python, next to the Python being used. |
| 414 | Small function that doubles the single quotes in a path, so that PowerShell doesn't get confused. |
| 415 | Runs the code made up of the following lines and returns its answer. |
| 416 | If anything fails, stop. |
| 417 | **What** to run: `pythonw.exe` with this same file (`__file__`). |
| 418-419 | **When**: starting one minute from now and repeating every 5 minutes. |
| 420-421 | **How**: also on battery, catching up on missed runs, never two at once and for 10 minutes at most. |
| 422 | Registers the task under the name `wifi-watchdog`. `-Force` replaces the previous one. |
| 423 | If everything went well, writes `TASK_OK` as a signal. |

### `ask_language`: choose the language

```python
426  def ask_language():
427      default = "2" if LANGUAGE == "es" else "1"
428      answer = input(f"Language / Idioma: 1 = English, 2 = Español [Enter / Intro = {default}]: ").strip()
429      return "es" if (answer or default) == "2" else "en"
```

| Line | What it does |
|---|---|
| 426 | Receives nothing. Returns `en` or `es`. |
| 427 | Suggests the saved language: 2 if it is Spanish, 1 otherwise. |
| 428 | Asks in both languages at once, because it doesn't know yet which one you prefer. |
| 429 | If you just press Enter, `answer` is empty and `or` uses the suggested value. With 2 it returns Spanish; with anything else, English. |

### `ask_restart_mode`: restart or only monitor?

```python
432  def ask_restart_mode():
433      default = "1" if RESTART else "2"
434      return (input(msg("ask_mode", default=default)).strip() or default) != "2"
```

| Line | What it does |
|---|---|
| 432 | Receives nothing. Returns true if the router should be restarted. |
| 433 | Suggests what was chosen last time. |
| 434 | Asks. Anything other than 2 means monitor and restart. |

### `install_restart`: password and test

Only used if you chose to restart.

```python
437  def install_restart(settings):
438      """Asks for the router password, checks it and offers to test the restart."""
439      identity = router_identity()
440      if not (identity["mac"] or identity["web"]):
441          sys.exit(msg("no_identity"))
442      print(msg("close_page"))
443      user = input(msg("ask_user")).strip() or "admin"
444      password = getpass.getpass(msg("ask_password"))
445      client = find_client(user, password)
446      if not client:
447          sys.exit(msg("no_login"))
448      save_json(CONFIG, settings)
449      SECRET.write_bytes(dpapi(json.dumps(
450          {"client": client, "user": user, "password": password, "id": identity}).encode(), True))
451      if input(msg("ask_restart")).strip().lower() in ("y", "yes", "s", "si", "sí"):
452          save_json(STATE, {"attempts": [time.time()]})
453          if not restart_router():
454              sys.exit(msg("test_failed"))
```

| Line | What it does |
|---|---|
| 437 | Receives the settings that will have to be saved. |
| 438 | Description of the function. |
| 439 | Gets the identity of the router. |
| 440-441 | If it got neither the MAC nor the web signature, ends. |
| 442 | Asks you to close the router's page, because it can block the connection. |
| 443 | Asks for the user name. If you just press Enter, uses `admin`. |
| 444 | Asks for the password without showing it. |
| 445 | Finds the client type that works. |
| 446-447 | If there is none, warns you and ends. |
| 448 | Saves the settings in `config.json`. |
| 449-450 | Puts client, user name, password and identity together, encrypts them and saves them in `credentials.bin`. |
| 451 | Asks whether you want to test the restart. Only restarts if you answer yes, in English or Spanish, in lower or upper case. |
| 452 | Records the attempt, so that it counts towards the limits. |
| 453-454 | Restarts. If it fails, warns you and ends. |

### `install`, part one: language, network and router

`sys.exit(...)` shows a message and ends the program.

```python
457  def install():
458      global LANGUAGE, WIFI_NAME, ROUTER, PORT, RESTART
459      LANGUAGE = ask_language()
460      networks = connected_networks()
461      if not networks:
462          sys.exit(msg("connect_first"))
463      default = WIFI_NAME or networks[0]
464      WIFI_NAME = input(msg("ask_wifi", default=default)).strip() or default
465      if not on_network():
466          sys.exit(msg("wrong_wifi", wifi=WIFI_NAME))
467      RESTART = ask_restart_mode()
468      default = (read_json(CONFIG).get("router_ip")
469                 or read_gateway(output(["route", "print", "-4"])) or ROUTER)
470      ROUTER = input(msg("ask_router", default=default)).strip() or default
471      # some routers only offer a secure web page (443); the restart needs port 80
472      for PORT in (80,) if RESTART else (80, 443):
473          if probe_router(3)[0] < 100:
474              break
475      else:
476          print(msg("no_router", router=ROUTER))
477          print(powershell("Get-NetIPConfiguration | ForEach-Object { $_.InterfaceAlias + "
478                           f"'  IP: ' + $_.IPv4Address.IPAddress + '  {msg('gateway')}: ' "
479                           "+ $_.IPv4DefaultGateway.NextHop }"))
480          sys.exit(msg("check_address"))
```

| Line | What it does |
|---|---|
| 457 | Receives nothing. |
| 458 | `global` makes it possible to change, from here, five variables created outside the function. |
| 459 | Asks for the language. From here on, `msg` answers in the chosen one. |
| 460-462 | Looks at which networks you are connected to. If there are none, warns you and ends. |
| 463 | Suggested value: the Wi-Fi already configured or, if there is none, the current one. |
| 464 | `input` asks and waits. If you just press Enter, uses the suggested value. |
| 465-466 | If you are not connected to that Wi-Fi, warns you and ends. |
| 467 | Asks whether to restart or only monitor. |
| 468-469 | Suggested address: the one already saved, the gateway or the most common one, in that order. `or` keeps the first that has a value. |
| 470 | Asks for the router address. |
| 471 | Comment about the next lines. |
| 472-474 | Tries port 80 and, if it will only monitor, also 443. Keeps the first one that answers. |
| 475-479 | The `else` of a `for` runs if there was no `break`: the router doesn't answer, so it says so and shows the IP address and gateway of each connection, to help diagnose it. |
| 480 | Ends. |

### `install`, part two: save and create the task

```python
481      settings = {"language": LANGUAGE, "wifi_name": WIFI_NAME, "router_ip": ROUTER,
482                  "router_port": PORT, "restart": RESTART}
483      if RESTART:
484          install_restart(settings)
485      else:
486          save_json(CONFIG, settings)
487          SECRET.unlink(missing_ok=True)   # the password is not needed
488      res = create_task()
489      if "TASK_OK" not in res:
490          sys.exit(msg("task_failed") + "\n" + res)
491      print("\n" + msg("done", minutes=MINUTES_BETWEEN_CHECKS, log=LOG))
```

| Line | What it does |
|---|---|
| 481-482 | Prepares the settings that will be saved in `config.json`. |
| 483-484 | If it has to restart, asks for the password and checks it. |
| 485-486 | If it will only monitor, saves the settings. |
| 487 | Deletes the password of an earlier installation, as it is no longer needed. |
| 488 | Creates the Windows task. |
| 489-490 | If `TASK_OK` is not in the answer, shows the error and ends. |
| 491 | Confirms that everything is ready and says where the log is. |

## 9. Start-up

Although it is at the end, this is the first thing that decides what to do. The lines above only define functions; here is where they start being used.

### Choosing what to do

```python
494  if __name__ == "__main__":
495      command = sys.argv[1] if len(sys.argv) > 1 else ""
496      if command == "install":
497          install()
498      elif not WIFI_NAME:
499          log("ERROR   not configured: run install.cmd")
500      elif command == "status":
501          print(msg("on_network" if on_network() else "off_network", wifi=WIFI_NAME))
502          print(msg("measuring"))
503          result = measure(True)
504          print(": ".join(evaluate(result)) + home_details(result))
505      else:
506          try:
507              check()
508          except Exception as e:
509              log(f"ERROR   {type(e).__name__}: {e}")
```

| Line | What it does |
|---|---|
| 494 | True when the file is run directly. It is a common Python idiom. |
| 495 | Looks at whether a word was typed after the program name, such as `install`. |
| 496-497 | With `install`, installs. |
| 498-499 | If it has not been installed yet, it doesn't know which Wi-Fi to monitor: logs it and goes no further. |
| 500-501 | With `status`, says whether you are on the configured Wi-Fi… |
| 502 | …says that it is measuring… |
| 503 | …measures… |
| 504 | …and shows the verdict and the reason, joined with `:`, followed by the home details. |
| 505-507 | With no word, which is how the Windows task calls it, runs a normal check. |
| 508-509 | If an unexpected error occurs, writes it to the log. With no window, that is the only way to find out. |

## A complete example

It is 18:00, you are on the configured Wi-Fi and the connection starts to go wrong:

1. **18:00.** Windows runs the file and `check` calls `measure`. 30% of the packets are lost. `evaluate` says "bad" and `(1/3)` is logged.
2. **18:05.** It reads in `state.json` that there was already one failure. It goes wrong again: `(2/3)`.
3. **18:10.** Third bad one: `(3/3)`. As there are no recent restarts, it saves the attempt and calls `restart_router`.
4. **18:11.** The router stops answering and "RESTART under way" is logged.
5. **18:15.** Less than 10 minutes have passed since the attempt, so it ends without measuring.
6. **18:20 or 18:25.** It measures again. If all is well, it logs `GOOD` and the counter stays at 0.

# `wifi_watchdog.py` explained line by line

**English** · [Español](../es/codigo-explicado.md)

For readers who are not familiar with Python. No programming knowledge is needed: the first section explains the ideas that keep coming up, and the rest goes through the file from top to bottom.

## How to read this guide

- Each code block is a piece of the real program, with its line numbers. The table below it explains every line.
- The numbers in the first column of each table are the line numbers of the block above it.
- Line numbers match version 1.3. If you add or remove lines, they will no longer match.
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
  1  """Monitors the home internet connection and restarts the Mercusys router when it degrades.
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
 61  LANGUAGE = read_json(CONFIG).get("language", "en")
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
| 61 | Language chosen during installation: `en` or `es`. If none is saved, English. |

### `msg`: a text in the chosen language

The texts are in `messages.py`, in two dictionaries with the same labels: one in English (`en`) and one in Spanish (`es`). The program asks for `done` and doesn't need to know which language it is in.

```python
 64  def msg(key, **values):
 65      """Text in the chosen language, with its {blanks} filled in."""
 66      return MESSAGES[LANGUAGE][key].format(**values)
```

| Line | What it does |
|---|---|
| 64 | Receives the label of the text (`key`) and the data to fill it in. `**values` accepts any number of named values. |
| 65 | Description of the function. |
| 66 | Finds the language, then the text, and `format` replaces each blank, such as `{wifi}`, with its value. |

## 3. Utilities

### `log`: write to the log

Receives a text and adds it to the log with the date.

```python
 69  def log(text):
 70      DATA.mkdir(parents=True, exist_ok=True)
 71      if LOG.exists() and LOG.stat().st_size > 1_000_000:
 72          LOG.replace(LOG.with_suffix(".previous.log"))
 73      line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}"
 74      with LOG.open("a", encoding="utf-8") as f:
 75          f.write(line + "\n")
 76      print(line)
```

| Line | What it does |
|---|---|
| 69 | Defines the function `log`, which receives `text`. |
| 70 | Creates the data folder. `exist_ok=True` avoids an error if it already exists. |
| 71 | Checks whether the log exists and is larger than 1 MB. The `_` only make the number easier to read. |
| 72 | If so, renames it to `watchdog.previous.log`, replacing the previous one. |
| 73 | Prepares the line: date, time and the text. `%Y-%m-%d %H:%M:%S` is year-month-day and hour:minute:second. |
| 74 | Opens the file in `"a"` mode (append). `with` closes it automatically at the end. `utf-8` is the way the characters are stored. |
| 75 | Writes the line. `\n` is a line break. |
| 76 | Also shows it on screen, if there is a window. |

### `start`: start a Windows program

```python
 79  def start(command):
 80      return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
 81                              stderr=subprocess.STDOUT, text=True, encoding="oem",
 82                              errors="replace", creationflags=NO_WINDOW)
```

| Line | What it does |
|---|---|
| 79 | Receives the command to run, for example `ping`. |
| 80 | Starts it without waiting for it to finish. Sends it no keyboard input and collects what it writes. |
| 81 | Merges error messages with the rest and treats it all as text, using the character set of the Windows console (`oem`). |
| 82 | If a strange character appears, replaces it instead of failing, and opens no window. |

### `output`: start a program and wait for its answer

```python
 85  def output(command, limit=60):
 86      p = start(command)
 87      try:
 88          return p.communicate(timeout=limit)[0]
 89      except subprocess.TimeoutExpired:
 90          p.kill()
 91          return ""
```

| Line | What it does |
|---|---|
| 85 | Receives the command and a time limit, which is 60 seconds unless stated otherwise. |
| 86 | Starts the program with the previous function. |
| 87 | Begins an attempt that could fail. |
| 88 | Waits for it to finish and returns what it wrote. `[0]` picks the text. |
| 89 | If it goes over the time limit… |
| 90 | …closes that program… |
| 91 | …and returns an empty text. |

### `powershell`: run PowerShell code

```python
 94  def powershell(code):
 95      return output(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code])
```

| Line | What it does |
|---|---|
| 94 | Receives the code to run. |
| 95 | Calls PowerShell with that code. `-NoProfile` skips your personal configuration; `-ExecutionPolicy Bypass` allows it for this call only, without changing Windows. |

## 4. Network: where am I and how is it doing?

### `read_ssids`: find the Wi-Fi name

The SSID is the name of the Wi-Fi network.

```python
 98  # ---------- network ----------
 99  def read_ssids(text):
100      return [s.strip() for s in re.findall(r"^\s*SSID\s*:[ \t]*(.*)$", text, re.M)]
```

| Line | What it does |
|---|---|
| 98 | Comment that separates sections. |
| 99 | Receives the text Windows gives about the Wi-Fi. |
| 100 | Finds the lines that start with `SSID :` and keeps what comes after. `strip()` removes extra spaces. Requiring the line to start that way avoids confusion with `BSSID`, which is something else. |

### `connected_networks`: which networks am I connected to?

```python
103  def connected_networks():
104      ssids = read_ssids(output(["netsh", "wlan", "show", "interfaces"]))
105      if ssids:
106          return ssids
107      # Windows 11 can hide the SSID if location is turned off
108      profiles = powershell("(Get-NetConnectionProfile).Name").splitlines()
109      names = [p.strip() for p in profiles if p.strip()]
110      # Windows sometimes adds a number to the name ("HOME 2"), so it is also returned without it
111      return names + [re.sub(r" \d+$", "", n) for n in names]
```

| Line | What it does |
|---|---|
| 103 | Receives nothing. Returns a list of names. |
| 104 | Runs `netsh wlan show interfaces`, which describes the Wi-Fi, and extracts the names. |
| 105-106 | If it found any, returns them and ends. |
| 107 | Comment: Windows 11 can hide the name. |
| 108 | Plan B: asks PowerShell for the names of the connected networks and splits them into lines. |
| 109 | Removes extra spaces and empty lines. |
| 110-111 | Returns the names as they are and also without the final number, because Windows sometimes creates names such as `HOME 2`. |

### `on_network`: am I on the configured Wi-Fi?

```python
114  def on_network():
115      return bool(WIFI_NAME) and WIFI_NAME in connected_networks()
```

| Line | What it does |
|---|---|
| 114 | Receives nothing. Returns true or false. |
| 115 | True if there is a configured Wi-Fi **and** it is among the connected ones. |

### `read_band` and `read_gateway`: which band am I on and what is my first router?

Both look for one value inside a text given by Windows. They help to tell which part of the home network has a problem.

```python
118  def read_band(text):
119      """Wi-Fi band ('2.4 GHz', '5 GHz'...), or None if Windows does not show it."""
120      m = re.search(r":\s*(2[.,]4|5|6)\s*GHz\s*$", text, re.M)
121      return f"{m.group(1).replace(',', '.')} GHz" if m else None
122
123
124  def read_gateway(text):
125      """First router on the way out to the internet (the default route with the lowest metric)."""
126      routes = re.findall(r"^ *0\.0\.0\.0 +0\.0\.0\.0 +([\d.]+) +[\d.]+ +(\d+)", text, re.M)
127      return min(routes, key=lambda x: int(x[1]))[0] if routes else None
```

| Line | What it does |
|---|---|
| 118 | Receives the text of `netsh wlan show interfaces`. |
| 119 | Description of the function. |
| 120 | Finds a line ending in 2.4, 5 or 6 GHz. It doesn't look for the word "Band" because it changes with the language of Windows. |
| 121 | Returns the band, always with a point (`2.4 GHz`), or `None` if it is not there. |
| 124 | Receives the Windows routing table. |
| 125 | Description of the function. |
| 126 | Finds the default routes, which start with `0.0.0.0 0.0.0.0`, and takes the gateway and the metric of each. |
| 127 | Returns the gateway with the lowest metric, which is the one Windows uses. If there is none, `None`. |

### `probe_router`: does the router answer?

Tries to connect several times to its web page.

```python
130  def probe_router(n):
131      """(% of failures, average ms) connecting to the router's web page; does not rely on ping."""
132      ms = []
133      for i in range(n):
134          if i:
135              time.sleep(0.3)
136          t = time.monotonic()
137          try:
138              socket.create_connection((ROUTER, 80), timeout=2).close()
139              ms.append((time.monotonic() - t) * 1000)
140          except OSError:
141              pass
142      return round(100 * (1 - len(ms) / n)), (sum(ms) / len(ms) if ms else None)
```

| Line | What it does |
|---|---|
| 130 | Receives `n`, the number of attempts. |
| 131 | Description of the function. |
| 132 | Empty list that will hold the times, in milliseconds. |
| 133 | Repeats `n` times. `i` counts up from 0. |
| 134-135 | On every attempt except the first, waits 0.3 seconds beforehand. |
| 136 | Starts the stopwatch. |
| 137 | Begins the attempt. |
| 138 | Connects to port 80 of the router, the one for its web page, with a 2-second limit, and closes straight away. |
| 139 | If it works, records the time. Multiplies by 1000 to go from seconds to milliseconds. |
| 140-141 | If it fails, does nothing (`pass`): since that time is missing from the list, it will count as a failure. |
| 142 | Returns two values: the percentage of failures and the average time, or `None` if it never answered. `len` counts items and `sum` adds them up. |

### `router_identity`: recognise your router

```python
145  def router_identity():
146      """MAC address of the router or, if Windows does not give it, the signature of its web page."""
147      m = re.search(r"(?:[0-9a-f]{2}-){5}[0-9a-f]{2}", output(["arp", "-a", ROUTER]), re.I)
148      return {"mac": m.group(0).lower() if m else None, "web": web_signature()}
```

| Line | What it does |
|---|---|
| 145 | Receives nothing. |
| 146 | Description of the function. |
| 147 | Asks Windows for the router's **MAC** address, its factory number, using `arp`. The pattern looks for six pairs of digits or letters separated by hyphens, such as `a1-b2-c3-d4-e5-f6`. |
| 148 | Returns a dictionary with the MAC, if found, and the signature of its web page. |

### `web_signature`: a second way to recognise it

```python
151  def web_signature():
152      direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
153      try:
154          with direct.open(f"http://{ROUTER}/", timeout=10) as r:
155              html = r.read(500_000).decode("utf-8", "replace")
156      except OSError:
157          return None
158      title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
159      return f"{title.group(1).strip() if title else ''}|{'mercusys' in html.lower()}"
```

| Line | What it does |
|---|---|
| 151 | Receives nothing. |
| 152 | Prepares a direct connection, without going through intermediaries (**proxy**). |
| 153 | Begins the attempt. |
| 154 | Opens the router's page, with a 10-second limit. |
| 155 | Reads at most 500,000 bytes and turns them into text. |
| 156-157 | If that is not possible, returns `None`. |
| 158 | Finds the page title, which is what goes between `<title>` and `</title>`. |
| 159 | Returns the title and whether the word "mercusys" appears, separated by `\|`. |

### `is_same_router`: is it the one from the installation?

```python
162  def is_same_router(saved, current):
163      if saved["mac"] and current["mac"]:
164          return saved["mac"] == current["mac"]
165      return bool(saved["web"]) and saved["web"] == current["web"]
```

| Line | What it does |
|---|---|
| 162 | Receives the identity saved during installation and the current one. |
| 163-164 | If it has the MAC of both, answers whether they are equal. |
| 165 | If either MAC is missing, compares the web signature. `bool(...)` requires a saved signature to exist. |

### `read_ping`: interpret the ping output

```python
168  def read_ping(text, sent):
169      """Returns (% lost, average ms). Only lines with TTL= count."""
170      ms = [int(m.group(1)) for l in text.splitlines() if "TTL=" in l.upper()
171            for m in [re.search(r"[=<]\s*(\d+)\s*ms", l)] if m]
172      return round(100 * (1 - len(ms) / sent)), (sum(ms) / len(ms) if ms else None)
```

| Line | What it does |
|---|---|
| 168 | Receives the text produced by `ping` and how many packets were sent. |
| 169 | Description of the function. |
| 170 | Goes through the lines containing `TTL=`, which only appears in real replies, and saves the number of milliseconds. |
| 171 | Finds that number: it comes after `=` or `<` and before `ms`. If there is none, discards the line. |
| 172 | Returns the percentage lost and the average, as in line 142. |

### `pings`: ping several places at once

```python
175  def pings(targets, n):
176      ps = [start(["ping", "-n", str(n), "-w", "2000", t]) for t in targets]
177      return [read_ping(p.communicate()[0], n) for p in ps]
```

| Line | What it does |
|---|---|
| 175 | Receives the destinations and the number of packets. |
| 176 | Starts one `ping` per destination without waiting, so they run at the same time. `-n` is the count and `-w` `2000` the milliseconds to wait. |
| 177 | Waits for them to finish and returns the result of each. |

### `network_bytes`: how much the PC has transferred

```python
180  def network_bytes():
181      for l in output(["netstat", "-e"]).splitlines():
182          m = re.search(r"(\d+)\s+(\d+)\s*$", l)
183          if m:
184              return int(m.group(1)) + int(m.group(2))
185      return 0
```

| Line | What it does |
|---|---|
| 180 | Receives nothing. |
| 181 | Runs `netstat -e`, which shows the network totals, and goes through its lines. |
| 182 | Looks for a line ending in two numbers: bytes received and sent. |
| 183-184 | At the first one it finds, returns the sum of both. |
| 185 | If it finds none, returns 0. |

### `download`: one of the parallel downloads

Several copies of this function run at once, each in its own **thread** (a parallel task). They save nothing to disk.

```python
188  def download(parts, i, stop, warnings):
189      """One of the parallel downloads. Adds what it receives to parts[i]."""
190      con = http.client.HTTPSConnection("speed.cloudflare.com", timeout=10)
191      try:
192          while not stop.is_set():
193              # in 10 MB parts, because requesting 100 MB at once failed
194              con.request("GET", "/__down?bytes=10000000", headers={"User-Agent": "Mozilla/5.0"})
195              r = con.getresponse()
196              if r.status != 200:
197                  warnings.append(f"response {r.status}")
198                  break
199              while not stop.is_set():
200                  chunk = r.read(16384)
201                  if not chunk:
202                      break
203                  parts[i] += len(chunk)
204      except (OSError, http.client.HTTPException) as e:
205          warnings.append(type(e).__name__)
206      finally:
207          con.close()
```

| Line | What it does |
|---|---|
| 188 | Receives the list where received data is counted, which download this is, the stop signal and the list of failures. |
| 189 | Description of the function. |
| 190 | Prepares a secure connection to Cloudflare's speed test server. If 10 seconds pass without an answer, it raises an error. |
| 191 | Begins the attempt. |
| 192 | Repeats until the stop signal is given. |
| 193 | Comment about the next line. |
| 194 | Requests a 10 MB part. `User-Agent` is the name it introduces itself with, as a browser does. |
| 195 | Receives the beginning of the response. |
| 196-198 | Code 200 means "OK". If a different one arrives, records it as a failure and ends (`break`). |
| 199 | Reads data until the stop signal is given. |
| 200 | Reads a chunk of up to 16,384 bytes. It replaces the previous one, which is discarded. |
| 201-202 | If nothing else arrives, this part is finished and it requests another. |
| 203 | Adds the size of the chunk to its slot in the list. `+=` means "add to what was there". |
| 204-205 | If the connection drops, records the type of error. |
| 206-207 | Always closes the connection, whether or not there was an error. |

### `measure_speed`: measure the download speed

Starts all the downloads, regularly checks how much they have received in total and works out the rate.

```python
210  def measure_speed():
211      """Download Mbps adding up several downloads; None if it could not be measured."""
212      parts, warnings, stop = [0] * DOWNLOADS, [], threading.Event()
213      threads = [threading.Thread(target=download, args=(parts, i, stop, warnings), daemon=True)
214                 for i in range(DOWNLOADS)]
215      for t in threads:
216          t.start()
217      marks, deadline = [], time.monotonic() + TEST_SECONDS
218      while (time.monotonic() < deadline and sum(parts) < TEST_MB * 1e6
219             and any(t.is_alive() for t in threads)):
220          time.sleep(0.2)
221          if sum(parts):
222              marks.append((time.monotonic(), sum(parts)))
223      stop.set()
```

| Line | What it does |
|---|---|
| 210 | Receives nothing. |
| 211 | Description of the function. |
| 212 | Prepares one slot set to zero per download, an empty list for failures and the stop signal. |
| 213-214 | Creates the threads, one per download. `daemon=True` lets the program close without waiting for them. |
| 215-216 | Starts them. |
| 217 | Prepares an empty list of readings and works out the time limit. |
| 218-219 | Repeats while there is time left, the megabytes in `TEST_MB` have not been reached and at least one download is still alive. `1e6` is one million. |
| 220 | Waits 0.2 seconds. |
| 221-222 | If anything has arrived, records the time and the total received by all of them. |
| 223 | Gives the stop signal to all of them at once. |

```python
224      if warnings:
225          log(f"WARNING speed test failures: {', '.join(warnings)}")
226      if len(marks) < 2:
227          return None
228      # leaves out the first 2 MB (the ramp-up) if at least 1 MB more arrives afterwards
229      end = marks[-1]
230      begin = next((m for m in marks if m[1] >= 2e6), marks[0])
231      if end[1] - begin[1] < 1e6:
232          begin = marks[0]
233      return (end[1] - begin[1]) * 8 / 1e6 / (end[0] - begin[0])
```

| Line | What it does |
|---|---|
| 224-225 | If there were failures, writes them to the log. |
| 226-227 | With fewer than two readings it cannot be calculated: returns "no data". |
| 228 | Comment about the next lines. |
| 229 | Takes the last reading as the end. |
| 230 | Takes the first reading with 2 MB or more as the start, to leave out the ramp-up. If there is none, uses the very first. |
| 231-232 | If less than 1 MB arrived from there on, uses the first reading. |
| 233 | Calculates the Mbps: bytes received between start and end, times 8 gives bits, divided by one million gives megabits, divided by the seconds elapsed. |

### `measure`: gather all the measurements

```python
236  def measure(with_speed):
237      r = {"router": probe_router(5), "band": read_band(output(["netsh", "wlan", "show", "interfaces"]))}
238      gateway = read_gateway(output(["route", "print", "-4"]))
239      # without a second router at home, the gateway is the router itself
240      home = {"gateway": gateway, "router": ROUTER} if gateway not in (None, ROUTER) else {"router": ROUTER}
241      before, t = network_bytes(), time.monotonic()
242      # it is enough for one of the two targets to answer well
243      results = pings([*TARGETS, *home.values()], 20)
244      r["internet"] = min(results[:len(TARGETS)], key=lambda x: (x[0], x[1] or 9999))
245      r["home"] = dict(zip(home, results[len(TARGETS):]))
246      r["traffic"] = max(0, network_bytes() - before) * 8 / 1e6 / (time.monotonic() - t)
247      free = r["traffic"] < BUSY_TRAFFIC
248      r["mbps"] = (measure_speed() if with_speed and MIN_SPEED and free
249                   and r["internet"][0] < 100 else None)
250      return r
```

| Line | What it does |
|---|---|
| 236 | Receives whether speed should be measured this time. |
| 237 | Creates the dictionary `r` with the result of 5 router probes and the Wi-Fi band. |
| 238 | Finds the gateway, the first router your connection goes through. |
| 239-240 | Prepares the list of routers at home. If the gateway is a different device, such as a mesh Wi-Fi system, both are measured; otherwise, only the router. |
| 241 | Records the bytes transferred so far and the time. |
| 242 | Comment about the next lines. |
| 243 | Sends 20 pings at once to the two Internet destinations and the routers at home. The `*` unpacks one list inside another. |
| 244 | Of the first two results, the Internet ones, keeps the best: `min` picks the one with the least loss and, if tied, the shortest time. `lambda` is a small function that says what to compare. |
| 245 | Saves the other results with the name of each router. `zip` pairs them up. |
| 246 | Calculates how much the PC used the network during those pings, in Mbps. |
| 247 | `free` is true if that usage is below 2 Mbps. |
| 248-249 | Measures speed only if it is due, it is not disabled, the network is free and there is Internet. Otherwise, saves `None`. |
| 250 | Returns all the measurements. |


### `evaluate`: good or bad?

This is where the criteria are. It stops at the first `return` that applies, so the order matters.

```python
253  def evaluate(r):
254      """('good' | 'bad' | 'ignore', reason)"""
255      if r["router"][0] >= 60:
256          return "ignore", "the router barely answers"
257      if r["internet"][0] == 100:
258          return "bad", "no internet"
259      loss, ms = r["internet"]
260      if r["traffic"] >= BUSY_TRAFFIC:
261          return "good", f"network in use at {r['traffic']:.1f} Mbps"
262      details = f"loss {loss}%, latency {ms:.0f} ms"
263      if r["mbps"] is not None:
264          details += f", download {r['mbps']:.1f} Mbps"
265      bad = (loss > MAX_PACKET_LOSS or ms > MAX_LATENCY
266             or (r["mbps"] is not None and r["mbps"] < MIN_SPEED))
267      return ("bad" if bad else "good"), details
```

| Line | What it does |
|---|---|
| 253 | Receives the measurements. |
| 254 | Description: returns a verdict and its reason. |
| 255-256 | If 60% or more of the router probes fail, "ignore". |
| 257-258 | If 100% of the pings are lost, "bad": there is no Internet. |
| 259 | Splits loss and latency into two variables. |
| 260-261 | If your PC was using the network, "good", and shows the rate with one decimal (`:.1f`). |
| 262 | Prepares the text with the measurements. `:.0f` means no decimals. |
| 263-264 | If speed was measured, adds it to the text. |
| 265-266 | `bad` is true if loss is too high, **or** latency is too high, **or** the measured speed is below the minimum. |
| 267 | Returns the verdict and the text. |

### `home_details`: what is happening at home

```python
270  def home_details(r):
271      """Wi-Fi band and response of each router at home. Only for the log: it decides nothing."""
272      parts = [f"Wi-Fi {r['band']}"] if r["band"] else []
273      for name, (loss, ms) in r["home"].items():
274          parts.append(f"{name} no reply" if ms is None
275                       else f"{name} {ms:.0f} ms" + (f" (loss {loss}%)" if loss else ""))
276      return "  | " + ", ".join(parts)
```

| Line | What it does |
|---|---|
| 270 | Receives the measurements. |
| 271 | Description: it only prepares text for the log, it decides nothing. |
| 272 | Starts a list with the Wi-Fi band, if known. |
| 273 | Goes through the routers measured: name, loss and time. |
| 274-275 | Adds its average time, and the loss only if there is any. If it never answered, `no reply`. |
| 276 | Joins the parts with commas and separates them from the rest of the line with `|`. |

## 5. Encrypting the password (advanced)

This is the hardest part because it talks directly to Windows. The idea is simple: data goes in and comes out encrypted, or the other way round. Only your Windows user can decrypt it.

### `Blob`: the format Windows understands

```python
279  # ---------- password encrypted with your Windows user (DPAPI) ----------
280  class Blob(ctypes.Structure):
281      _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]
```

| Line | What it does |
|---|---|
| 279 | Comment that separates sections. |
| 280 | `class` defines a custom data type, here with the shape Windows asks for. |
| 281 | It has two parts: `n`, the size, and `p`, the memory address where the data is. |

### `dpapi`: encrypt or decrypt

```python
284  def dpapi(data, encrypt):
285      function = getattr(ctypes.WinDLL("crypt32", use_last_error=True),
286                         "CryptProtectData" if encrypt else "CryptUnprotectData")
287      function.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
288                           ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(Blob)]
289      function.restype = ctypes.c_int
290      buf = ctypes.create_string_buffer(data, len(data))
291      src, dst = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
292      if not function(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
293          raise ctypes.WinError(ctypes.get_last_error())
294      try:
295          return ctypes.string_at(dst.p, dst.n)
296      finally:
297          free = ctypes.WinDLL("kernel32").LocalFree
298          free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
299          free(ctypes.cast(dst.p, ctypes.c_void_p))
```

| Line | What it does |
|---|---|
| 284 | Receives the data and whether to encrypt (`True`) or decrypt (`False`). |
| 285-286 | Takes the encrypt or decrypt function from Windows, as needed. |
| 287-288 | Declares what types of data that function receives. |
| 289 | Declares that it returns a number: 0 if it failed. |
| 290 | Copies the data to an area of memory. |
| 291 | Prepares two `Blob`: an input one with that data and an empty one for the result. |
| 292-293 | Calls Windows. If it fails, `raise` triggers an error with Windows' explanation. The `1` asks it not to show any windows. |
| 294-295 | Copies the result and returns it. |
| 296-299 | `finally` always runs, whether or not there was an error. It frees the memory Windows reserved. |

## 6. Talking to the router

### `connect`: log in

```python
302  # ---------- router ----------
303  def connect(client, user, password):
304      import tplinkrouterc6u
305      r = getattr(tplinkrouterc6u, client)(f"http://{ROUTER}", password, user, timeout=15)
306      r.authorize()
307      return r
```

| Line | What it does |
|---|---|
| 302 | Comment that separates sections. |
| 303 | Receives the client type, the user name and the password. |
| 304 | Loads the router library. It is done here so that it is loaded only when needed. |
| 305 | Creates the connection with the chosen type. `getattr` finds a tool by its name. |
| 306 | Logs in. If the password is wrong, it raises an error. |
| 307 | Returns the connection, ready to use. |

### `disconnect`: log out

```python
310  def disconnect(r):
311      try:
312          r.logout()
313      except Exception:
314          pass
```

| Line | What it does |
|---|---|
| 310 | Receives the connection. |
| 311-312 | Tries to log out. |
| 313-314 | If it fails, no problem: the router will close the session by itself. |

### `restart_router`: restart and verify it

```python
317  def restart_router():
318      """Restarts the router and verifies that it really stops answering."""
319      s = json.loads(dpapi(SECRET.read_bytes(), False))
320      if not is_same_router(s["id"], router_identity()):
321          log(f"NOT restarting: the device at {ROUTER} is not the router from the installation")
322          return False
323      try:
324          r = connect(s["client"], s["user"], s["password"])
325      except Exception as e:
326          log(f"NOT restarting: could not log in to the router ({type(e).__name__}: {e})")
327          return False
328      try:
329          r.reboot()
330      except Exception as e:
331          log(f"Warning while requesting the restart ({type(e).__name__}); checking if it went down")
332      end = time.monotonic() + 90
333      while time.monotonic() < end:
334          if probe_router(3)[0] == 100:
335              log("RESTART under way: the router has stopped answering")
336              return True
337          time.sleep(2)
338      log("The router did not restart: it kept answering for 90 seconds")
339      disconnect(r)
340      return False
```

| Line | What it does |
|---|---|
| 317 | Receives nothing. Returns whether the restart worked. |
| 318 | Description of the function. |
| 319 | Reads the encrypted file, decrypts it and turns it into a dictionary. |
| 320-322 | If it is not the same router as in the installation, writes it to the log and stops **without sending the password**. |
| 323-324 | Tries to log in. |
| 325-327 | If it can't, logs the error and ends. `type(e).__name__` is the type of error. |
| 328-329 | Requests the restart. |
| 330-331 | If there is an error it is logged, but the function continues: the router may switch off before answering. |
| 332 | Works out the deadline: 90 seconds from now. |
| 333 | Repeats until then. |
| 334-336 | If the router answers none of 3 probes, it has gone down: logs it and returns true. |
| 337 | If it still answers, waits 2 seconds and looks again. |
| 338-340 | If the 90 seconds pass and it is still on, logs it, logs out and returns false. |

## 7. `check`: the heart of the program

This is what Windows runs every 5 minutes. It decides whether to measure, what to log and whether to restart.

### First part: is a measurement needed?

```python
343  # ---------- commands ----------
344  def check():
345      s, now = read_json(STATE), time.time()
346      if not on_network():
347          if s.get("failures"):
348              save_json(STATE, {**s, "failures": 0})
349          return
350      attempts = [t for t in s.get("attempts", []) if now - t < 86400]
351      if attempts and now - attempts[-1] < 600:
352          return  # just restarted: let it boot
353      # if the computer has been asleep, old failures do not count
354      recent = now - s.get("last_check", 0) < MINUTES_BETWEEN_CHECKS * 60 * 3
355      failures = s.get("failures", 0) if recent else 0
356      due = bool(failures) or now - s.get("last_speed", 0) >= MINUTES_BETWEEN_SPEED_TESTS * 60
```

| Line | What it does |
|---|---|
| 343 | Comment that separates sections. |
| 344 | Receives nothing. |
| 345 | Loads the memory into `s` (for *state*) and the current time into `now`, in seconds. |
| 346 | If you are not on the configured Wi-Fi… |
| 347-348 | …and there were accumulated failures, sets them to zero. `{**s, "failures": 0}` is a copy of `s` with that value changed. |
| 349 | Ends without measuring. |
| 350 | Takes the previous restart attempts and keeps those from the last 24 hours (86,400 seconds). |
| 351-352 | If the last one was less than 10 minutes ago (600 seconds), ends to let the router boot. |
| 353 | Comment about the next lines. |
| 354 | `recent` is true if the last check was less than 15 minutes ago: 5 minutes × 60 seconds × 3. |
| 355 | Recovers the failures in a row only if the last check is recent. Otherwise, starts at 0. |
| 356 | `due` is true if there are accumulated failures or 30 minutes have passed since the last speed test. |

```python
357      r = measure(due)
358      verdict, reason = evaluate(r)
359      failures = {"bad": failures + 1, "good": 0, "ignore": failures}[verdict]
360      log(f"{verdict.upper():8}{reason}"
361          + (f"  ({failures}/{FAILURES_BEFORE_RESTART})" if verdict == "bad" else "")
362          + home_details(r))
363      s = {"failures": failures, "attempts": attempts, "last_check": now,
364           "last_speed": now if r["mbps"] is not None else s.get("last_speed", 0)}
```

| Line | What it does |
|---|---|
| 357 | Takes the measurements. |
| 358 | Evaluates them and gets a verdict and a reason. |
| 359 | Updates the counter: "bad" adds one, "good" sets it to 0 and "ignore" leaves it as is. |
| 360-362 | Logs the result in upper case, padded to 8 characters so that it lines up. If it is bad, adds the counter, for example `(2/3)`. The home details go at the end. |
| 363-364 | Prepares the new memory: failures, attempts, time of this check and time of the last speed test. |

### Second part: is a restart needed?

```python
365      if verdict == "bad" and failures >= FAILURES_BEFORE_RESTART:
366          if len(attempts) >= MAX_RESTARTS_PER_DAY:
367              log("Not restarting: maximum attempts in 24 hours reached")
368          elif attempts and now - attempts[-1] < HOURS_BETWEEN_RESTARTS * 3600:
369              log("Not restarting: the last attempt is too recent")
370          else:
371              # saved beforehand, so that a failure can never cause a restart loop
372              s.update(failures=0, attempts=attempts + [now])
373              save_json(STATE, s)
374              restart_router()
375      save_json(STATE, s)
```

| Line | What it does |
|---|---|
| 365 | Only continues if this check is bad and there have been 3 or more in a row. |
| 366-367 | If the maximum of 3 attempts in 24 hours has been reached, logs it and does not restart. |
| 368-369 | If the last attempt was less than 2 hours ago (multiplied by 3600 to convert to seconds), it doesn't restart either. |
| 370 | In any other case, restarts. |
| 371 | Comment about the next lines. |
| 372-373 | Sets the failures to 0, adds this attempt and saves it **before** restarting. That way the limits hold even if something fails. |
| 374 | Restarts the router. |
| 375 | Saves the memory. It is outside the `if`, so it always happens when this point is reached. |

## 8. Installation

### `create_task`: schedule it in Windows (advanced)

Prepares a text with PowerShell code and runs it. The pieces `$a`, `$t` and `$s` are PowerShell variables.

```python
378  def create_task():
379      py = Path(sys.executable).with_name("pythonw.exe")
380      q = lambda p: str(p).replace("'", "''")
381      return powershell(
382          "$ErrorActionPreference='Stop';"
383          f"$a=New-ScheduledTaskAction -Execute '{q(py)}' -Argument '\"{q(Path(__file__).resolve())}\"';"
384          "$t=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) "
385          f"-RepetitionInterval (New-TimeSpan -Minutes {MINUTES_BETWEEN_CHECKS});"
386          "$s=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
387          "-StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10);"
388          "Register-ScheduledTask -TaskName wifi-watchdog -Action $a -Trigger $t -Settings $s -Force|Out-Null;"
389          "'TASK_OK'")
```

| Line | What it does |
|---|---|
| 378 | Receives nothing. |
| 379 | Finds `pythonw.exe`, the windowless Python, next to the Python being used. |
| 380 | Small function that doubles the single quotes in a path, so that PowerShell doesn't get confused. |
| 381 | Runs the code made up of the following lines and returns its answer. |
| 382 | If anything fails, stop. |
| 383 | **What** to run: `pythonw.exe` with this same file (`__file__`). |
| 384-385 | **When**: starting one minute from now and repeating every 5 minutes. |
| 386-387 | **How**: also on battery, catching up on missed runs, never two at once and for 10 minutes at most. |
| 388 | Registers the task under the name `wifi-watchdog`. `-Force` replaces the previous one. |
| 389 | If everything went well, writes `TASK_OK` as a signal. |

### `ask_language`: choose the language

```python
392  def ask_language():
393      default = "2" if LANGUAGE == "es" else "1"
394      answer = input(f"Language / Idioma: 1 = English, 2 = Español [Enter / Intro = {default}]: ").strip()
395      return "es" if (answer or default) == "2" else "en"
```

| Line | What it does |
|---|---|
| 392 | Receives nothing. Returns `en` or `es`. |
| 393 | Suggests the saved language: 2 if it is Spanish, 1 otherwise. |
| 394 | Asks in both languages at once, because it doesn't know yet which one you prefer. |
| 395 | If you just press Enter, `answer` is empty and `or` uses the suggested value. With 2 it returns Spanish; with anything else, English. |

### `install`, part one: language, network and router

`sys.exit(...)` shows a message and ends the program.

```python
398  def install():
399      global LANGUAGE, WIFI_NAME, ROUTER
400      LANGUAGE = ask_language()
401      networks = connected_networks()
402      if not networks:
403          sys.exit(msg("connect_first"))
404      default = WIFI_NAME or networks[0]
405      WIFI_NAME = input(msg("ask_wifi", default=default)).strip() or default
406      if not on_network():
407          sys.exit(msg("wrong_wifi", wifi=WIFI_NAME))
408      ROUTER = input(msg("ask_router", default=ROUTER)).strip() or ROUTER
409      if probe_router(3)[0] == 100:
410          print(msg("no_router", router=ROUTER))
411          print(powershell("Get-NetIPConfiguration | ForEach-Object { $_.InterfaceAlias + "
412                           f"'  IP: ' + $_.IPv4Address.IPAddress + '  {msg('gateway')}: ' "
413                           "+ $_.IPv4DefaultGateway.NextHop }"))
414          sys.exit(msg("check_address"))
415      identity = router_identity()
416      if not (identity["mac"] or identity["web"]):
417          sys.exit(msg("no_identity"))
```

| Line | What it does |
|---|---|
| 398 | Receives nothing. |
| 399 | `global` makes it possible to change, from here, three variables created outside the function. |
| 400 | Asks for the language. From here on, `msg` answers in the chosen one. |
| 401-403 | Looks at which networks you are connected to. If there are none, warns you and ends. |
| 404 | Suggested value: the Wi-Fi already configured or, if there is none, the current one. |
| 405 | `input` asks and waits. If you just press Enter, uses the suggested value. |
| 406-407 | If you are not connected to that Wi-Fi, warns you and ends. |
| 408 | Asks for the router address in the same way. |
| 409-410 | If the router answers none of 3 probes, says so… |
| 411-413 | …shows the IP address and gateway of each connection, to help diagnose it… |
| 414 | …and ends. |
| 415 | Gets the identity of the router. |
| 416-417 | If it got neither the MAC nor the web signature, ends. |

### `install`, part two: password

```python
418      print(msg("close_page"))
419      user = input(msg("ask_user")).strip() or "admin"
420      password = getpass.getpass(msg("ask_password"))
421      for client in CLIENTS:
422          try:
423              r = connect(client, user, password)
424              print(msg("connected", model=r.get_firmware().model or "router"))
425              disconnect(r)
426              break
427          except Exception as e:
428              print(f"  {client}: {type(e).__name__}: {str(e)[:150]}")
429              if "wrong password" in str(e).lower():
430                  sys.exit(msg("wrong_password"))
431              time.sleep(2)
432      else:
433          sys.exit(msg("no_login"))
434      save_json(CONFIG, {"language": LANGUAGE, "wifi_name": WIFI_NAME, "router_ip": ROUTER})
435      SECRET.write_bytes(dpapi(json.dumps(
436          {"client": client, "user": user, "password": password, "id": identity}).encode(), True))
```

| Line | What it does |
|---|---|
| 418 | Asks you to close the router's page, because it can block the connection. |
| 419 | Asks for the user name. If you just press Enter, uses `admin`. |
| 420 | Asks for the password without showing it. |
| 421 | Tries the four client types one by one. |
| 422-424 | Tries to log in and, if it can, shows the router model. |
| 425-426 | Logs out and stops trying (`break`). |
| 427-428 | If it fails, shows the reason, up to 150 characters. |
| 429-430 | If the router says the password is wrong, ends, so as not to lock it with more attempts. |
| 431 | Waits 2 seconds before trying the next one. |
| 432-433 | The `else` of a `for` runs if there was no `break`: none worked, so it warns you and ends. |
| 434 | Saves the language, the Wi-Fi name and the router address in `config.json`. |
| 435-436 | Puts client, user name, password and identity together, encrypts them and saves them in `credentials.bin`. |

### `install`, part three: test and task

```python
437      if input(msg("ask_restart")).strip().lower() in ("y", "yes", "s", "si", "sí"):
438          save_json(STATE, {"attempts": [time.time()]})
439          if not restart_router():
440              sys.exit(msg("test_failed"))
441      res = create_task()
442      if "TASK_OK" not in res:
443          sys.exit(msg("task_failed") + "\n" + res)
444      print("\n" + msg("done", minutes=MINUTES_BETWEEN_CHECKS, log=LOG))
```

| Line | What it does |
|---|---|
| 437 | Asks whether you want to test the restart. Only restarts if you answer yes, in English or Spanish, in lower or upper case. |
| 438 | Records the attempt, so that it counts towards the limits. |
| 439-440 | Restarts. If it fails, warns you and doesn't create the task. |
| 441 | Creates the Windows task. |
| 442-443 | If `TASK_OK` is not in the answer, shows the error and ends. |
| 444 | Confirms that everything is ready and says where the log is. |

## 9. Start-up

Although it is at the end, this is the first thing that decides what to do. The lines above only define functions; here is where they start being used.

### Choosing what to do

```python
447  if __name__ == "__main__":
448      command = sys.argv[1] if len(sys.argv) > 1 else ""
449      if command == "install":
450          install()
451      elif not WIFI_NAME:
452          log("ERROR   not configured: run install.cmd")
453      elif command == "status":
454          print(msg("on_network" if on_network() else "off_network", wifi=WIFI_NAME))
455          print(msg("measuring"))
456          result = measure(True)
457          print(": ".join(evaluate(result)) + home_details(result))
458      else:
459          try:
460              check()
461          except Exception as e:
462              log(f"ERROR   {type(e).__name__}: {e}")
```

| Line | What it does |
|---|---|
| 447 | True when the file is run directly. It is a common Python idiom. |
| 448 | Looks at whether a word was typed after the program name, such as `install`. |
| 449-450 | With `install`, installs. |
| 451-452 | If it has not been installed yet, it doesn't know which Wi-Fi to monitor: logs it and goes no further. |
| 453-454 | With `status`, says whether you are on the configured Wi-Fi… |
| 455 | …says that it is measuring… |
| 456 | …measures… |
| 457 | …and shows the verdict and the reason, joined with `:`, followed by the home details. |
| 458-460 | With no word, which is how the Windows task calls it, runs a normal check. |
| 461-462 | If an unexpected error occurs, writes it to the log. With no window, that is the only way to find out. |

## A complete example

It is 18:00, you are on the configured Wi-Fi and the connection starts to go wrong:

1. **18:00.** Windows runs the file and `check` calls `measure`. 30% of the packets are lost. `evaluate` says "bad" and `(1/3)` is logged.
2. **18:05.** It reads in `state.json` that there was already one failure. It goes wrong again: `(2/3)`.
3. **18:10.** Third bad one: `(3/3)`. As there are no recent restarts, it saves the attempt and calls `restart_router`.
4. **18:11.** The router stops answering and "RESTART under way" is logged.
5. **18:15.** Less than 10 minutes have passed since the attempt, so it ends without measuring.
6. **18:20 or 18:25.** It measures again. If all is well, it logs `GOOD` and the counter stays at 0.

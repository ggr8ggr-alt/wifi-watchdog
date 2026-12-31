# wifi-watchdog: how the code works

**English** · [Español](../es/guia-tecnica.md)

The files, how they relate and the path through `wifi_watchdog.py`. For daily use, see the [user guide](user-guide.md). For every single line, see the [code walkthrough](code-walkthrough.md).

## 1. The general idea

All the logic is in a single file, `wifi_watchdog.py`. The English and Spanish texts are kept separately, in `messages.py`. The three `.cmd` files are shortcuts that save you typing commands. The program does not stay open: Windows runs it every 5 minutes, it performs one check and ends. Since it loses its memory when it ends, it saves what it needs to remember in a file.

## 2. How the files relate

```mermaid
flowchart TD
    I["install.cmd<br>opened by you"] -->|install| V
    E["status.cmd<br>opened by you"] -->|status| V
    T["Task Scheduler<br>every 5 minutes"] -->|no command| V
    V["wifi_watchdog.py<br>all the logic"]
    M["messages.py<br>English and Spanish texts"] -->|texts| V
    V -->|reads and writes| D["Data folder<br>config.json, credentials.bin, state.json, watchdog.log"]
    V -->|measures| N["Internet<br>1.1.1.1, 8.8.8.8, speed.cloudflare.com"]
    V -->|logs in and restarts| R["Router<br>via the tplinkrouterc6u library"]
```

**Program folder**

| File | Relation to the others |
|---|---|
| `install.cmd` | Finds Python 3.10 or later, creates the `venv` environment, installs the library from `requirements.txt` in it and runs `wifi_watchdog.py install`. |
| `status.cmd` | Runs `wifi_watchdog.py status` and shows the last 20 lines of `watchdog.log`. |
| `window.cmd` | Opens `window.py` with `pythonw.exe`, without a console. |
| `uninstall.cmd` | Does not use Python: removes the Windows task and the whole data folder. |
| `wifi_watchdog.py` | Contains the settings and all the logic. |
| `messages.py` | The texts of the installer and `status.cmd` in both languages. Loaded by `wifi_watchdog.py` at start-up. |
| `window.py` | The window, made with Tkinter, which comes with Python. It uses the functions in `wifi_watchdog.py` to measure and restart. |
| `log_reader.py` | Turns each line of the log into a dictionary for the window. |

**Data folder:** `%LOCALAPPDATA%\wifi-watchdog`

| File | Who creates it and who uses it |
|---|---|
| `venv` | A dedicated Python with the `tplinkrouterc6u` 5.49.0 library, separate from the rest of the system. Created by `install.cmd`. |
| `config.json` | Language, Wi-Fi name, router address and port, and whether to restart it. Written by `install()` and read at start-up. It is kept out of the code so that no personal data is uploaded to GitHub. |
| `credentials.bin` | Router user name, password, client type and identity, encrypted. It doesn't exist when only monitoring. Written by `install_restart()` and read by `restart_router()`. |
| `state.json` | The memory between runs. Used by `check()`, `install()` and the window. |
| `watchdog.log` | The history. Written by `log()` and shown by `status.cmd` and the window. |

They are kept apart so that you can edit or copy the program without touching the password or the history. The Windows task stores the full path of the script: if you move its folder, you have to install again.

## 3. The three ways to start it

The end of the file looks at the word that comes with the command and decides what to do:

| Command | Who uses it | What it runs |
|---|---|---|
| `wifi_watchdog.py install` | `install.cmd` | `install()` |
| `wifi_watchdog.py status` | `status.cmd` | `measure()` and `evaluate()`, without restarting or saving the result |
| `wifi_watchdog.py` | The Windows task | `check()`. If there is an unexpected error, it goes to the log |

The task uses `pythonw.exe`, the variant of Python that opens no window.

## 4. One check, step by step

This is what `check()` does every 5 minutes:

```mermaid
flowchart TD
    A{"On the configured Wi-Fi?"} -->|no| A2["Failures = 0 and end"]
    A -->|yes| B{"10 minutes since the last attempt?"}
    B -->|no| B2["End"]
    B -->|yes| C["measure()"]
    C --> D["evaluate() and log the result"]
    D -->|good| D2["Failures = 0 and end"]
    D -->|ignore| D3["Failures unchanged and end"]
    D -->|bad| E["Failures + 1"]
    E --> F{"3 failures in a row?"}
    F -->|"no, or only monitoring"| F2["Save and end"]
    F -->|"yes, and restart enabled"| G{"Do the limits allow it?"}
    G -->|no| G2["Log the reason"]
    G -->|yes| H["restart_router()"]
```

Details that don't fit in the diagram:

- **PC asleep:** if the last check was more than 15 minutes ago, earlier failures don't count.
- **Limits:** 2 hours between attempts and 3 attempts in 24 hours.
- **No loops:** the attempt is saved before restarting. That way the limits hold even if the program fails halfway.

## 5. The functions, by block

### Network: where am I and how is it doing?

| Function | What it does |
|---|---|
| `connected_networks()`, `on_network()` | Ask Windows for the Wi-Fi name with `netsh` and compare it with the configured one. If Windows hides it, they use the network profile name. |
| `probe_router()` | Tries to open a connection to the router's web page (port 80, or 443 when only monitoring) and counts failures and time. |
| `pings()`, `read_ping()` | Run the pings in parallel and read the output. Only lines with `TTL=` count, as they are real replies in any language. |
| `read_band()`, `read_gateway()` | Get the Wi-Fi band and the gateway from `netsh` and `route print`. They don't depend on the language of Windows. |
| `network_bytes()` | Reads the bytes transferred with `netstat -e`, to know whether the PC is using the network. |
| `measure_speed()`, `download()` | Run 4 parallel downloads from Cloudflare, in 10 MB parts, up to 100 MB in total or 30 seconds, and calculate the combined Mbps. The ramp-up is left out. If the server fails, they return "no data", not "slow". |
| `measure()` | Gathers everything: 5 router probes, 20 pings to each destination and to the routers at home, Wi-Fi band, traffic and, when due, speed. |
| `evaluate()` | Turns the measurements into good, bad or ignore. It neither measures nor saves anything, so it is easy to test. |
| `home_details()` | Prepares the end of each log line: band and response of each router. It doesn't affect the decision. |

`measure()` keeps the better of the two destinations, so that a problem with 1.1.1.1 or 8.8.8.8 alone doesn't look like a fault on your side. `evaluate()` decides in this order:

1. The router fails 60% or more of the probes: **ignore**.
2. No destination answers: **bad**, no Internet.
3. The PC's own traffic is 2 Mbps or more: **good**, because a download already explains the slowness.
4. The loss or latency limit is exceeded, or speed is below the minimum: **bad**. Otherwise, **good**.

### Password and router

| Function | What it does |
|---|---|
| `dpapi()` | Encrypts and decrypts with DPAPI, the Windows system tied to your user account. |
| `router_identity()`, `web_signature()`, `is_same_router()` | Recognise the router by its MAC address or, if missing, by the title of its web page. They avoid sending the password to another device with the same IP. |
| `find_client()` | Finds how to talk to the router: first the four 4G clients in `CLIENTS`, then the library's detector, which tries all its models. |
| `connect()`, `disconnect()` | Log in to and out of the router using the library. |
| `restart_router()` | Decrypts the password, confirms the identity, logs in, requests the restart and waits up to 90 seconds for the router to stop answering. Only then does it consider it done. |

### Installation, memory and log

| Function | What it does |
|---|---|
| `ask_language()`, `msg()` | Ask for the language and find the right text in `messages.py`. The log doesn't use them: it is always in English. |
| `install()` | Asks for the language, the Wi-Fi, whether to restart and the router address; checks them, saves them and creates the task. |
| `install_restart()` | Only when restarting: asks for the password, finds the client that works, saves it encrypted and offers to test the restart. |
| `create_task()` | Registers the `wifi-watchdog` task with PowerShell. It also runs on battery and never starts two at once. |
| `read_json()`, `save_json()` | Read and write `state.json` and `config.json`. If the state file is missing or damaged, it starts from scratch. |
| `log()` | Adds a dated line to the log and rotates it above 1 MB. |
| `start()`, `output()`, `powershell()` | Run Windows programs without showing a window and collect their output. |

### Window

| Function | What it does |
|---|---|
| `parse_line()`, `read_log()` | Read the log and turn each line into a dictionary. |
| `current_status()` | Decides which status to show, from the last check. |
| `Chart` | Draws one chart. Leaves gaps where there were no measurements. |
| `check_now()` | Measures with `measure()` and `evaluate()`, without logging the result or touching the memory. |
| `restart_now()` | Saves the attempt in `state.json` and calls `restart_router()`. That way the task waits for the router to boot and counts it in its limits. |
| `Window` | Puts everything in place and reads the log again every 30 seconds. |

Measuring takes about a minute, so the buttons work in a second thread and leave the result in a queue that the window checks. Otherwise it would freeze.

## 6. The memory: `state.json`

```json
{"failures": 1, "attempts": [1767225600.0], "last_check": 1767240000.0, "last_speed": 1767240000.0}
```

| Field | Content |
|---|---|
| `failures` | Failed checks in a row |
| `attempts` | Time of each restart attempt in the last 24 hours |
| `last_check` | Time of the last check |
| `last_speed` | Time of the last speed test |

Times are seconds since 1 January 1970, the usual format in programming. If you delete the file, the failures are forgotten, and so are the restart limits.

## 7. If you want to modify it

- **Values:** change those in the `SETTINGS` block. They apply from the next check, except `MINUTES_BETWEEN_CHECKS`, which requires running `install.cmd` again.
- **What counts as "bad":** it is in `evaluate()`.
- **When it restarts:** it is at the end of `check()`.
- **A different router or Wi-Fi:** run `install.cmd` again. The installer tries every model in the library. If none works, there is still the monitor-only mode.
- **Texts or another language:** they are in `messages.py`. A test checks that every text exists in both languages. To add a third one, extend `ask_language()` too.
- **Trying a change safely:** open `status.cmd`. It uses `measure()` and `evaluate()` but never restarts anything.

Also run the tests before accepting a change: `python -m pytest`.

## 8. Security

- The password is neither in the code nor in the log. Even so, a program running under your Windows user could decrypt `credentials.bin`.
- The connection to the router uses `http`, with no page encryption, inside your local network.
- The router library is third-party. Its version is pinned, so it does not update by itself.

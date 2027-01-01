# wifi-watchdog: user guide

**English** · [Español](../es/guia-de-uso.md)

Checks the Internet connection while the PC is on the configured Wi-Fi and, if you want, restarts the router when quality degrades.

## Which routers work

| Router | What it can do |
|---|---|
| TP-Link or Mercusys on the [library's list](https://pypi.org/project/tplinkrouterc6u/) | Monitor and restart |
| Any other | Only monitor and log |

It is tested with a Mercusys 4G router. Other models depend on the library and could not be tested here: run the restart test offered by the installer.

## Installation

Connect to the Wi-Fi you want to monitor and open `install.cmd`. First choose the language: 1 for English, 2 for Spanish. It then asks for:

1. The Wi-Fi name.
2. What to do: 1 to monitor and restart, 2 to only monitor.
3. The router address. If you have a separate mesh Wi-Fi system, enter the address of the router that provides the Internet, not the mesh.
4. If you chose to restart, the router's user name and local password. A TP-Link or Mercusys account doesn't work. Some models use `user` instead of `admin`.

When it suggests the right value, just press Enter. If the router is not one of the usual 4G models, it tries all the ones the library knows, which can take a few minutes. That means several login attempts, and some routers lock for a while if the password is wrong.

The language applies to the installer and to `status.cmd`. The log is always written in English. To change the language, run `install.cmd` again.

## Window

Open `window.cmd`. It is optional: monitoring goes on if you close it.

![Window with sample data](../images/window-en.png)

- **Status:** how the connection is doing, according to the last check. "No recent checks" means there were none in the last 15 minutes.
- **Network in use:** if the computer was downloading something, latency and speed are not evaluated, and the last ones measured are shown. It is not a fault.
- **Values with a time,** such as "Download (12:39)": they are older than the last check. Speed is measured every 30 minutes, less often than the rest.
- **Charts:** speed and latency over the last 24 hours. Move the mouse over them to see each measurement. Gaps are periods without measurements, and the dashed line is a restart.
- **Problems and restarts:** the log lines that are not `GOOD`.
- **Check now:** measures at once, without restarting or writing it in the log.
- **Restart router:** asks for confirmation and restarts without waiting for 3 failures. It counts towards the restart limits, and you must wait 10 minutes between restarts. It is not shown if you chose to only monitor.

It updates itself every 30 seconds.

## Where to find the log

Every automatic check, restart and error is written to this file, which opens in Notepad:

```
%LOCALAPPDATA%\wifi-watchdog\watchdog.log
```

To open it quickly, press Windows + R, paste the path and press Enter. When it reaches 1 MB it is renamed to `watchdog.previous.log` and a new one starts; only one previous file is kept.

You can also open `status.cmd`: it runs a test right away (about a minute) and shows the last 20 lines. That test restarts nothing and does not save its result. The window does not refresh by itself: close it and open it again.

To follow the log live, open PowerShell and paste this command:

```powershell
Get-Content "$env:LOCALAPPDATA\wifi-watchdog\watchdog.log" -Wait -Tail 20 -Encoding UTF8
```

To exit, press Ctrl + C or close the window; monitoring keeps running.

### What each line means

| Text | Meaning |
|---|---|
| `GOOD` | Connection within the limits. "Network in use" means a download was running, so latency and speed were not evaluated. |
| `BAD (1/3)` | No Internet, or some limit was exceeded. The number shows how many checks in a row have failed; it is not shown when only monitoring. |
| `IGNORE` | The router barely answers. The end of the line helps to tell which section has the problem. It neither adds nor clears failures. |
| `RESTART under way` | The router was restarted, and the program verified that it stopped answering. |
| `NOT restarting` / `Not restarting` | No restart took place; the line explains why. |
| `WARNING` | Speed could not be measured, or the test was cut short. It does not count as a connection failure. |
| `ERROR` | A failure in the program itself. "Not configured" means `install.cmd` has not been run yet. |

### What is happening at home

After `|`, each check records how the path between the PC and the router is doing. It is only information: it doesn't affect when the router is restarted.

```
2026-12-30 20:15:10  GOOD    loss 0%, latency 63 ms, download 19.4 Mbps  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
```

| Text | Meaning |
|---|---|
| `Wi-Fi 5 GHz` | Wi-Fi band the PC is using. Missing if Windows doesn't show it. |
| `gateway` | First router on the path, for example a mesh Wi-Fi system. Only shown if it is not the configured one. |
| `router` | The configured router, the one that gets restarted. |
| `no reply` | It answered none of the pings. |

If `gateway` is slow, the problem is in the home Wi-Fi. If `gateway` is fine and only `router` is slow, it is between the two or in the router itself. If both are fine, it is in the Internet or the line.

If the PC is not on the configured Wi-Fi, or is off, asleep or not logged in, nothing is written.

## How it works

1. The Windows Task Scheduler runs it every 5 minutes, with no window. There is nothing to open when you turn on the PC.
2. It measures packet loss and latency. Speed is measured every 30 minutes, or on every check while there are failures.
3. After 3 failed checks in a row (about 10-15 minutes), it restarts the router. If you chose to only monitor, it never does.
4. It then waits 10 minutes before measuring again.

A restart cuts off the Internet for a few minutes for everyone using the router.

## Limits and settings

They are at the top of `wifi_watchdog.py`.

| Setting | Value | What it controls |
|---|---|---|
| `MAX_PACKET_LOSS` | 15% | Packet loss above which a check is "bad" |
| `MAX_LATENCY` | 300 ms | Maximum average response time |
| `MIN_SPEED` | 2 Mbps | Minimum download speed. With 0 it is not measured |
| `TEST_MB` | 100 MB | Maximum data per speed test, adding up all downloads |
| `TEST_SECONDS` | 30 s | Maximum length of that test |
| `DOWNLOADS` | 4 | Parallel downloads. With more, the result gets closer to the line's maximum |
| `MINUTES_BETWEEN_SPEED_TESTS` | 30 | How often speed is measured |
| `FAILURES_BEFORE_RESTART` | 3 | Failed checks in a row before restarting |
| `HOURS_BETWEEN_RESTARTS` | 2 | Minimum wait between restarts |
| `MAX_RESTARTS_PER_DAY` | 3 | Maximum in 24 hours; failed attempts and the installer's test count too |
| `MINUTES_BETWEEN_CHECKS` | 5 | Frequency. If you change it, run `install.cmd` again |

**Data usage:** with these values, speed tests can use about 5 GB a day on a fast line, and more while checks keep failing. If your plan has a data cap, lower `TEST_MB`.

## Files in the folder

| File | Purpose |
|---|---|
| `install.cmd` | Installs, or repeats the installation. Use it if you change the router password, the Wi-Fi name or the router, or if you move the folder. |
| `status.cmd` | Immediate test and latest checks. |
| `window.cmd` | Opens the window with the status and the charts. |
| `uninstall.cmd` | Removes the task, the settings, the saved password and the logs. Copy the log first if you want to keep it. |
| `wifi_watchdog.py` | The program and its settings. |
| `messages.py` | The texts in English and Spanish. |
| `window.py`, `log_reader.py` | The window and the log reader. |

The router password is stored encrypted with your Windows user account, next to the logs. The language, the Wi-Fi name and the router address are in `config.json`, in that same folder.

## Pausing it

Useful before an important video call. Open Task Scheduler, go to "Task Scheduler Library", right-click `wifi-watchdog` and choose **Disable**. To turn it back on, choose **Enable**.

## Troubleshooting

| What you see | What to do |
|---|---|
| No new lines appear | Check that you are on the configured Wi-Fi and that the `wifi-watchdog` task is enabled. After a restart, wait 15 minutes. |
| "Could not log in to the router" | If it happens while installing, the router may not be supported: choose to only monitor. Close the router's web page if it is open. If you changed the password, run `install.cmd`. |
| "Is not the router from the installation" | If you replaced the router or it was updated, run `install.cmd`. |
| It restarts too often | Raise `MAX_LATENCY` or `FAILURES_BEFORE_RESTART`, or lower `MIN_SPEED`. |

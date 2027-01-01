# Changelog

## v1.5.2 (2027-01-01)

- When the network is in use, the window keeps the last latency and packet loss instead of leaving them blank.
- Any value older than the last check shows the time it was measured.

## v1.5.1 (2027-01-01)

- The window explains why latency and packet loss are blank when the network is in use.
- The download speed shows the time it was measured.

## v1.5 (2026-12-31)

- New optional window (`window.cmd`): current status, speed and latency charts of the last 24 hours, problems and restarts.
- Buttons to check the connection or restart the router on demand. Manual restarts count towards the limits.

## v1.4 (2026-12-31)

- The installer detects other TP-Link and Mercusys routers supported by the library, not only the 4G models.
- New monitor-only mode for routers of any brand: no password and no restarts.
- The installer suggests the gateway as the router address.

## v1.3 (2026-12-30)

- Each log line shows the Wi-Fi band (2.4, 5 or 6 GHz) and the response time of the gateway and the router, to tell a home Wi-Fi problem from a line problem.
- `IGNORE` no longer blames Wi-Fi coverage: the cause can be something else.

## v1.2 (2026-12-29)

- The installer and `status.cmd` can run in English or Spanish. The log is always in English.

## v1.1 (2026-12-29)

- Code, messages and settings translated into English. Guides in English and Spanish.
- The Wi-Fi name and the router address are asked by the installer and stored outside the code.

## v1.0 (2026-12-29)

- First version: checks packet loss, latency and download speed every 5 minutes and restarts the router after 3 failed checks in a row, with limits to avoid restart loops.
- The router password is stored encrypted with the Windows user account.

# wifi-watchdog

**English** · [Español](#español)

Python tool that monitors a home internet connection and automatically restarts the router when quality degrades.

Personal project, designed and tested by me on my home network and developed with Claude Code. It runs on Windows.

### What it does

A Windows scheduled task runs it every 5 minutes, only while the PC is on the configured Wi-Fi network:

1. It measures packet loss and latency. Every 30 minutes it also measures download speed, using 4 parallel downloads.
2. After 3 failed checks in a row, it logs in to the router and restarts it.
3. To avoid restart loops, it waits 2 hours between restarts, with a maximum of 3 in 24 hours.

It also logs the Wi-Fi band and the response time of each router at home, to tell a Wi-Fi problem from a line problem.

If the PC itself is using the network, latency and speed are not evaluated, because its own traffic would distort them.

### How to run it

Requires Windows and Python 3.10 or later.

| Router | What it can do |
|---|---|
| TP-Link or Mercusys supported by [`tplinkrouterc6u`](https://pypi.org/project/tplinkrouterc6u/) | Monitor and restart |
| Any other | Only monitor and log |

Tested with a Mercusys 4G router. The other models depend on the library and have not been tested here.

| File | Purpose |
|---|---|
| `install.cmd` | Lets you choose English or Spanish, asks for the Wi-Fi, the router and, to restart it, its password, checks them and creates the scheduled task |
| `status.cmd` | Measures now, without restarting anything, and shows the log |
| `window.cmd` | Opens a window with the current status, the last 24 hours and buttons to check or restart now |
| `uninstall.cmd` | Removes the task, the settings, the saved password and the log |

Thresholds are set in the `SETTINGS` block of `wifi_watchdog.py`.

### Window

Optional: monitoring goes on when it is closed. The screenshot uses sample data.

![Window with the status, the speed and latency charts and the list of problems](docs/images/window-en.png)

### Sample output

```
2026-12-30 20:10:12  GOOD    loss 0%, latency 61 ms  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
2026-12-30 20:15:10  GOOD    loss 0%, latency 63 ms, download 19.4 Mbps  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
```

### Documentation

- [User guide](docs/en/user-guide.md): installation, log and settings
- [Technical guide](docs/en/technical-guide.md): how the code is organised, with diagrams
- [Code walkthrough](docs/en/code-walkthrough.md): line by line, for readers new to Python
- [Changelog](CHANGELOG.md): what each version added

### Password and personal data

The password is never in the code. It is encrypted with the Windows user account (DPAPI) and stored in `%LOCALAPPDATA%\wifi-watchdog\credentials.bin`, outside this folder. The language, Wi-Fi name and router address are in `config.json`, in that same folder.

### Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

They cover the decision logic, the log reader and the installer in both languages, without touching the network or the router.

### Next steps

- Cut power to the router with a Shelly smart plug, which will make the restart work with any brand.

---

## Español

Vigila la conexión de casa y reinicia el router cuando va mal.

Proyecto personal, diseñado y probado por mí en la red de casa y desarrollado con Claude Code. Funciona en Windows. El código y el registro están en inglés; el instalador, en inglés o español.

### Qué hace

Una tarea programada de Windows lo ejecuta cada 5 minutos, solo si el PC está en la Wi-Fi configurada:

1. Mide la pérdida de paquetes y la latencia. Cada 30 minutos mide también la velocidad de bajada.
2. Si falla 3 veces seguidas, entra en el router y lo reinicia.
3. Para no reiniciar en bucle, espera 2 horas entre reinicios y hace 3 como máximo en 24 horas.

También apunta la banda Wi-Fi y cuánto tarda en responder cada router de casa, para distinguir un fallo de la Wi-Fi de uno de la línea.

Si el PC está usando la red, no valora la latencia ni la velocidad, porque las empeoraría él mismo.

### Cómo ejecutarlo

Necesita Windows y Python 3.10 o superior.

| Router | Qué puede hacer |
|---|---|
| TP-Link o Mercusys compatible con [`tplinkrouterc6u`](https://pypi.org/project/tplinkrouterc6u/) | Vigilar y reiniciar |
| Cualquier otro | Solo vigilar y apuntar |

Probado con un Mercusys 4G. Los demás modelos dependen de la librería y no se han probado aquí.

| Archivo | Para qué |
|---|---|
| `install.cmd` | Permite elegir español o inglés, pregunta la Wi-Fi, el router y, para reiniciarlo, su contraseña, los comprueba y crea la tarea |
| `status.cmd` | Mide ahora, sin reiniciar nada, y enseña el registro |
| `window.cmd` | Abre una ventana con el estado, las últimas 24 horas y botones para comprobar o reiniciar en el momento |
| `uninstall.cmd` | Borra la tarea, la configuración, la contraseña guardada y el registro |

Los límites se cambian en el bloque `SETTINGS` de `wifi_watchdog.py`.

### Ventana

Es opcional: la vigilancia sigue aunque esté cerrada. La captura usa datos de ejemplo.

![Ventana con el estado, las gráficas de velocidad y latencia y la lista de problemas](docs/images/window-es.png)

### Ejemplo de salida

`GOOD` es que la prueba ha ido bien, `loss` la pérdida de paquetes y `download` la velocidad de bajada.

```
2026-12-30 20:10:12  GOOD    loss 0%, latency 61 ms  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
2026-12-30 20:15:10  GOOD    loss 0%, latency 63 ms, download 19.4 Mbps  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
```

### Documentación

- [Guía de uso](docs/es/guia-de-uso.md): instalación, registro y ajustes
- [Guía técnica](docs/es/guia-tecnica.md): cómo está organizado el código, con esquemas
- [Código explicado](docs/es/codigo-explicado.md): línea a línea, para quien empieza con Python
- [Cambios de cada versión](CHANGELOG.md), en inglés

### Contraseña y datos personales

La contraseña no está en el código. Se guarda cifrada con el usuario de Windows en `%LOCALAPPDATA%\wifi-watchdog\credentials.bin`, fuera de esta carpeta. El idioma, el nombre de la Wi-Fi y la dirección del router están en `config.json`, en esa misma carpeta. Nada de eso debe subirse a GitHub.

### Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

### Pendiente

- Cortar la corriente del router con un enchufe Shelly, con lo que el reinicio servirá para cualquier marca.

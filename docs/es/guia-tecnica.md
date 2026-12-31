# wifi-watchdog: cómo funciona el código

[English](../en/technical-guide.md) · **Español**

Los archivos, sus relaciones y el recorrido de `wifi_watchdog.py`. Para el uso diario, consulta la [guía de uso](guia-de-uso.md). Para ver cada línea, el [código explicado](codigo-explicado.md).

## 1. La idea general

Toda la lógica está en un solo archivo, `wifi_watchdog.py`. Los textos en inglés y español están aparte, en `messages.py`. Los tres `.cmd` son accesos directos para no escribir órdenes a mano. El programa no se queda abierto: Windows lo lanza cada 5 minutos, hace una comprobación y termina. Como al terminar pierde la memoria, guarda en un archivo lo que debe recordar para la siguiente vez.

## 2. Cómo se relacionan los archivos

```mermaid
flowchart TD
    I["install.cmd<br>lo abres tú"] -->|install| V
    E["status.cmd<br>lo abres tú"] -->|status| V
    T["Programador de tareas<br>cada 5 minutos"] -->|sin orden| V
    V["wifi_watchdog.py<br>toda la lógica"]
    M["messages.py<br>textos en inglés y español"] -->|textos| V
    V -->|lee y escribe| D["Carpeta de datos<br>config.json, credentials.bin, state.json, watchdog.log"]
    V -->|mide| N["Internet<br>1.1.1.1, 8.8.8.8, speed.cloudflare.com"]
    V -->|entra y reinicia| R["Router<br>con la librería tplinkrouterc6u"]
```

**Carpeta del programa**

| Archivo | Relación con los demás |
|---|---|
| `install.cmd` | Busca Python 3.10 o superior, crea el entorno `venv`, instala en él la librería de `requirements.txt` y ejecuta `wifi_watchdog.py install`. |
| `status.cmd` | Ejecuta `wifi_watchdog.py status` y muestra las últimas 20 líneas de `watchdog.log`. |
| `window.cmd` | Abre `window.py` con `pythonw.exe`, sin consola. |
| `uninstall.cmd` | No usa Python: borra la tarea de Windows y toda la carpeta de datos. |
| `wifi_watchdog.py` | Contiene los ajustes y toda la lógica. |
| `messages.py` | Los textos del instalador y de `status.cmd` en los dos idiomas. Lo carga `wifi_watchdog.py` al arrancar. |
| `window.py` | La ventana, hecha con Tkinter, que viene con Python. Usa las funciones de `wifi_watchdog.py` para medir y reiniciar. |
| `log_reader.py` | Convierte cada línea del registro en un diccionario para la ventana. |

**Carpeta de datos:** `%LOCALAPPDATA%\wifi-watchdog`

| Archivo | Quién lo crea y quién lo usa |
|---|---|
| `venv` | Un Python propio con la librería `tplinkrouterc6u` 5.49.0, separado del resto del sistema. Lo crea `install.cmd`. |
| `config.json` | Idioma, nombre de la Wi-Fi, dirección y puerto del router, y si hay que reiniciarlo. Lo escribe `install()` y se lee al arrancar. No está en el código para no subir datos personales a GitHub. |
| `credentials.bin` | Usuario, contraseña, tipo de cliente e identidad del router, cifrados. No existe si solo se vigila. Lo escribe `install_restart()` y lo lee `restart_router()`. |
| `state.json` | La memoria entre ejecuciones. Lo usan `check()`, `install()` y la ventana. |
| `watchdog.log` | El historial. Lo escribe `log()` y lo muestran `status.cmd` y la ventana. |

Están separadas para poder editar o copiar el programa sin tocar la contraseña ni el historial. La tarea de Windows guarda la ruta completa del script: si mueves su carpeta, hay que repetir la instalación.

## 3. Las tres formas de arrancar

El final del archivo mira qué palabra acompaña a la orden y decide qué hacer:

| Orden | Quién la usa | Qué ejecuta |
|---|---|---|
| `wifi_watchdog.py install` | `install.cmd` | `install()` |
| `wifi_watchdog.py status` | `status.cmd` | `measure()` y `evaluate()`, sin reiniciar ni guardar el resultado |
| `wifi_watchdog.py` | La tarea de Windows | `check()`. Si hay un error inesperado, lo apunta en el registro |

La tarea usa `pythonw.exe`, la variante de Python que no abre ventana.

## 4. Una comprobación, paso a paso

Esto es lo que hace `check()` cada 5 minutos:

```mermaid
flowchart TD
    A{"¿Está en la Wi-Fi configurada?"} -->|no| A2["Fallos = 0 y termina"]
    A -->|sí| B{"¿Han pasado 10 minutos del último intento?"}
    B -->|no| B2["Termina"]
    B -->|sí| C["measure()"]
    C --> D["evaluate() y apuntar el resultado"]
    D -->|bien| D2["Fallos = 0 y termina"]
    D -->|ignorar| D3["Fallos igual y termina"]
    D -->|mal| E["Fallos + 1"]
    E --> F{"¿3 fallos seguidos?"}
    F -->|"no, o solo vigilar"| F2["Guarda y termina"]
    F -->|"sí, y reiniciar activado"| G{"¿Lo permiten los límites?"}
    G -->|no| G2["Apunta el motivo"]
    G -->|sí| H["restart_router()"]
```

Las funciones son `measure` (medir), `evaluate` (evaluar) y `restart_router` (reiniciar). `evaluate()` responde `good` (bien), `bad` (mal) o `ignore` (ignorar).

Detalles que no caben en el esquema:

- **Ordenador suspendido:** si la última prueba fue hace más de 15 minutos, los fallos anteriores no cuentan.
- **Límites:** 2 horas entre intentos y 3 intentos en 24 horas.
- **Sin bucles:** el intento se guarda antes de reiniciar. Así, aunque el programa falle a mitad, los límites se respetan.

## 5. Las funciones, por bloques

### Red: ¿dónde estoy y cómo va?

| Función | Qué hace |
|---|---|
| `connected_networks()`, `on_network()` | Piden a Windows el nombre de la Wi-Fi con `netsh` y lo comparan con el configurado. Si Windows lo oculta, usan el nombre del perfil de red. |
| `probe_router()` | Intenta abrir una conexión con la web del router (puerto 80, o 443 si solo se vigila) y cuenta fallos y tiempo. |
| `pings()`, `read_ping()` | Lanzan los ping a la vez y leen la respuesta. Solo cuentan las líneas con `TTL=`, que son respuestas reales en cualquier idioma. |
| `read_band()`, `read_gateway()` | Sacan de `netsh` y de `route print` la banda Wi-Fi y la puerta de enlace. No dependen del idioma de Windows. |
| `network_bytes()` | Lee con `netstat -e` los bytes transferidos, para saber si el ordenador está usando la red. |
| `measure_speed()`, `download()` | Hacen 4 descargas a la vez de Cloudflare, en partes de 10 MB, hasta sumar 100 MB o 30 segundos, y calculan los Mbps entre todas. No cuentan el arranque. Si el servidor falla, devuelven «sin dato», no «lento». |
| `measure()` | Reúne todo: 5 sondeos al router, 20 ping a cada destino y a los routers de casa, banda Wi-Fi, tráfico y, si toca, velocidad. |
| `evaluate()` | Convierte las medidas en bien, mal o ignorar. No mide ni guarda nada, así que es fácil de probar. |
| `home_details()` | Prepara el final de cada línea del registro: banda y respuesta de cada router. No influye en la decisión. |

`measure()` se queda con el mejor de los dos destinos, para que un problema de 1.1.1.1 o de 8.8.8.8 por separado no parezca una avería tuya. `evaluate()` decide en este orden:

1. El router falla en el 60 % o más de los sondeos: **ignorar**.
2. No responde ningún destino: **mal**, sin Internet.
3. Hay 2 Mbps o más de tráfico propio: **bien**, porque una descarga ya explica la lentitud.
4. Se supera el límite de pérdida o de latencia, o la velocidad no llega al mínimo: **mal**. Si no, **bien**.

### Contraseña y router

| Función | Qué hace |
|---|---|
| `dpapi()` | Cifra y descifra con DPAPI, el sistema de Windows ligado a tu usuario. |
| `router_identity()`, `web_signature()`, `is_same_router()` | Reconocen el router por su dirección MAC o, si falta, por el título de su página. Evitan enviar la contraseña a otro aparato con la misma IP. |
| `find_client()` | Busca cómo hablar con el router: primero los cuatro clientes 4G de `CLIENTS` y después el detector de la librería, que prueba todos sus modelos. |
| `connect()`, `disconnect()` | Inician y cierran sesión en el router con la librería. |
| `restart_router()` | Descifra la clave, confirma la identidad, entra, pide el reinicio y espera hasta 90 segundos a que el router deje de responder. Solo entonces lo da por hecho. |

### Instalación, memoria y registro

| Función | Qué hace |
|---|---|
| `ask_language()`, `msg()` | Preguntan el idioma y buscan en `messages.py` el texto que toca. El registro no los usa: va siempre en inglés. |
| `install()` | Pregunta el idioma, la Wi-Fi, si hay que reiniciar y la dirección del router; los comprueba, los guarda y crea la tarea. |
| `install_restart()` | Solo si hay que reiniciar: pide la contraseña, busca el cliente que funciona, lo guarda cifrado y ofrece probar el reinicio. |
| `create_task()` | Registra la tarea `wifi-watchdog` con PowerShell. También funciona con batería y nunca lanza dos a la vez. |
| `read_json()`, `save_json()` | Leen y escriben `state.json` y `config.json`. Si falta la memoria o está dañada, se empieza de cero. |
| `log()` | Añade una línea con fecha al registro y lo renueva al pasar de 1 MB. |
| `start()`, `output()`, `powershell()` | Ejecutan programas de Windows sin mostrar ventana y recogen su texto. |

### Ventana

| Función | Qué hace |
|---|---|
| `parse_line()`, `read_log()` | Leen el registro y convierten cada línea en un diccionario. |
| `current_status()` | Decide el estado que se enseña, según la última comprobación. |
| `Chart` | Dibuja una gráfica. Deja huecos donde no hubo medidas. |
| `check_now()` | Mide con `measure()` y `evaluate()`, sin apuntar el resultado ni tocar la memoria. |
| `restart_now()` | Guarda el intento en `state.json` y llama a `restart_router()`. Así la tarea espera a que el router arranque y lo cuenta en sus límites. |
| `Window` | Coloca todo y vuelve a leer el registro cada 30 segundos. |

Medir tarda alrededor de un minuto. Por eso los botones trabajan en un segundo hilo y dejan el resultado en una cola, que la ventana consulta. Si no, se quedaría congelada.

## 6. La memoria: `state.json`

```json
{"failures": 1, "attempts": [1767225600.0], "last_check": 1767240000.0, "last_speed": 1767240000.0}
```

| Campo | Contenido |
|---|---|
| `failures` | Pruebas malas seguidas |
| `attempts` | Momento de cada intento de reinicio en las últimas 24 horas |
| `last_check` | Momento de la última prueba |
| `last_speed` | Momento de la última medida de velocidad |

Los momentos son segundos desde el 1 de enero de 1970, el formato habitual en programación. Si borras el archivo, se olvidan los fallos y también los límites de reinicio.

## 7. Si quieres modificarlo

- **Valores:** cambia los del bloque `SETTINGS`. Se aplican en la siguiente comprobación, salvo `MINUTES_BETWEEN_CHECKS`, que exige repetir `install.cmd`.
- **Criterio de «mal»:** está en `evaluate()`.
- **Cuándo se reinicia:** está al final de `check()`.
- **Otro router u otra Wi-Fi:** repite `install.cmd`. El instalador prueba todos los modelos de la librería. Si ninguno sirve, queda el modo de solo vigilar.
- **Textos u otro idioma:** están en `messages.py`. Un test comprueba que todos los textos existen en los dos idiomas. Para añadir un tercero, amplía también `ask_language()`.
- **Probar un cambio sin riesgo:** abre `status.cmd`. Usa `measure()` y `evaluate()`, pero nunca reinicia.

Ejecuta también los tests antes de dar un cambio por bueno: `python -m pytest`.

## 8. Seguridad

- La contraseña no está en el código ni en el registro. Aun así, un programa que se ejecute con tu usuario de Windows podría descifrar `credentials.bin`.
- La conexión con el router usa `http`, sin cifrado de página, dentro de tu red local.
- La librería del router es de terceros. La versión está fijada, así que no se actualiza sola.

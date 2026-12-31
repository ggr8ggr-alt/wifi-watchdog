# `wifi_watchdog.py` explicado línea a línea

[English](../en/code-walkthrough.md) · **Español**

Para quien no está familiarizado con Python. No hace falta saber programar: la primera sección explica las ideas que se repiten y el resto recorre el archivo de arriba abajo.

## Cómo leer esta guía

- Cada bloque de código es un trozo del programa real, con sus números de línea. La tabla de debajo explica cada línea.
- El código está en inglés, como es habitual en el sector. Al presentar cada función o variable se explica qué significa.
- Los números corresponden a las versiones 1.4 y 1.5, que tienen este archivo igual. Si añades o quitas líneas, dejarán de coincidir.
- Si solo quieres entender la idea, lee «Ajustes», `evaluate` y `check`. Las partes marcadas como **avanzado** se pueden saltar.

## Lo mínimo de Python

| Lo que ves | Qué significa |
|---|---|
| `x = 5` | Guarda el valor 5 con el nombre `x`. Es una **variable**. |
| `x == 5` | Pregunta si `x` vale 5. Un `=` guarda; dos `==` comparan. |
| `"hola"` | Texto. Va siempre entre comillas. |
| `# nota` | Comentario para personas. Python lo ignora. |
| `"""texto"""` | Texto de varias líneas. Al principio de una función sirve para describirla. |
| `def suma(a, b):` | Define una **función**: instrucciones con nombre que se usan cuando se las llama. `a` y `b` son los datos que recibe. |
| `return x` | Termina la función y entrega `x` a quien la llamó. |
| Espacios a la izquierda | Indican qué líneas pertenecen a qué bloque. En Python son obligatorios. |
| `if / elif / else` | Si… / si no, pero… / en cualquier otro caso. |
| `for x in lista:` | Repite el bloque una vez por cada elemento. |
| `while condición:` | Repite mientras la condición se cumpla. |
| `[1, 2, 3]` | **Lista** de valores. `lista[0]` es el primero y `lista[-1]`, el último. |
| `(1, 2)` | **Tupla**: como una lista, pero no se puede cambiar. |
| `{"a": 1}` | **Diccionario**: valores con etiqueta. `d["a"]` devuelve 1. |
| `f"Hola {x}"` | Texto en el que `{x}` se sustituye por el valor de `x`. |
| `try / except` | Intenta algo; si da error, hace lo indicado en `except` en vez de detenerse. |
| `None` | «Nada» o «sin dato». |
| `True / False` | Verdadero / falso. Un 0, un texto vacío o una lista vacía cuentan como falso. |
| `a.b()` | Usa la herramienta `b` que pertenece a `a`. |
| `[f(x) for x in lista]` | Crea una lista nueva aplicando `f` a cada elemento. |
| `A if c else B` | Vale A si se cumple `c`; si no, vale B. |

## 1. Presentación e importaciones

### Descripción del programa

```python
  1  """Monitors the home internet connection and restarts the router when it degrades.
  2
  3    wifi_watchdog.py install   asks for the language, the Wi-Fi and the password, and creates the task
  4    wifi_watchdog.py status    takes one measurement and shows it, without restarting anything
  5    wifi_watchdog.py           a normal check (what the scheduled task runs)
  6  """
```

| Línea | Qué hace |
|---|---|
| 1-6 | Texto descriptivo. Resume para qué sirve el programa y las tres formas de ejecutarlo. No hace nada por sí mismo. |

### Herramientas que usa

`import` carga herramientas que vienen con Python, para no tener que escribirlas.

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

| Línea | Qué hace |
|---|---|
| 7 | `ctypes`: permite usar funciones internas de Windows. Aquí, para cifrar la contraseña. |
| 8 | `getpass`: pide una contraseña sin mostrarla en pantalla. |
| 9 | `json`: guarda y lee datos en un formato de texto sencillo. |
| 10 | `os`: consulta datos del sistema, como la carpeta del usuario. |
| 11 | `re`: busca patrones dentro de un texto (**expresiones regulares**). |
| 12 | `socket`: abre conexiones de red básicas. |
| 13 | `subprocess`: ejecuta otros programas, como `ping`. |
| 14 | `sys`: da acceso a la orden con la que se arrancó y permite terminar el programa. |
| 15 | `threading`: permite hacer varias cosas a la vez. Aquí, varias descargas. |
| 16 | `time`: mide el tiempo y hace pausas. |
| 17 | `http.client`: mantiene una conexión web abierta. Se usa para medir la velocidad. |
| 18 | `urllib.request`: abre páginas web. Se usa para reconocer el router. |
| 19 | De `datetime` coge solo la pieza que da la fecha y la hora. |
| 20 | De `pathlib` coge `Path`, que maneja rutas de archivos y carpetas. |
| 22 | De `messages.py`, el otro archivo del programa, coge los textos en inglés y español. |

## 2. Ajustes y valores fijos

### Ajustes

Los valores que puedes cambiar. Los nombres en mayúsculas indican, por costumbre, que no cambian mientras el programa funciona.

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

| Línea | Qué hace |
|---|---|
| 24 | Comentario que marca el principio de los ajustes. |
| 25 | Minutos entre comprobaciones. Lo usa la tarea de Windows, por eso hay que reinstalar si se cambia. |
| 26 | Porcentaje máximo de paquetes perdidos. Por encima, la prueba es mala. |
| 27 | Tiempo de respuesta medio máximo, en milisegundos. |
| 28 | Velocidad mínima de bajada, en Mbps. Con 0 no se mide. |
| 29 | Megabytes máximos que descarga cada medida de velocidad. |
| 30 | Segundos máximos que dura esa medida. |
| 31 | Cuántas descargas se hacen a la vez. |
| 32 | Minutos entre medidas de velocidad. |
| 33 | Cuántas pruebas malas seguidas hacen falta para reiniciar. |
| 34 | Horas mínimas entre dos intentos de reinicio. |
| 35 | Intentos de reinicio máximos en 24 horas. |
| 36 | Comentario que cierra los ajustes. |

### Valores internos

Normalmente no hace falta tocarlos.

```python
 38  DATA = Path(os.environ.get("LOCALAPPDATA", ".")) / "wifi-watchdog"
 39  STATE, SECRET, LOG = DATA / "state.json", DATA / "credentials.bin", DATA / "watchdog.log"
 40  CONFIG = DATA / "config.json"   # language, Wi-Fi name and router address, written by install.cmd
 41  TARGETS = ("1.1.1.1", "8.8.8.8")
 42  BUSY_TRAFFIC = 2.0              # Mbps: above this, you are using the network yourself
 43  CLIENTS = ("TPLinkMRClient", "TPLinkMRClientGCM", "TPLinkMR600Client", "TPLinkMR200Client")
 44  NO_WINDOW = 0x08000000
```

| Línea | Qué hace |
|---|---|
| 38 | Carpeta de datos. Pregunta a Windows cuál es `LOCALAPPDATA` y le añade `wifi-watchdog`. La `/` une partes de una ruta. El punto es la carpeta actual, por si Windows no respondiera. |
| 39 | Crea tres variables a la vez con las rutas de la memoria, la contraseña cifrada y el registro. |
| 40 | Ruta del archivo con el idioma y los datos de tu casa: el nombre de la Wi-Fi y la dirección del router. Está fuera del código para no subirlos a GitHub. |
| 41 | Servidores de Internet a los que se hace ping: uno de Cloudflare y otro de Google. |
| 42 | A partir de 2 Mbps de tráfico se considera que estás usando la red. |
| 43 | Los cuatro modos de hablar con el router que probará el instalador. |
| 44 | Código con el que Windows entiende «no abras una ventana». `0x` indica que está en hexadecimal. |

### `read_json` y `save_json`: leer y guardar datos

El programa se cierra tras cada comprobación. Con estas funciones lee y guarda lo que debe recordar, y también los datos de tu red.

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

| Línea | Qué hace |
|---|---|
| 47 | Define la función de leer, que recibe la ruta del archivo. |
| 48-49 | Lee el archivo y lo convierte en un diccionario. |
| 50-51 | Si no existe o está dañado, devuelve un diccionario vacío. |
| 54 | Define la función de guardar, que recibe la ruta y los datos. |
| 55 | Crea la carpeta de datos si no existe. |
| 56 | Convierte los datos en texto y los guarda. |
| 59 | Nombre de la Wi-Fi que se vigila. Si aún no se ha instalado, queda vacío. |
| 60 | Dirección del router. Si no hay ninguna guardada, usa `192.168.1.1`, la más habitual. |
| 61 | Puerto de la página web del router: 80 si no hay otro guardado. |
| 62 | Idioma elegido al instalar: `en` o `es`. Si no hay ninguno guardado, inglés. |
| 63 | Si hay que reiniciar (`True`) o solo vigilar (`False`). |

### `msg`: un texto en el idioma elegido

Los textos están en `messages.py`, en dos diccionarios con las mismas etiquetas: uno en inglés (`en`) y otro en español (`es`). Así el programa pide `done` y no le importa en qué idioma está.

```python
 66  def msg(key, **values):
 67      """Text in the chosen language, with its {blanks} filled in."""
 68      return MESSAGES[LANGUAGE][key].format(**values)
```

| Línea | Qué hace |
|---|---|
| 66 | Recibe la etiqueta del texto (`key`) y los datos para rellenarlo. `**values` admite cualquier cantidad de datos con nombre. |
| 67 | Descripción de la función. |
| 68 | Busca el idioma, después el texto, y `format` cambia cada hueco, como `{wifi}`, por su valor. |

## 3. Utilidades

### `log`: apuntar en el registro

Recibe un texto y lo añade al registro con la fecha.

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

| Línea | Qué hace |
|---|---|
| 71 | Define la función `log`, que recibe `text`. |
| 72 | Crea la carpeta de datos. `exist_ok=True` evita un error si ya existe. |
| 73 | Comprueba si el registro existe y ocupa más de 1 MB. Los `_` solo ayudan a leer el número. |
| 74 | Si es así, lo renombra a `watchdog.previous.log` y sustituye al anterior. |
| 75 | Prepara la línea: fecha, hora y el texto. `%Y-%m-%d %H:%M:%S` es año-mes-día y hora:minuto:segundo. |
| 76 | Abre el archivo en modo `"a"` (añadir al final). `with` lo cierra solo al terminar. `utf-8` es la forma de guardar las letras. |
| 77 | Escribe la línea. `\n` es un salto de línea. |
| 78 | También la muestra en pantalla, si hay una ventana. |

### `start`: lanzar un programa de Windows

```python
 81  def start(command):
 82      return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
 83                              stderr=subprocess.STDOUT, text=True, encoding="oem",
 84                              errors="replace", creationflags=NO_WINDOW)
```

| Línea | Qué hace |
|---|---|
| 81 | Recibe la orden que se quiere ejecutar, por ejemplo `ping`. |
| 82 | La lanza sin esperar a que acabe. No le envía nada por teclado y recoge lo que escriba. |
| 83 | Junta los mensajes de error con el resto y lo trata como texto, con el juego de letras de la consola de Windows (`oem`). |
| 84 | Si aparece una letra rara la sustituye en vez de fallar, y no abre ventana. |

### `output`: lanzar un programa y esperar su respuesta

```python
 87  def output(command, limit=60):
 88      p = start(command)
 89      try:
 90          return p.communicate(timeout=limit)[0]
 91      except subprocess.TimeoutExpired:
 92          p.kill()
 93          return ""
```

| Línea | Qué hace |
|---|---|
| 87 | Recibe la orden y un límite de tiempo, que es 60 segundos si no se indica otro. |
| 88 | Lanza el programa con la función anterior. |
| 89 | Empieza un intento que podría fallar. |
| 90 | Espera a que acabe y devuelve lo que ha escrito. `[0]` elige el texto. |
| 91 | Si se pasa del límite de tiempo… |
| 92 | …cierra ese programa… |
| 93 | …y devuelve un texto vacío. |

### `powershell`: ejecutar código de PowerShell

```python
 96  def powershell(code):
 97      return output(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code])
```

| Línea | Qué hace |
|---|---|
| 96 | Recibe el código que se quiere ejecutar. |
| 97 | Llama a PowerShell con ese código. `-NoProfile` no carga tu configuración personal; `-ExecutionPolicy Bypass` permite ejecutarlo solo en esta llamada, sin cambiar Windows. |

## 4. Red: ¿dónde estoy y cómo va?

### `read_ssids`: encontrar el nombre de la Wi-Fi

El SSID es el nombre de la red Wi-Fi.

```python
100  # ---------- network ----------
101  def read_ssids(text):
102      return [s.strip() for s in re.findall(r"^\s*SSID\s*:[ \t]*(.*)$", text, re.M)]
```

| Línea | Qué hace |
|---|---|
| 100 | Comentario que separa secciones. |
| 101 | Recibe el texto que da Windows sobre la Wi-Fi. |
| 102 | Busca las líneas que empiezan por `SSID :` y se queda con lo que va detrás. `strip()` quita los espacios sobrantes. Al exigir que la línea empiece así, no se confunde con `BSSID`, que es otra cosa. |

### `connected_networks`: ¿a qué redes estoy conectado?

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

| Línea | Qué hace |
|---|---|
| 105 | No recibe nada. Devuelve una lista de nombres. |
| 106 | Ejecuta `netsh wlan show interfaces`, que describe la Wi-Fi, y extrae los nombres. |
| 107-108 | Si ha encontrado alguno, los devuelve y termina. |
| 109 | Comentario: Windows 11 puede ocultar el nombre. |
| 110 | Plan B: pide a PowerShell los nombres de las redes conectadas y los separa por líneas. |
| 111 | Quita los espacios sobrantes y las líneas vacías. |
| 112-113 | Devuelve los nombres tal cual y también sin el número final, porque Windows a veces crea nombres como `HOME 2`. |

### `on_network`: ¿estoy en la Wi-Fi configurada?

```python
116  def on_network():
117      return bool(WIFI_NAME) and WIFI_NAME in connected_networks()
```

| Línea | Qué hace |
|---|---|
| 116 | No recibe nada. Devuelve verdadero o falso. |
| 117 | Verdadero si hay una Wi-Fi configurada **y** está entre las conectadas. |

### `read_band` y `read_gateway`: ¿qué banda uso y cuál es mi primer router?

Las dos buscan un dato dentro de un texto que da Windows. Sirven para saber en qué tramo de casa está un problema.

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

| Línea | Qué hace |
|---|---|
| 120 | Recibe el texto de `netsh wlan show interfaces`. |
| 121 | Descripción de la función. |
| 122 | Busca una línea que termine en 2,4, 5 o 6 GHz. No busca la palabra «Banda» porque cambia con el idioma de Windows. |
| 123 | Devuelve la banda, siempre con punto (`2.4 GHz`), o `None` si no aparece. |
| 126 | Recibe la tabla de rutas de Windows. |
| 127 | Descripción de la función. |
| 128 | Busca las rutas por defecto, las que empiezan por `0.0.0.0 0.0.0.0`, y de cada una saca la puerta de enlace y la métrica. |
| 129 | Devuelve la puerta de enlace con la métrica más baja, que es la que usa Windows. Si no hay ninguna, `None`. |

### `probe_router`: ¿responde el router?

Intenta conectar varias veces con su página web.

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

| Línea | Qué hace |
|---|---|
| 132 | Recibe `n`, el número de intentos. |
| 133 | Descripción de la función. |
| 134 | Lista vacía donde irán los tiempos, en milisegundos. |
| 135 | Repite `n` veces. `i` va contando desde 0. |
| 136-137 | En todos los intentos menos el primero, espera antes 0,3 segundos. |
| 138 | Pone en marcha el cronómetro. |
| 139 | Empieza el intento. |
| 140 | Conecta con la página web del router, en el puerto guardado (normalmente el 80), con 2 segundos de límite, y cierra enseguida. |
| 141 | Si lo consigue, apunta el tiempo. Multiplica por 1000 para pasar de segundos a milisegundos. |
| 142-143 | Si falla, no hace nada (`pass`): al faltar ese tiempo en la lista, contará como fallo. |
| 144 | Devuelve dos datos: el porcentaje de fallos y el tiempo medio, o `None` si no respondió ninguna vez. `len` cuenta elementos y `sum` los suma. |

### `router_identity`: reconocer tu router

```python
147  def router_identity():
148      """MAC address of the router or, if Windows does not give it, the signature of its web page."""
149      m = re.search(r"(?:[0-9a-f]{2}-){5}[0-9a-f]{2}", output(["arp", "-a", ROUTER]), re.I)
150      return {"mac": m.group(0).lower() if m else None, "web": web_signature()}
```

| Línea | Qué hace |
|---|---|
| 147 | No recibe nada. |
| 148 | Descripción de la función. |
| 149 | Pide a Windows la **MAC** del router, su número de fábrica, con `arp`. El patrón busca seis parejas de cifras o letras separadas por guiones, como `a1-b2-c3-d4-e5-f6`. |
| 150 | Devuelve un diccionario con la MAC, si la encontró, y la firma de su página web. |

### `web_signature`: una segunda forma de reconocerlo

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

| Línea | Qué hace |
|---|---|
| 153 | No recibe nada. |
| 154 | Prepara una conexión directa, sin pasar por intermediarios (**proxy**). |
| 155 | Empieza el intento. |
| 156 | Abre la página del router, con 10 segundos de límite. |
| 157 | Lee como mucho 500.000 bytes y los convierte en texto. |
| 158-159 | Si no se puede, devuelve `None`. |
| 160 | Busca el título de la página, lo que va entre `<title>` y `</title>`. |
| 161 | Devuelve el título y si aparece la palabra «mercusys», separados por `\|`. |

### `is_same_router`: ¿es el mismo de la instalación?

```python
164  def is_same_router(saved, current):
165      if saved["mac"] and current["mac"]:
166          return saved["mac"] == current["mac"]
167      return bool(saved["web"]) and saved["web"] == current["web"]
```

| Línea | Qué hace |
|---|---|
| 164 | Recibe la identidad guardada al instalar y la actual. |
| 165-166 | Si tiene la MAC de ambas, responde si son iguales. |
| 167 | Si falta alguna MAC, compara la firma web. `bool(...)` exige que haya una firma guardada. |

### `read_ping`: interpretar la respuesta de ping

```python
170  def read_ping(text, sent):
171      """Returns (% lost, average ms). Only lines with TTL= count."""
172      ms = [int(m.group(1)) for l in text.splitlines() if "TTL=" in l.upper()
173            for m in [re.search(r"[=<]\s*(\d+)\s*ms", l)] if m]
174      return round(100 * (1 - len(ms) / sent)), (sum(ms) / len(ms) if ms else None)
```

| Línea | Qué hace |
|---|---|
| 170 | Recibe el texto que dio `ping` y cuántos paquetes se enviaron. |
| 171 | Descripción de la función. |
| 172 | Recorre las líneas que contienen `TTL=`, que solo aparece en las respuestas reales, y guarda el número de milisegundos. |
| 173 | Busca ese número: va detrás de `=` o `<` y delante de `ms`. Si no lo hay, descarta la línea. |
| 174 | Devuelve el porcentaje perdido y la media, igual que en la línea 144. |

### `pings`: hacer ping a varios sitios a la vez

```python
177  def pings(targets, n):
178      ps = [start(["ping", "-n", str(n), "-w", "2000", t]) for t in targets]
179      return [read_ping(p.communicate()[0], n) for p in ps]
```

| Línea | Qué hace |
|---|---|
| 177 | Recibe los destinos y el número de paquetes. |
| 178 | Lanza un `ping` por destino sin esperar, así funcionan a la vez. `-n` es la cantidad y `-w` `2000`, los milisegundos de espera. |
| 179 | Espera a que terminen y devuelve el resultado de cada uno. |

### `network_bytes`: cuánto ha transferido el ordenador

```python
182  def network_bytes():
183      for l in output(["netstat", "-e"]).splitlines():
184          m = re.search(r"(\d+)\s+(\d+)\s*$", l)
185          if m:
186              return int(m.group(1)) + int(m.group(2))
187      return 0
```

| Línea | Qué hace |
|---|---|
| 182 | No recibe nada. |
| 183 | Ejecuta `netstat -e`, que muestra los totales de red, y recorre sus líneas. |
| 184 | Busca una línea que termine en dos números: bytes recibidos y enviados. |
| 185-186 | En la primera que encuentra, devuelve la suma de ambos. |
| 187 | Si no encuentra ninguna, devuelve 0. |

### `download`: una de las descargas simultáneas

Se ejecutan varias copias de esta función a la vez, cada una en un **hilo** (una tarea en paralelo). No guardan nada en el disco.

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

| Línea | Qué hace |
|---|---|
| 190 | Recibe la lista donde se apunta lo recibido, qué número de descarga es, la señal de parar y la lista de fallos. |
| 191 | Descripción de la función. |
| 192 | Prepara una conexión segura con el servidor de pruebas de Cloudflare. Si pasa 10 segundos sin responder, da error. |
| 193 | Empieza el intento. |
| 194 | Repite hasta que se dé la señal de parar. |
| 195 | Comentario sobre la línea siguiente. |
| 196 | Pide una parte de 10 MB. `User-Agent` es el nombre con el que se presenta, como hace un navegador. |
| 197 | Recibe el principio de la respuesta. |
| 198-200 | El código 200 significa «correcto». Si llega otro, lo anota como fallo y termina (`break`). |
| 201 | Lee datos hasta que se dé la señal de parar. |
| 202 | Lee un trozo de hasta 16.384 bytes. Sustituye al anterior, que se descarta. |
| 203-204 | Si no llega nada más, esta parte ha terminado y pide otra. |
| 205 | Suma el tamaño del trozo en su casilla de la lista. `+=` significa «añade a lo que había». |
| 206-207 | Si la conexión se corta, anota el tipo de error. |
| 208-209 | Cierra la conexión siempre, haya error o no. |

### `measure_speed`: medir la bajada

Pone en marcha todas las descargas, mira cada poco cuánto llevan entre todas y calcula el ritmo.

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

| Línea | Qué hace |
|---|---|
| 212 | No recibe nada. |
| 213 | Descripción de la función. |
| 214 | Prepara una casilla a cero por descarga, una lista vacía para los fallos y la señal de parar. |
| 215-216 | Crea los hilos, uno por descarga. `daemon=True` permite cerrar el programa sin esperarlos. |
| 217-218 | Los pone en marcha. |
| 219 | Prepara una lista vacía de anotaciones y calcula la hora límite. |
| 220-221 | Repite mientras quede tiempo, no se haya llegado a los megabytes de `TEST_MB` y siga viva alguna descarga. `1e6` es un millón. |
| 222 | Espera 0,2 segundos. |
| 223-224 | Si ya ha llegado algo, anota la hora y el total recibido entre todas. |
| 225 | Da la señal de parar a todas a la vez. |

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

| Línea | Qué hace |
|---|---|
| 226-227 | Si hubo fallos, los apunta en el registro. |
| 228-229 | Con menos de dos anotaciones no se puede calcular: devuelve «sin dato». |
| 230 | Comentario sobre las líneas siguientes. |
| 231 | Toma como final la última anotación. |
| 232 | Toma como inicio la primera con 2 MB o más, para no contar el arranque. Si no la hay, usa la primera de todas. |
| 233-234 | Si desde ahí llegó menos de 1 MB, usa la primera anotación. |
| 235 | Calcula los Mbps: los bytes recibidos entre el inicio y el final, por 8 son bits, entre un millón son megabits, y entre los segundos transcurridos. |

### `measure`: reunir todas las medidas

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

| Línea | Qué hace |
|---|---|
| 238 | Recibe si esta vez toca medir la velocidad. |
| 239 | Crea el diccionario `r` con el resultado de 5 sondeos al router y la banda Wi-Fi. |
| 240 | Busca la puerta de enlace, el primer router por el que pasa tu conexión. |
| 241-242 | Prepara la lista de routers de casa. Si la puerta de enlace es otro equipo, como un sistema Wi-Fi en malla, mide los dos; si no, solo el router. |
| 243 | Anota los bytes transferidos hasta ahora y la hora. |
| 244 | Comentario sobre las líneas siguientes. |
| 245 | Hace 20 ping a la vez a los dos destinos de Internet y a los routers de casa. El `*` vacía una lista dentro de otra. |
| 246 | De los dos primeros resultados, los de Internet, se queda con el mejor: `min` elige el de menos pérdida y, si empatan, el de menos tiempo. `lambda` es una función pequeña que indica qué comparar. |
| 247 | Guarda los demás resultados con el nombre de cada router. `zip` los empareja. |
| 248 | Calcula cuánto ha usado la red el ordenador durante esos ping, en Mbps. |
| 249 | `free` (libre) es verdadero si ese uso es menor de 2 Mbps. |
| 250-251 | Mide la velocidad solo si toca, si no está desactivada, si la red está libre y si hay Internet. Si no, guarda `None`. |
| 252 | Devuelve todas las medidas. |


### `evaluate`: ¿bien o mal?

Aquí está el criterio. Se detiene en el primer `return` que se cumple, así que el orden importa.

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

| Línea | Qué hace |
|---|---|
| 255 | Recibe las medidas. |
| 256 | Descripción: devuelve un veredicto y su motivo. El veredicto es `good` (bien), `bad` (mal) o `ignore` (ignorar). |
| 257-258 | Si fallan el 60 % o más de los sondeos al router, «ignorar». |
| 259-260 | Si se pierde el 100 % de los ping, «mal»: no hay Internet. |
| 261 | Separa la pérdida y la latencia en dos variables. |
| 262-263 | Si tu ordenador estaba usando la red, «bien», y lo indica con un decimal (`:.1f`). |
| 264 | Prepara el texto con las medidas. `:.0f` es sin decimales. |
| 265-266 | Si se midió la velocidad, la añade al texto. |
| 267-268 | `bad` es verdadero si se pasa de pérdida, **o** de latencia, **o** si la velocidad medida no llega al mínimo. |
| 269 | Devuelve el veredicto y el texto. |

### `home_details`: qué pasa dentro de casa

```python
272  def home_details(r):
273      """Wi-Fi band and response of each router at home. Only for the log: it decides nothing."""
274      parts = [f"Wi-Fi {r['band']}"] if r["band"] else []
275      for name, (loss, ms) in r["home"].items():
276          parts.append(f"{name} no reply" if ms is None
277                       else f"{name} {ms:.0f} ms" + (f" (loss {loss}%)" if loss else ""))
278      return "  | " + ", ".join(parts)
```

| Línea | Qué hace |
|---|---|
| 272 | Recibe las medidas. |
| 273 | Descripción: solo prepara texto para el registro, no decide nada. |
| 274 | Empieza una lista con la banda Wi-Fi, si se conoce. |
| 275 | Recorre los routers medidos: nombre, pérdida y tiempo. |
| 276-277 | Añade su tiempo medio, y la pérdida solo si la hay. Si no respondió ninguna vez, `no reply` (sin respuesta). |
| 278 | Une las partes con comas y las separa del resto de la línea con `|`. |

## 5. Cifrar la contraseña (avanzado)

Es la parte más difícil porque habla directamente con Windows. La idea es sencilla: entran datos y salen cifrados, o al revés. Solo tu usuario de Windows puede descifrarlos.

### `Blob`: el formato que entiende Windows

```python
281  # ---------- password encrypted with your Windows user (DPAPI) ----------
282  class Blob(ctypes.Structure):
283      _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]
```

| Línea | Qué hace |
|---|---|
| 281 | Comentario que separa secciones. |
| 282 | `class` define un tipo de dato propio, aquí con la forma que pide Windows. |
| 283 | Tiene dos partes: `n`, el tamaño, y `p`, la dirección de memoria donde están los datos. |

### `dpapi`: cifrar o descifrar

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

| Línea | Qué hace |
|---|---|
| 286 | Recibe los datos y si hay que cifrar (`True`) o descifrar (`False`). |
| 287-288 | Coge de Windows la función de cifrar o la de descifrar, según el caso. |
| 289-290 | Declara qué tipo de datos recibe esa función. |
| 291 | Declara que devuelve un número: 0 si ha fallado. |
| 292 | Copia los datos a una zona de memoria. |
| 293 | Prepara dos `Blob`: uno de entrada con esos datos y otro vacío para el resultado. |
| 294-295 | Llama a Windows. Si falla, `raise` provoca un error con la explicación de Windows. El `1` pide que no muestre ventanas. |
| 296-297 | Copia el resultado y lo devuelve. |
| 298-301 | `finally` se ejecuta siempre, haya error o no. Libera la memoria que reservó Windows. |

## 6. Hablar con el router

### `connect`: iniciar sesión

```python
304  # ---------- router ----------
305  def connect(client, user, password):
306      import tplinkrouterc6u
307      r = getattr(tplinkrouterc6u, client)(f"http://{ROUTER}", password, user, timeout=15)
308      r.authorize()
309      return r
```

| Línea | Qué hace |
|---|---|
| 304 | Comentario que separa secciones. |
| 305 | Recibe el tipo de cliente, el usuario y la contraseña. |
| 306 | Carga la librería del router. Se hace aquí para cargarla solo cuando hace falta. |
| 307 | Crea la conexión con el tipo elegido. `getattr` busca una herramienta por su nombre. |
| 308 | Inicia sesión. Si la contraseña es incorrecta, da error. |
| 309 | Devuelve la conexión, lista para usar. |

### `find_client`: ¿cómo se habla con este router?

Cada familia de routers inicia sesión de una forma distinta. Esta función busca la que funciona.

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

| Línea | Qué hace |
|---|---|
| 312 | Recibe usuario y contraseña. |
| 313 | Descripción de la función. |
| 314 | Prueba uno a uno los cuatro tipos de cliente de la familia 4G. |
| 315-317 | Intenta entrar. Si puede, muestra el modelo y devuelve el nombre del cliente; con `return` ya no prueba más. |
| 318-319 | Si falla, muestra el motivo, con 150 letras como mucho. |
| 320-321 | Si el router dice que la contraseña es incorrecta, termina, para no bloquearlo con más intentos. |
| 322 | Espera 2 segundos antes de probar el siguiente. |
| 323 | Si no ha servido ninguno, avisa de que va a probar otros modelos. |
| 324 | Empieza el intento. |
| 325-326 | Usa el detector de la librería, que prueba todos los modelos que conoce. |
| 327 | Cierra la sesión que haya abierto el detector. |
| 328 | Se queda con el nombre del cliente encontrado. |
| 329 | Comentario sobre las líneas siguientes. |
| 330-331 | Vuelve a entrar con ese nombre, igual que hará el reinicio. Si funciona aquí, funcionará después. |
| 332-334 | Si no reconoce el router, muestra el motivo y devuelve `None`. |

### `show_model`: enseñar el modelo

```python
337  def show_model(r):
338      try:
339          print(msg("connected", model=r.get_firmware().model or "router"))
340      finally:
341          disconnect(r)
```

| Línea | Qué hace |
|---|---|
| 337 | Recibe una sesión abierta. |
| 338-339 | Muestra el modelo del router. |
| 340-341 | `finally` se ejecuta siempre, haya error o no: cierra la sesión, porque estos routers solo admiten una a la vez. |

### `disconnect`: cerrar sesión

```python
344  def disconnect(r):
345      try:
346          r.logout()
347      except Exception:
348          pass
```

| Línea | Qué hace |
|---|---|
| 344 | Recibe la conexión. |
| 345-346 | Intenta cerrar la sesión. |
| 347-348 | Si falla, no pasa nada: el router la cerrará por su cuenta. |

### `restart_router`: reiniciar y comprobarlo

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

| Línea | Qué hace |
|---|---|
| 351 | No recibe nada. Devuelve si el reinicio ha funcionado. |
| 352 | Descripción de la función. |
| 353 | Lee el archivo cifrado, lo descifra y lo convierte en un diccionario. |
| 354-356 | Si no es el mismo router de la instalación, lo apunta y se detiene **sin enviar la contraseña**. |
| 357-358 | Intenta iniciar sesión. |
| 359-361 | Si no puede, apunta el error y termina. `type(e).__name__` es el tipo de error. |
| 362-363 | Pide el reinicio. |
| 364-365 | Si hay un error lo apunta, pero sigue: el router puede apagarse antes de contestar. |
| 366 | Calcula el momento límite: dentro de 90 segundos. |
| 367 | Repite hasta entonces. |
| 368-370 | Si el router no responde a ninguno de 3 sondeos, es que se ha apagado: lo apunta y devuelve verdadero. |
| 371 | Si aún responde, espera 2 segundos y vuelve a mirar. |
| 372-374 | Si pasan los 90 segundos y sigue encendido, lo apunta, cierra sesión y devuelve falso. |

## 7. `check`: el corazón del programa

Es lo que Windows ejecuta cada 5 minutos. Decide si medir, qué apuntar y si reiniciar.

### Primera parte: ¿hay que medir?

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

| Línea | Qué hace |
|---|---|
| 377 | Comentario que separa secciones. |
| 378 | No recibe nada. |
| 379 | Carga la memoria en `s` (de *state*) y la hora actual en `now`, en segundos. |
| 380 | Si no estás en la Wi-Fi configurada… |
| 381-382 | …y había fallos acumulados, los pone a cero. `{**s, "failures": 0}` es una copia de `s` con ese valor cambiado. |
| 383 | Termina sin medir. |
| 384 | Coge los intentos de reinicio anteriores y conserva los de las últimas 24 horas (86.400 segundos). |
| 385-386 | Si el último fue hace menos de 10 minutos (600 segundos), termina para dejar que el router arranque. |
| 387 | Comentario sobre las líneas siguientes. |
| 388 | `recent` es verdadero si la última prueba fue hace menos de 15 minutos: 5 minutos × 60 segundos × 3. |
| 389 | Recupera los fallos seguidos solo si la última prueba es reciente. Si no, empieza en 0. |
| 390 | `due` (toca) es verdadero si hay fallos acumulados o si han pasado 30 minutos desde la última medida de velocidad. |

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

| Línea | Qué hace |
|---|---|
| 391 | Hace las medidas. |
| 392 | Las evalúa y obtiene veredicto y motivo. |
| 393 | Actualiza el contador: «mal» suma uno, «bien» lo pone a 0 e «ignorar» lo deja igual. |
| 394-396 | Apunta el resultado en mayúsculas, ocupando 8 letras para que quede alineado. Si es malo, añade el contador, por ejemplo `(2/3)`. Al final van los datos de casa. |
| 397-398 | Prepara la memoria nueva: fallos, intentos, hora de esta prueba y hora de la última medida de velocidad. |

### Segunda parte: ¿hay que reiniciar?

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

| Línea | Qué hace |
|---|---|
| 399 | Solo sigue si esta prueba es mala y ya van 3 o más seguidas. |
| 400-401 | Si se ha llegado al máximo de 3 intentos en 24 horas, lo apunta y no reinicia. |
| 402-403 | Si el último intento fue hace menos de 2 horas (se multiplica por 3600 para pasarlas a segundos), tampoco. |
| 404 | En cualquier otro caso, reinicia. |
| 405 | Comentario sobre las líneas siguientes. |
| 406-407 | Pone los fallos a 0, añade este intento y lo guarda **antes** de reiniciar. Así los límites se respetan aunque algo falle. |
| 408 | Reinicia el router. |
| 409 | Guarda la memoria. Está fuera del `if`, así que ocurre siempre que se llega aquí. |

## 8. Instalación

### `create_task`: programarlo en Windows (avanzado)

Prepara un texto con código de PowerShell y lo ejecuta. Las piezas `$a`, `$t` y `$s` son variables de PowerShell.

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

| Línea | Qué hace |
|---|---|
| 412 | No recibe nada. |
| 413 | Busca `pythonw.exe`, el Python sin ventana, junto al Python que se está usando. |
| 414 | Función pequeña que duplica las comillas simples de una ruta, para que PowerShell no se confunda. |
| 415 | Ejecuta el código formado por las líneas siguientes y devuelve su respuesta. |
| 416 | Si algo falla, que se detenga. |
| 417 | **Qué** ejecutar: `pythonw.exe` con este mismo archivo (`__file__`). |
| 418-419 | **Cuándo**: a partir de dentro de un minuto y repitiendo cada 5 minutos. |
| 420-421 | **Cómo**: también con batería, recuperando las que se pierdan, sin lanzar dos a la vez y con un máximo de 10 minutos. |
| 422 | Registra la tarea con el nombre `wifi-watchdog`. `-Force` sustituye la anterior. |
| 423 | Si todo ha ido bien, escribe `TASK_OK` como señal. |

### `ask_language`: elegir idioma

```python
426  def ask_language():
427      default = "2" if LANGUAGE == "es" else "1"
428      answer = input(f"Language / Idioma: 1 = English, 2 = Español [Enter / Intro = {default}]: ").strip()
429      return "es" if (answer or default) == "2" else "en"
```

| Línea | Qué hace |
|---|---|
| 426 | No recibe nada. Devuelve `en` o `es`. |
| 427 | Propone el idioma guardado: 2 si es español, 1 si no. |
| 428 | Pregunta en los dos idiomas a la vez, porque todavía no sabe cuál prefieres. |
| 429 | Si solo pulsas Intro, `answer` está vacío y `or` usa el valor propuesto. Con 2 devuelve español; con cualquier otra cosa, inglés. |

### `ask_restart_mode`: ¿reiniciar o solo vigilar?

```python
432  def ask_restart_mode():
433      default = "1" if RESTART else "2"
434      return (input(msg("ask_mode", default=default)).strip() or default) != "2"
```

| Línea | Qué hace |
|---|---|
| 432 | No recibe nada. Devuelve verdadero si hay que reiniciar. |
| 433 | Propone lo que se eligió la última vez. |
| 434 | Pregunta. Todo lo que no sea un 2 significa vigilar y reiniciar. |

### `install_restart`: contraseña y prueba

Solo se usa si has elegido reiniciar.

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

| Línea | Qué hace |
|---|---|
| 437 | Recibe los ajustes que habrá que guardar. |
| 438 | Descripción de la función. |
| 439 | Obtiene la identidad del router. |
| 440-441 | Si no ha conseguido ni la MAC ni la firma web, termina. |
| 442 | Pide cerrar la página del router, porque puede impedir la conexión. |
| 443 | Pregunta el usuario. Si solo pulsas Intro, usa `admin`. |
| 444 | Pide la contraseña sin mostrarla. |
| 445 | Busca el tipo de cliente que funciona. |
| 446-447 | Si no hay ninguno, avisa y termina. |
| 448 | Guarda los ajustes en `config.json`. |
| 449-450 | Junta cliente, usuario, contraseña e identidad, los cifra y los guarda en `credentials.bin`. |
| 451 | Pregunta si quieres probar el reinicio. Solo reinicia si respondes que sí, en inglés o en español, en minúscula o mayúscula. |
| 452 | Apunta el intento, para que cuente en los límites. |
| 453-454 | Reinicia. Si falla, avisa y termina. |

### `install`, primera parte: idioma, red y router

`sys.exit(...)` muestra un mensaje y termina el programa.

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

| Línea | Qué hace |
|---|---|
| 457 | No recibe nada. |
| 458 | `global` permite cambiar aquí cinco variables que se crearon fuera de la función. |
| 459 | Pregunta el idioma. A partir de aquí, `msg` responde en el elegido. |
| 460-462 | Mira a qué redes estás conectado. Si no hay ninguna, avisa y termina. |
| 463 | Valor que se propone: la Wi-Fi ya configurada o, si no hay, la actual. |
| 464 | `input` pregunta y espera. Si solo pulsas Intro, usa el valor propuesto. |
| 465-466 | Si no estás conectado a esa Wi-Fi, avisa y termina. |
| 467 | Pregunta si hay que reiniciar o solo vigilar. |
| 468-469 | Dirección que se propone: la ya guardada, la puerta de enlace o la más habitual, por ese orden. `or` se queda con la primera que tenga valor. |
| 470 | Pregunta la dirección del router. |
| 471 | Comentario sobre las líneas siguientes. |
| 472-474 | Prueba el puerto 80 y, si solo se va a vigilar, también el 443. Se queda con el primero que responda. |
| 475-479 | El `else` de un `for` se ejecuta si no hubo `break`: el router no responde, así que lo indica y muestra la dirección IP y la puerta de enlace de cada conexión, para poder diagnosticarlo. |
| 480 | Termina. |

### `install`, segunda parte: guardar y crear la tarea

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

| Línea | Qué hace |
|---|---|
| 481-482 | Prepara los ajustes que se guardarán en `config.json`. |
| 483-484 | Si hay que reiniciar, pide la contraseña y la prueba. |
| 485-486 | Si solo se va a vigilar, guarda los ajustes. |
| 487 | Borra la contraseña de una instalación anterior, porque ya no hace falta. |
| 488 | Crea la tarea de Windows. |
| 489-490 | Si en la respuesta no está `TASK_OK`, muestra el error y termina. |
| 491 | Confirma que todo está listo e indica dónde está el registro. |

## 9. El arranque

Aunque está al final, es lo primero que decide qué hacer. Las líneas anteriores solo definen funciones; aquí se empieza a usarlas.

### Elegir qué hacer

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

| Línea | Qué hace |
|---|---|
| 494 | Se cumple cuando el archivo se ejecuta directamente. Es una fórmula habitual en Python. |
| 495 | Mira si se escribió una palabra detrás del nombre del programa, como `install`. |
| 496-497 | Con `install`, instala. |
| 498-499 | Si aún no se ha instalado, no sabe qué Wi-Fi vigilar: lo apunta en el registro y no sigue. |
| 500-501 | Con `status`, dice si estás en la Wi-Fi configurada… |
| 502 | …avisa de que está midiendo… |
| 503 | …mide… |
| 504 | …y muestra el veredicto y el motivo, unidos con `:`, y detrás los datos de casa. |
| 505-507 | Sin ninguna palabra, que es como lo llama la tarea de Windows, hace una comprobación normal. |
| 508-509 | Si ocurre un error inesperado, lo apunta en el registro. Sin ventana, es la única forma de enterarse. |

## Un ejemplo completo

Son las 18:00, estás en la Wi-Fi configurada y la conexión empieza a ir mal:

1. **18:00.** Windows ejecuta el archivo y `check` llama a `measure`. Se pierde el 30 % de los paquetes. `evaluate` dice «mal» y se apunta `(1/3)`.
2. **18:05.** Lee en `state.json` que ya había un fallo. Vuelve a ir mal: `(2/3)`.
3. **18:10.** Tercera mala: `(3/3)`. Como no hay reinicios recientes, guarda el intento y llama a `restart_router`.
4. **18:11.** El router deja de responder y se apunta «RESTART under way» (reinicio en marcha).
5. **18:15.** Han pasado menos de 10 minutos desde el intento, así que termina sin medir.
6. **18:20 o 18:25.** Vuelve a medir. Si va bien, apunta `GOOD` y el contador sigue en 0.

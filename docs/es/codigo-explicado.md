# `wifi_watchdog.py` explicado línea a línea

[English](../en/code-walkthrough.md) · **Español**

Para quien no está familiarizado con Python. No hace falta saber programar: la primera sección explica las ideas que se repiten y el resto recorre el archivo de arriba abajo.

## Cómo leer esta guía

- Cada bloque de código es un trozo del programa real, con sus números de línea. La tabla de debajo explica cada línea.
- El código está en inglés, como es habitual en el sector. Al presentar cada función o variable se explica qué significa.
- Los números corresponden a la versión 1.3. Si añades o quitas líneas, dejarán de coincidir.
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
  1  """Monitors the home internet connection and restarts the Mercusys router when it degrades.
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
 61  LANGUAGE = read_json(CONFIG).get("language", "en")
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
| 61 | Idioma elegido al instalar: `en` o `es`. Si no hay ninguno guardado, inglés. |

### `msg`: un texto en el idioma elegido

Los textos están en `messages.py`, en dos diccionarios con las mismas etiquetas: uno en inglés (`en`) y otro en español (`es`). Así el programa pide `done` y no le importa en qué idioma está.

```python
 64  def msg(key, **values):
 65      """Text in the chosen language, with its {blanks} filled in."""
 66      return MESSAGES[LANGUAGE][key].format(**values)
```

| Línea | Qué hace |
|---|---|
| 64 | Recibe la etiqueta del texto (`key`) y los datos para rellenarlo. `**values` admite cualquier cantidad de datos con nombre. |
| 65 | Descripción de la función. |
| 66 | Busca el idioma, después el texto, y `format` cambia cada hueco, como `{wifi}`, por su valor. |

## 3. Utilidades

### `log`: apuntar en el registro

Recibe un texto y lo añade al registro con la fecha.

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

| Línea | Qué hace |
|---|---|
| 69 | Define la función `log`, que recibe `text`. |
| 70 | Crea la carpeta de datos. `exist_ok=True` evita un error si ya existe. |
| 71 | Comprueba si el registro existe y ocupa más de 1 MB. Los `_` solo ayudan a leer el número. |
| 72 | Si es así, lo renombra a `watchdog.previous.log` y sustituye al anterior. |
| 73 | Prepara la línea: fecha, hora y el texto. `%Y-%m-%d %H:%M:%S` es año-mes-día y hora:minuto:segundo. |
| 74 | Abre el archivo en modo `"a"` (añadir al final). `with` lo cierra solo al terminar. `utf-8` es la forma de guardar las letras. |
| 75 | Escribe la línea. `\n` es un salto de línea. |
| 76 | También la muestra en pantalla, si hay una ventana. |

### `start`: lanzar un programa de Windows

```python
 79  def start(command):
 80      return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
 81                              stderr=subprocess.STDOUT, text=True, encoding="oem",
 82                              errors="replace", creationflags=NO_WINDOW)
```

| Línea | Qué hace |
|---|---|
| 79 | Recibe la orden que se quiere ejecutar, por ejemplo `ping`. |
| 80 | La lanza sin esperar a que acabe. No le envía nada por teclado y recoge lo que escriba. |
| 81 | Junta los mensajes de error con el resto y lo trata como texto, con el juego de letras de la consola de Windows (`oem`). |
| 82 | Si aparece una letra rara la sustituye en vez de fallar, y no abre ventana. |

### `output`: lanzar un programa y esperar su respuesta

```python
 85  def output(command, limit=60):
 86      p = start(command)
 87      try:
 88          return p.communicate(timeout=limit)[0]
 89      except subprocess.TimeoutExpired:
 90          p.kill()
 91          return ""
```

| Línea | Qué hace |
|---|---|
| 85 | Recibe la orden y un límite de tiempo, que es 60 segundos si no se indica otro. |
| 86 | Lanza el programa con la función anterior. |
| 87 | Empieza un intento que podría fallar. |
| 88 | Espera a que acabe y devuelve lo que ha escrito. `[0]` elige el texto. |
| 89 | Si se pasa del límite de tiempo… |
| 90 | …cierra ese programa… |
| 91 | …y devuelve un texto vacío. |

### `powershell`: ejecutar código de PowerShell

```python
 94  def powershell(code):
 95      return output(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code])
```

| Línea | Qué hace |
|---|---|
| 94 | Recibe el código que se quiere ejecutar. |
| 95 | Llama a PowerShell con ese código. `-NoProfile` no carga tu configuración personal; `-ExecutionPolicy Bypass` permite ejecutarlo solo en esta llamada, sin cambiar Windows. |

## 4. Red: ¿dónde estoy y cómo va?

### `read_ssids`: encontrar el nombre de la Wi-Fi

El SSID es el nombre de la red Wi-Fi.

```python
 98  # ---------- network ----------
 99  def read_ssids(text):
100      return [s.strip() for s in re.findall(r"^\s*SSID\s*:[ \t]*(.*)$", text, re.M)]
```

| Línea | Qué hace |
|---|---|
| 98 | Comentario que separa secciones. |
| 99 | Recibe el texto que da Windows sobre la Wi-Fi. |
| 100 | Busca las líneas que empiezan por `SSID :` y se queda con lo que va detrás. `strip()` quita los espacios sobrantes. Al exigir que la línea empiece así, no se confunde con `BSSID`, que es otra cosa. |

### `connected_networks`: ¿a qué redes estoy conectado?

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

| Línea | Qué hace |
|---|---|
| 103 | No recibe nada. Devuelve una lista de nombres. |
| 104 | Ejecuta `netsh wlan show interfaces`, que describe la Wi-Fi, y extrae los nombres. |
| 105-106 | Si ha encontrado alguno, los devuelve y termina. |
| 107 | Comentario: Windows 11 puede ocultar el nombre. |
| 108 | Plan B: pide a PowerShell los nombres de las redes conectadas y los separa por líneas. |
| 109 | Quita los espacios sobrantes y las líneas vacías. |
| 110-111 | Devuelve los nombres tal cual y también sin el número final, porque Windows a veces crea nombres como `HOME 2`. |

### `on_network`: ¿estoy en la Wi-Fi configurada?

```python
114  def on_network():
115      return bool(WIFI_NAME) and WIFI_NAME in connected_networks()
```

| Línea | Qué hace |
|---|---|
| 114 | No recibe nada. Devuelve verdadero o falso. |
| 115 | Verdadero si hay una Wi-Fi configurada **y** está entre las conectadas. |

### `read_band` y `read_gateway`: ¿qué banda uso y cuál es mi primer router?

Las dos buscan un dato dentro de un texto que da Windows. Sirven para saber en qué tramo de casa está un problema.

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

| Línea | Qué hace |
|---|---|
| 118 | Recibe el texto de `netsh wlan show interfaces`. |
| 119 | Descripción de la función. |
| 120 | Busca una línea que termine en 2,4, 5 o 6 GHz. No busca la palabra «Banda» porque cambia con el idioma de Windows. |
| 121 | Devuelve la banda, siempre con punto (`2.4 GHz`), o `None` si no aparece. |
| 124 | Recibe la tabla de rutas de Windows. |
| 125 | Descripción de la función. |
| 126 | Busca las rutas por defecto, las que empiezan por `0.0.0.0 0.0.0.0`, y de cada una saca la puerta de enlace y la métrica. |
| 127 | Devuelve la puerta de enlace con la métrica más baja, que es la que usa Windows. Si no hay ninguna, `None`. |

### `probe_router`: ¿responde el router?

Intenta conectar varias veces con su página web.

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

| Línea | Qué hace |
|---|---|
| 130 | Recibe `n`, el número de intentos. |
| 131 | Descripción de la función. |
| 132 | Lista vacía donde irán los tiempos, en milisegundos. |
| 133 | Repite `n` veces. `i` va contando desde 0. |
| 134-135 | En todos los intentos menos el primero, espera antes 0,3 segundos. |
| 136 | Pone en marcha el cronómetro. |
| 137 | Empieza el intento. |
| 138 | Conecta con el puerto 80 del router, el de su página web, con 2 segundos de límite, y cierra enseguida. |
| 139 | Si lo consigue, apunta el tiempo. Multiplica por 1000 para pasar de segundos a milisegundos. |
| 140-141 | Si falla, no hace nada (`pass`): al faltar ese tiempo en la lista, contará como fallo. |
| 142 | Devuelve dos datos: el porcentaje de fallos y el tiempo medio, o `None` si no respondió ninguna vez. `len` cuenta elementos y `sum` los suma. |

### `router_identity`: reconocer tu router

```python
145  def router_identity():
146      """MAC address of the router or, if Windows does not give it, the signature of its web page."""
147      m = re.search(r"(?:[0-9a-f]{2}-){5}[0-9a-f]{2}", output(["arp", "-a", ROUTER]), re.I)
148      return {"mac": m.group(0).lower() if m else None, "web": web_signature()}
```

| Línea | Qué hace |
|---|---|
| 145 | No recibe nada. |
| 146 | Descripción de la función. |
| 147 | Pide a Windows la **MAC** del router, su número de fábrica, con `arp`. El patrón busca seis parejas de cifras o letras separadas por guiones, como `a1-b2-c3-d4-e5-f6`. |
| 148 | Devuelve un diccionario con la MAC, si la encontró, y la firma de su página web. |

### `web_signature`: una segunda forma de reconocerlo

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

| Línea | Qué hace |
|---|---|
| 151 | No recibe nada. |
| 152 | Prepara una conexión directa, sin pasar por intermediarios (**proxy**). |
| 153 | Empieza el intento. |
| 154 | Abre la página del router, con 10 segundos de límite. |
| 155 | Lee como mucho 500.000 bytes y los convierte en texto. |
| 156-157 | Si no se puede, devuelve `None`. |
| 158 | Busca el título de la página, lo que va entre `<title>` y `</title>`. |
| 159 | Devuelve el título y si aparece la palabra «mercusys», separados por `\|`. |

### `is_same_router`: ¿es el mismo de la instalación?

```python
162  def is_same_router(saved, current):
163      if saved["mac"] and current["mac"]:
164          return saved["mac"] == current["mac"]
165      return bool(saved["web"]) and saved["web"] == current["web"]
```

| Línea | Qué hace |
|---|---|
| 162 | Recibe la identidad guardada al instalar y la actual. |
| 163-164 | Si tiene la MAC de ambas, responde si son iguales. |
| 165 | Si falta alguna MAC, compara la firma web. `bool(...)` exige que haya una firma guardada. |

### `read_ping`: interpretar la respuesta de ping

```python
168  def read_ping(text, sent):
169      """Returns (% lost, average ms). Only lines with TTL= count."""
170      ms = [int(m.group(1)) for l in text.splitlines() if "TTL=" in l.upper()
171            for m in [re.search(r"[=<]\s*(\d+)\s*ms", l)] if m]
172      return round(100 * (1 - len(ms) / sent)), (sum(ms) / len(ms) if ms else None)
```

| Línea | Qué hace |
|---|---|
| 168 | Recibe el texto que dio `ping` y cuántos paquetes se enviaron. |
| 169 | Descripción de la función. |
| 170 | Recorre las líneas que contienen `TTL=`, que solo aparece en las respuestas reales, y guarda el número de milisegundos. |
| 171 | Busca ese número: va detrás de `=` o `<` y delante de `ms`. Si no lo hay, descarta la línea. |
| 172 | Devuelve el porcentaje perdido y la media, igual que en la línea 142. |

### `pings`: hacer ping a varios sitios a la vez

```python
175  def pings(targets, n):
176      ps = [start(["ping", "-n", str(n), "-w", "2000", t]) for t in targets]
177      return [read_ping(p.communicate()[0], n) for p in ps]
```

| Línea | Qué hace |
|---|---|
| 175 | Recibe los destinos y el número de paquetes. |
| 176 | Lanza un `ping` por destino sin esperar, así funcionan a la vez. `-n` es la cantidad y `-w` `2000`, los milisegundos de espera. |
| 177 | Espera a que terminen y devuelve el resultado de cada uno. |

### `network_bytes`: cuánto ha transferido el ordenador

```python
180  def network_bytes():
181      for l in output(["netstat", "-e"]).splitlines():
182          m = re.search(r"(\d+)\s+(\d+)\s*$", l)
183          if m:
184              return int(m.group(1)) + int(m.group(2))
185      return 0
```

| Línea | Qué hace |
|---|---|
| 180 | No recibe nada. |
| 181 | Ejecuta `netstat -e`, que muestra los totales de red, y recorre sus líneas. |
| 182 | Busca una línea que termine en dos números: bytes recibidos y enviados. |
| 183-184 | En la primera que encuentra, devuelve la suma de ambos. |
| 185 | Si no encuentra ninguna, devuelve 0. |

### `download`: una de las descargas simultáneas

Se ejecutan varias copias de esta función a la vez, cada una en un **hilo** (una tarea en paralelo). No guardan nada en el disco.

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

| Línea | Qué hace |
|---|---|
| 188 | Recibe la lista donde se apunta lo recibido, qué número de descarga es, la señal de parar y la lista de fallos. |
| 189 | Descripción de la función. |
| 190 | Prepara una conexión segura con el servidor de pruebas de Cloudflare. Si pasa 10 segundos sin responder, da error. |
| 191 | Empieza el intento. |
| 192 | Repite hasta que se dé la señal de parar. |
| 193 | Comentario sobre la línea siguiente. |
| 194 | Pide una parte de 10 MB. `User-Agent` es el nombre con el que se presenta, como hace un navegador. |
| 195 | Recibe el principio de la respuesta. |
| 196-198 | El código 200 significa «correcto». Si llega otro, lo anota como fallo y termina (`break`). |
| 199 | Lee datos hasta que se dé la señal de parar. |
| 200 | Lee un trozo de hasta 16.384 bytes. Sustituye al anterior, que se descarta. |
| 201-202 | Si no llega nada más, esta parte ha terminado y pide otra. |
| 203 | Suma el tamaño del trozo en su casilla de la lista. `+=` significa «añade a lo que había». |
| 204-205 | Si la conexión se corta, anota el tipo de error. |
| 206-207 | Cierra la conexión siempre, haya error o no. |

### `measure_speed`: medir la bajada

Pone en marcha todas las descargas, mira cada poco cuánto llevan entre todas y calcula el ritmo.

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

| Línea | Qué hace |
|---|---|
| 210 | No recibe nada. |
| 211 | Descripción de la función. |
| 212 | Prepara una casilla a cero por descarga, una lista vacía para los fallos y la señal de parar. |
| 213-214 | Crea los hilos, uno por descarga. `daemon=True` permite cerrar el programa sin esperarlos. |
| 215-216 | Los pone en marcha. |
| 217 | Prepara una lista vacía de anotaciones y calcula la hora límite. |
| 218-219 | Repite mientras quede tiempo, no se haya llegado a los megabytes de `TEST_MB` y siga viva alguna descarga. `1e6` es un millón. |
| 220 | Espera 0,2 segundos. |
| 221-222 | Si ya ha llegado algo, anota la hora y el total recibido entre todas. |
| 223 | Da la señal de parar a todas a la vez. |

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

| Línea | Qué hace |
|---|---|
| 224-225 | Si hubo fallos, los apunta en el registro. |
| 226-227 | Con menos de dos anotaciones no se puede calcular: devuelve «sin dato». |
| 228 | Comentario sobre las líneas siguientes. |
| 229 | Toma como final la última anotación. |
| 230 | Toma como inicio la primera con 2 MB o más, para no contar el arranque. Si no la hay, usa la primera de todas. |
| 231-232 | Si desde ahí llegó menos de 1 MB, usa la primera anotación. |
| 233 | Calcula los Mbps: los bytes recibidos entre el inicio y el final, por 8 son bits, entre un millón son megabits, y entre los segundos transcurridos. |

### `measure`: reunir todas las medidas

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

| Línea | Qué hace |
|---|---|
| 236 | Recibe si esta vez toca medir la velocidad. |
| 237 | Crea el diccionario `r` con el resultado de 5 sondeos al router y la banda Wi-Fi. |
| 238 | Busca la puerta de enlace, el primer router por el que pasa tu conexión. |
| 239-240 | Prepara la lista de routers de casa. Si la puerta de enlace es otro equipo, como un sistema Wi-Fi en malla, mide los dos; si no, solo el router. |
| 241 | Anota los bytes transferidos hasta ahora y la hora. |
| 242 | Comentario sobre las líneas siguientes. |
| 243 | Hace 20 ping a la vez a los dos destinos de Internet y a los routers de casa. El `*` vacía una lista dentro de otra. |
| 244 | De los dos primeros resultados, los de Internet, se queda con el mejor: `min` elige el de menos pérdida y, si empatan, el de menos tiempo. `lambda` es una función pequeña que indica qué comparar. |
| 245 | Guarda los demás resultados con el nombre de cada router. `zip` los empareja. |
| 246 | Calcula cuánto ha usado la red el ordenador durante esos ping, en Mbps. |
| 247 | `free` (libre) es verdadero si ese uso es menor de 2 Mbps. |
| 248-249 | Mide la velocidad solo si toca, si no está desactivada, si la red está libre y si hay Internet. Si no, guarda `None`. |
| 250 | Devuelve todas las medidas. |


### `evaluate`: ¿bien o mal?

Aquí está el criterio. Se detiene en el primer `return` que se cumple, así que el orden importa.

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

| Línea | Qué hace |
|---|---|
| 253 | Recibe las medidas. |
| 254 | Descripción: devuelve un veredicto y su motivo. El veredicto es `good` (bien), `bad` (mal) o `ignore` (ignorar). |
| 255-256 | Si fallan el 60 % o más de los sondeos al router, «ignorar». |
| 257-258 | Si se pierde el 100 % de los ping, «mal»: no hay Internet. |
| 259 | Separa la pérdida y la latencia en dos variables. |
| 260-261 | Si tu ordenador estaba usando la red, «bien», y lo indica con un decimal (`:.1f`). |
| 262 | Prepara el texto con las medidas. `:.0f` es sin decimales. |
| 263-264 | Si se midió la velocidad, la añade al texto. |
| 265-266 | `bad` es verdadero si se pasa de pérdida, **o** de latencia, **o** si la velocidad medida no llega al mínimo. |
| 267 | Devuelve el veredicto y el texto. |

### `home_details`: qué pasa dentro de casa

```python
270  def home_details(r):
271      """Wi-Fi band and response of each router at home. Only for the log: it decides nothing."""
272      parts = [f"Wi-Fi {r['band']}"] if r["band"] else []
273      for name, (loss, ms) in r["home"].items():
274          parts.append(f"{name} no reply" if ms is None
275                       else f"{name} {ms:.0f} ms" + (f" (loss {loss}%)" if loss else ""))
276      return "  | " + ", ".join(parts)
```

| Línea | Qué hace |
|---|---|
| 270 | Recibe las medidas. |
| 271 | Descripción: solo prepara texto para el registro, no decide nada. |
| 272 | Empieza una lista con la banda Wi-Fi, si se conoce. |
| 273 | Recorre los routers medidos: nombre, pérdida y tiempo. |
| 274-275 | Añade su tiempo medio, y la pérdida solo si la hay. Si no respondió ninguna vez, `no reply` (sin respuesta). |
| 276 | Une las partes con comas y las separa del resto de la línea con `|`. |

## 5. Cifrar la contraseña (avanzado)

Es la parte más difícil porque habla directamente con Windows. La idea es sencilla: entran datos y salen cifrados, o al revés. Solo tu usuario de Windows puede descifrarlos.

### `Blob`: el formato que entiende Windows

```python
279  # ---------- password encrypted with your Windows user (DPAPI) ----------
280  class Blob(ctypes.Structure):
281      _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.POINTER(ctypes.c_char))]
```

| Línea | Qué hace |
|---|---|
| 279 | Comentario que separa secciones. |
| 280 | `class` define un tipo de dato propio, aquí con la forma que pide Windows. |
| 281 | Tiene dos partes: `n`, el tamaño, y `p`, la dirección de memoria donde están los datos. |

### `dpapi`: cifrar o descifrar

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

| Línea | Qué hace |
|---|---|
| 284 | Recibe los datos y si hay que cifrar (`True`) o descifrar (`False`). |
| 285-286 | Coge de Windows la función de cifrar o la de descifrar, según el caso. |
| 287-288 | Declara qué tipo de datos recibe esa función. |
| 289 | Declara que devuelve un número: 0 si ha fallado. |
| 290 | Copia los datos a una zona de memoria. |
| 291 | Prepara dos `Blob`: uno de entrada con esos datos y otro vacío para el resultado. |
| 292-293 | Llama a Windows. Si falla, `raise` provoca un error con la explicación de Windows. El `1` pide que no muestre ventanas. |
| 294-295 | Copia el resultado y lo devuelve. |
| 296-299 | `finally` se ejecuta siempre, haya error o no. Libera la memoria que reservó Windows. |

## 6. Hablar con el router

### `connect`: iniciar sesión

```python
302  # ---------- router ----------
303  def connect(client, user, password):
304      import tplinkrouterc6u
305      r = getattr(tplinkrouterc6u, client)(f"http://{ROUTER}", password, user, timeout=15)
306      r.authorize()
307      return r
```

| Línea | Qué hace |
|---|---|
| 302 | Comentario que separa secciones. |
| 303 | Recibe el tipo de cliente, el usuario y la contraseña. |
| 304 | Carga la librería del router. Se hace aquí para cargarla solo cuando hace falta. |
| 305 | Crea la conexión con el tipo elegido. `getattr` busca una herramienta por su nombre. |
| 306 | Inicia sesión. Si la contraseña es incorrecta, da error. |
| 307 | Devuelve la conexión, lista para usar. |

### `disconnect`: cerrar sesión

```python
310  def disconnect(r):
311      try:
312          r.logout()
313      except Exception:
314          pass
```

| Línea | Qué hace |
|---|---|
| 310 | Recibe la conexión. |
| 311-312 | Intenta cerrar la sesión. |
| 313-314 | Si falla, no pasa nada: el router la cerrará por su cuenta. |

### `restart_router`: reiniciar y comprobarlo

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

| Línea | Qué hace |
|---|---|
| 317 | No recibe nada. Devuelve si el reinicio ha funcionado. |
| 318 | Descripción de la función. |
| 319 | Lee el archivo cifrado, lo descifra y lo convierte en un diccionario. |
| 320-322 | Si no es el mismo router de la instalación, lo apunta y se detiene **sin enviar la contraseña**. |
| 323-324 | Intenta iniciar sesión. |
| 325-327 | Si no puede, apunta el error y termina. `type(e).__name__` es el tipo de error. |
| 328-329 | Pide el reinicio. |
| 330-331 | Si hay un error lo apunta, pero sigue: el router puede apagarse antes de contestar. |
| 332 | Calcula el momento límite: dentro de 90 segundos. |
| 333 | Repite hasta entonces. |
| 334-336 | Si el router no responde a ninguno de 3 sondeos, es que se ha apagado: lo apunta y devuelve verdadero. |
| 337 | Si aún responde, espera 2 segundos y vuelve a mirar. |
| 338-340 | Si pasan los 90 segundos y sigue encendido, lo apunta, cierra sesión y devuelve falso. |

## 7. `check`: el corazón del programa

Es lo que Windows ejecuta cada 5 minutos. Decide si medir, qué apuntar y si reiniciar.

### Primera parte: ¿hay que medir?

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

| Línea | Qué hace |
|---|---|
| 343 | Comentario que separa secciones. |
| 344 | No recibe nada. |
| 345 | Carga la memoria en `s` (de *state*) y la hora actual en `now`, en segundos. |
| 346 | Si no estás en la Wi-Fi configurada… |
| 347-348 | …y había fallos acumulados, los pone a cero. `{**s, "failures": 0}` es una copia de `s` con ese valor cambiado. |
| 349 | Termina sin medir. |
| 350 | Coge los intentos de reinicio anteriores y conserva los de las últimas 24 horas (86.400 segundos). |
| 351-352 | Si el último fue hace menos de 10 minutos (600 segundos), termina para dejar que el router arranque. |
| 353 | Comentario sobre las líneas siguientes. |
| 354 | `recent` es verdadero si la última prueba fue hace menos de 15 minutos: 5 minutos × 60 segundos × 3. |
| 355 | Recupera los fallos seguidos solo si la última prueba es reciente. Si no, empieza en 0. |
| 356 | `due` (toca) es verdadero si hay fallos acumulados o si han pasado 30 minutos desde la última medida de velocidad. |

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

| Línea | Qué hace |
|---|---|
| 357 | Hace las medidas. |
| 358 | Las evalúa y obtiene veredicto y motivo. |
| 359 | Actualiza el contador: «mal» suma uno, «bien» lo pone a 0 e «ignorar» lo deja igual. |
| 360-362 | Apunta el resultado en mayúsculas, ocupando 8 letras para que quede alineado. Si es malo, añade el contador, por ejemplo `(2/3)`. Al final van los datos de casa. |
| 363-364 | Prepara la memoria nueva: fallos, intentos, hora de esta prueba y hora de la última medida de velocidad. |

### Segunda parte: ¿hay que reiniciar?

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

| Línea | Qué hace |
|---|---|
| 365 | Solo sigue si esta prueba es mala y ya van 3 o más seguidas. |
| 366-367 | Si se ha llegado al máximo de 3 intentos en 24 horas, lo apunta y no reinicia. |
| 368-369 | Si el último intento fue hace menos de 2 horas (se multiplica por 3600 para pasarlas a segundos), tampoco. |
| 370 | En cualquier otro caso, reinicia. |
| 371 | Comentario sobre las líneas siguientes. |
| 372-373 | Pone los fallos a 0, añade este intento y lo guarda **antes** de reiniciar. Así los límites se respetan aunque algo falle. |
| 374 | Reinicia el router. |
| 375 | Guarda la memoria. Está fuera del `if`, así que ocurre siempre que se llega aquí. |

## 8. Instalación

### `create_task`: programarlo en Windows (avanzado)

Prepara un texto con código de PowerShell y lo ejecuta. Las piezas `$a`, `$t` y `$s` son variables de PowerShell.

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

| Línea | Qué hace |
|---|---|
| 378 | No recibe nada. |
| 379 | Busca `pythonw.exe`, el Python sin ventana, junto al Python que se está usando. |
| 380 | Función pequeña que duplica las comillas simples de una ruta, para que PowerShell no se confunda. |
| 381 | Ejecuta el código formado por las líneas siguientes y devuelve su respuesta. |
| 382 | Si algo falla, que se detenga. |
| 383 | **Qué** ejecutar: `pythonw.exe` con este mismo archivo (`__file__`). |
| 384-385 | **Cuándo**: a partir de dentro de un minuto y repitiendo cada 5 minutos. |
| 386-387 | **Cómo**: también con batería, recuperando las que se pierdan, sin lanzar dos a la vez y con un máximo de 10 minutos. |
| 388 | Registra la tarea con el nombre `wifi-watchdog`. `-Force` sustituye la anterior. |
| 389 | Si todo ha ido bien, escribe `TASK_OK` como señal. |

### `ask_language`: elegir idioma

```python
392  def ask_language():
393      default = "2" if LANGUAGE == "es" else "1"
394      answer = input(f"Language / Idioma: 1 = English, 2 = Español [Enter / Intro = {default}]: ").strip()
395      return "es" if (answer or default) == "2" else "en"
```

| Línea | Qué hace |
|---|---|
| 392 | No recibe nada. Devuelve `en` o `es`. |
| 393 | Propone el idioma guardado: 2 si es español, 1 si no. |
| 394 | Pregunta en los dos idiomas a la vez, porque todavía no sabe cuál prefieres. |
| 395 | Si solo pulsas Intro, `answer` está vacío y `or` usa el valor propuesto. Con 2 devuelve español; con cualquier otra cosa, inglés. |

### `install`, primera parte: idioma, red y router

`sys.exit(...)` muestra un mensaje y termina el programa.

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

| Línea | Qué hace |
|---|---|
| 398 | No recibe nada. |
| 399 | `global` permite cambiar aquí tres variables que se crearon fuera de la función. |
| 400 | Pregunta el idioma. A partir de aquí, `msg` responde en el elegido. |
| 401-403 | Mira a qué redes estás conectado. Si no hay ninguna, avisa y termina. |
| 404 | Valor que se propone: la Wi-Fi ya configurada o, si no hay, la actual. |
| 405 | `input` pregunta y espera. Si solo pulsas Intro, usa el valor propuesto. |
| 406-407 | Si no estás conectado a esa Wi-Fi, avisa y termina. |
| 408 | Pregunta la dirección del router de la misma forma. |
| 409-410 | Si el router no responde a ninguno de 3 sondeos, lo indica… |
| 411-413 | …muestra la dirección IP y la puerta de enlace de cada conexión, para poder diagnosticarlo… |
| 414 | …y termina. |
| 415 | Obtiene la identidad del router. |
| 416-417 | Si no ha conseguido ni la MAC ni la firma web, termina. |

### `install`, segunda parte: contraseña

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

| Línea | Qué hace |
|---|---|
| 418 | Pide cerrar la página del router, porque puede impedir la conexión. |
| 419 | Pregunta el usuario. Si solo pulsas Intro, usa `admin`. |
| 420 | Pide la contraseña sin mostrarla. |
| 421 | Prueba uno a uno los cuatro tipos de cliente. |
| 422-424 | Intenta entrar y, si puede, muestra el modelo del router. |
| 425-426 | Cierra sesión y deja de probar (`break`). |
| 427-428 | Si falla, muestra el motivo, con 150 letras como mucho. |
| 429-430 | Si el router dice que la contraseña es incorrecta, termina, para no bloquearlo con más intentos. |
| 431 | Espera 2 segundos antes de probar el siguiente. |
| 432-433 | El `else` de un `for` se ejecuta si no hubo `break`: ninguno ha funcionado, así que avisa y termina. |
| 434 | Guarda el idioma, el nombre de la Wi-Fi y la dirección del router en `config.json`. |
| 435-436 | Junta cliente, usuario, contraseña e identidad, los cifra y los guarda en `credentials.bin`. |

### `install`, tercera parte: prueba y tarea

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

| Línea | Qué hace |
|---|---|
| 437 | Pregunta si quieres probar el reinicio. Solo reinicia si respondes que sí, en inglés o en español, en minúscula o mayúscula. |
| 438 | Apunta el intento, para que cuente en los límites. |
| 439-440 | Reinicia. Si falla, avisa y no crea la tarea. |
| 441 | Crea la tarea de Windows. |
| 442-443 | Si en la respuesta no está `TASK_OK`, muestra el error y termina. |
| 444 | Confirma que todo está listo e indica dónde está el registro. |

## 9. El arranque

Aunque está al final, es lo primero que decide qué hacer. Las líneas anteriores solo definen funciones; aquí se empieza a usarlas.

### Elegir qué hacer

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

| Línea | Qué hace |
|---|---|
| 447 | Se cumple cuando el archivo se ejecuta directamente. Es una fórmula habitual en Python. |
| 448 | Mira si se escribió una palabra detrás del nombre del programa, como `install`. |
| 449-450 | Con `install`, instala. |
| 451-452 | Si aún no se ha instalado, no sabe qué Wi-Fi vigilar: lo apunta en el registro y no sigue. |
| 453-454 | Con `status`, dice si estás en la Wi-Fi configurada… |
| 455 | …avisa de que está midiendo… |
| 456 | …mide… |
| 457 | …y muestra el veredicto y el motivo, unidos con `:`, y detrás los datos de casa. |
| 458-460 | Sin ninguna palabra, que es como lo llama la tarea de Windows, hace una comprobación normal. |
| 461-462 | Si ocurre un error inesperado, lo apunta en el registro. Sin ventana, es la única forma de enterarse. |

## Un ejemplo completo

Son las 18:00, estás en la Wi-Fi configurada y la conexión empieza a ir mal:

1. **18:00.** Windows ejecuta el archivo y `check` llama a `measure`. Se pierde el 30 % de los paquetes. `evaluate` dice «mal» y se apunta `(1/3)`.
2. **18:05.** Lee en `state.json` que ya había un fallo. Vuelve a ir mal: `(2/3)`.
3. **18:10.** Tercera mala: `(3/3)`. Como no hay reinicios recientes, guarda el intento y llama a `restart_router`.
4. **18:11.** El router deja de responder y se apunta «RESTART under way» (reinicio en marcha).
5. **18:15.** Han pasado menos de 10 minutos desde el intento, así que termina sin medir.
6. **18:20 o 18:25.** Vuelve a medir. Si va bien, apunta `GOOD` y el contador sigue en 0.

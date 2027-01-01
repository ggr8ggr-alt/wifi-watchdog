# wifi-watchdog: guía de uso

[English](../en/user-guide.md) · **Español**

Comprueba la conexión a Internet cuando el ordenador usa la Wi-Fi configurada y, si quieres, reinicia el router cuando está degradada.

## Qué routers sirven

| Router | Qué puede hacer |
|---|---|
| TP-Link o Mercusys de la [lista de la librería](https://pypi.org/project/tplinkrouterc6u/) | Vigilar y reiniciar |
| Cualquier otro | Solo vigilar y apuntar |

Está probado con un Mercusys 4G. Los demás modelos dependen de la librería y no se han podido probar aquí: haz la prueba de reinicio que ofrece el instalador.

## Instalación

Conéctate a la Wi-Fi que quieres vigilar y abre `install.cmd`. Primero eliges el idioma: 1 para inglés, 2 para español. Después te pregunta:

1. El nombre de la Wi-Fi.
2. Qué debe hacer: 1 para vigilar y reiniciar, 2 para solo vigilar.
3. La dirección del router. Si tienes un sistema Wi-Fi en malla aparte, pon la del router que da Internet, no la de la malla.
4. Si has elegido reiniciar, el usuario y la contraseña local del router. No sirve la cuenta de TP-Link o Mercusys. Algunos modelos usan `user` en lugar de `admin`.

Cuando propone un valor correcto, basta con pulsar Intro. Si el router no es de los modelos 4G habituales, prueba todos los que conoce la librería y puede tardar unos minutos. Son varios intentos de acceso, y algunos routers se bloquean un rato si la contraseña es incorrecta.

El idioma se aplica al instalador y a `status.cmd`. El registro se escribe siempre en inglés; más abajo se explica cada línea. Para cambiar de idioma, ejecuta otra vez `install.cmd`.

## Ventana

Abre `window.cmd`. Es opcional: la vigilancia sigue aunque la cierres.

![Ventana con datos de ejemplo](../images/window-es.png)

- **Estado:** cómo va la conexión según la última comprobación. «Sin comprobaciones recientes» indica que no hay ninguna en los últimos 15 minutos.
- **Red en uso:** si el ordenador estaba descargando algo, no se valoran la latencia ni la velocidad, y se enseñan las últimas que se midieron. No es un fallo.
- **Valores con hora,** como «Bajada (12:39)»: son anteriores a la última comprobación. La velocidad se mide cada 30 minutos, menos a menudo que el resto.
- **Gráficas:** velocidad y latencia de las últimas 24 horas. Pasa el ratón por encima para ver cada medida. Los huecos son ratos sin medir, y la línea discontinua, un reinicio.
- **Problemas y reinicios:** las líneas del registro que no son `GOOD`, en inglés, como en el archivo.
- **Comprobar ahora:** mide en el momento, sin reiniciar ni apuntarlo en el registro.
- **Reiniciar router:** pide confirmación y reinicia sin esperar a los 3 fallos. Cuenta para los límites de reinicio, y hay que esperar 10 minutos entre uno y otro. No aparece si elegiste solo vigilar.

Se actualiza sola cada 30 segundos.

## Dónde revisar los registros

Cada comprobación automática, reinicio y error se apunta en este archivo, que se abre con el Bloc de notas:

```
%LOCALAPPDATA%\wifi-watchdog\watchdog.log
```

Para abrirlo rápido, pulsa Windows + R, pega la ruta y pulsa Intro. Al llegar a 1 MB pasa a llamarse `watchdog.previous.log` y empieza uno nuevo; solo se conserva uno anterior.

También puedes abrir `status.cmd`: hace un test al momento (alrededor de un minuto) y muestra las últimas 20 líneas. Ese test no reinicia nada ni guarda su resultado. La ventana no se actualiza sola: ciérrala y vuelve a abrirla.

Para verlo en directo, abre PowerShell y pega este comando:

```powershell
Get-Content "$env:LOCALAPPDATA\wifi-watchdog\watchdog.log" -Wait -Tail 20 -Encoding UTF8
```

Para salir, pulsa Ctrl + C o cierra la ventana; la vigilancia sigue funcionando.

### Qué significa cada línea

| Texto | Significado |
|---|---|
| `GOOD` (bien) | Conexión dentro de los límites. «Network in use» (red en uso) indica que había una descarga en marcha y no se valoraron latencia ni velocidad. |
| `BAD (1/3)` (mal) | Sin Internet o por encima de algún límite. El número indica cuántas pruebas malas seguidas van; no aparece si solo se vigila. |
| `IGNORE` (ignorar) | El router apenas responde. El final de la línea ayuda a saber en qué tramo está el problema. No suma ni borra fallos. |
| `RESTART under way` (reinicio en marcha) | Se ha reiniciado el router y se ha comprobado que dejó de responder. |
| `NOT restarting` / `Not restarting` (no se reinicia) | No se reinició; la línea explica el motivo. |
| `WARNING` (aviso) | No se pudo medir la velocidad, o se cortó a medias. No cuenta como fallo de la conexión. |
| `ERROR` | Fallo del propio programa. «Not configured» (sin configurar) indica que falta ejecutar `install.cmd`. |

### Qué pasa dentro de casa

Detrás de `|`, cada comprobación apunta cómo va el camino entre el ordenador y el router. Solo informa: no influye en cuándo se reinicia.

```
2026-12-30 20:15:10  GOOD    loss 0%, latency 63 ms, download 19.4 Mbps  | Wi-Fi 5 GHz, gateway 3 ms, router 5 ms
```

| Texto | Significado |
|---|---|
| `Wi-Fi 5 GHz` | Banda de la Wi-Fi que usa el ordenador. No aparece si Windows no la muestra. |
| `gateway` | Primer router del camino, por ejemplo un sistema Wi-Fi en malla. Solo aparece si no es el mismo que el configurado. |
| `router` | El router configurado, el que se reinicia. |
| `no reply` | No respondió a ningún ping. |

Si va lento `gateway`, el problema está en la Wi-Fi de casa. Si `gateway` va bien y solo va lento `router`, está entre los dos o en el propio router. Si los dos van bien, está en Internet o en la línea.

Si el ordenador no está en la Wi-Fi configurada, o está apagado, suspendido o sin sesión iniciada, no se apunta nada.

## Cómo funciona

1. El Programador de tareas de Windows lo lanza cada 5 minutos, sin ventana. No hay que abrir nada al encender el ordenador.
2. Mide la pérdida de paquetes y la latencia. La velocidad se mide cada 30 minutos, o en cada prueba mientras haya fallos.
3. Con 3 pruebas malas seguidas (unos 10-15 minutos), reinicia el router. Si elegiste solo vigilar, no lo reinicia nunca.
4. Después espera 10 minutos antes de volver a medir.

El reinicio corta Internet unos minutos a todos los que usan el router.

## Límites y ajustes

Están al principio de `wifi_watchdog.py`.

| Ajuste | Valor | Qué controla |
|---|---|---|
| `MAX_PACKET_LOSS` | 15 % | Paquetes perdidos a partir de los que es «mal» |
| `MAX_LATENCY` | 300 ms | Tiempo de respuesta medio máximo |
| `MIN_SPEED` | 2 Mbps | Bajada mínima. Con 0 no se mide |
| `TEST_MB` | 100 MB | Datos máximos por medida, sumando todas las descargas |
| `TEST_SECONDS` | 30 s | Duración máxima de esa medida |
| `DOWNLOADS` | 4 | Descargas a la vez. Con más, la medida se acerca al máximo de la línea |
| `MINUTES_BETWEEN_SPEED_TESTS` | 30 | Cada cuánto se mide la velocidad |
| `FAILURES_BEFORE_RESTART` | 3 | Pruebas malas seguidas antes de reiniciar |
| `HOURS_BETWEEN_RESTARTS` | 2 | Espera mínima entre reinicios |
| `MAX_RESTARTS_PER_DAY` | 3 | Máximo en 24 horas; cuentan los intentos fallidos y la prueba del instalador |
| `MINUTES_BETWEEN_CHECKS` | 5 | Frecuencia. Si la cambias, ejecuta otra vez `install.cmd` |

**Consumo de datos:** con estos valores, las medidas de velocidad pueden gastar unos 5 GB al día en una línea rápida, y más mientras haya fallos seguidos. Si tu tarifa tiene límite, baja `TEST_MB`.

## Archivos de la carpeta

| Archivo | Para qué sirve |
|---|---|
| `install.cmd` | Instala, o repite la instalación. Úsalo si cambias la contraseña del router, el nombre de la Wi-Fi o el router, o si mueves la carpeta. |
| `status.cmd` | Test al momento y últimas comprobaciones. |
| `window.cmd` | Abre la ventana con el estado y las gráficas. |
| `uninstall.cmd` | Borra la tarea, la configuración, la contraseña guardada y los registros. Copia antes el registro si quieres conservarlo. |
| `wifi_watchdog.py` | El programa y sus ajustes. |
| `messages.py` | Los textos en inglés y español. |
| `window.py`, `log_reader.py` | La ventana y el lector del registro. |

La contraseña del router se guarda cifrada con tu usuario de Windows, junto a los registros. El idioma, el nombre de la Wi-Fi y la dirección del router están en `config.json`, en esa misma carpeta.

## Pausarlo

Útil antes de una videollamada importante. Abre el Programador de tareas, entra en «Biblioteca del Programador de tareas», haz clic derecho en `wifi-watchdog` y elige **Deshabilitar**. Para reactivarlo, **Habilitar**.

## Si algo no va bien

| Qué ves | Qué hacer |
|---|---|
| No aparecen líneas nuevas | Comprueba que estás en la Wi-Fi configurada y que la tarea `wifi-watchdog` está habilitada. Tras un reinicio, espera 15 minutos. |
| «Could not log in to the router» o «No he podido entrar en el router» | Si es al instalar, puede que el router no sea compatible: elige solo vigilar. Cierra la página del router si está abierta. Si has cambiado la contraseña, ejecuta `install.cmd`. |
| «Is not the router from the installation» (no es el router de la instalación) | Si has cambiado de router o se ha actualizado, ejecuta `install.cmd`. |
| Reinicia demasiado | Sube `MAX_LATENCY` o `FAILURES_BEFORE_RESTART`, o baja `MIN_SPEED`. |

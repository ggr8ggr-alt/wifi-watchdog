"""Texts shown by install.cmd and status.cmd, in English and Spanish.

The log is always written in English, so that it reads the same on every computer.
"""

MESSAGES = {
    "en": {
        "connect_first": "Connect to your Wi-Fi first and run install.cmd again.",
        "ask_wifi": "Wi-Fi to monitor [Enter = {default}]: ",
        "wrong_wifi": "You are not connected to {wifi}. Nothing was installed.",
        "ask_mode": "1 = monitor and restart the router (TP-Link or Mercusys)\n"
                    "2 = only monitor (any router)\n"
                    "Choose [Enter = {default}]: ",
        "ask_router": "Router address [Enter = {default}]: ",
        "no_router": "Cannot connect to http://{router}. Details to diagnose it:",
        "gateway": "Gateway",
        "check_address": "Nothing was installed. The router address is usually the gateway.",
        "no_identity": "The router answers, but it could not be identified. Nothing was installed.",
        "close_page": "Close the router's web page if you have it open.",
        "ask_user": "Router user name [Enter = admin]: ",
        "ask_password": "Router password (hidden while you type): ",
        "connected": "Connected to: {model}",
        "wrong_password": "Wrong password. Nothing was installed.",
        "trying_more": "Trying other TP-Link and Mercusys models. This can take a few minutes...",
        "no_login": "Could not log in to the router. Nothing was installed.\n"
                    "If it is not supported, run install.cmd again and choose 2 (only monitor).",
        "ask_restart": "Restart the router NOW to check that it works? "
                       "You will lose internet for a few minutes [y/N]: ",
        "test_failed": "The test failed: the automatic task was not created.",
        "task_failed": "Could not create the scheduled task:",
        "done": "Done. Checking every {minutes} minutes. Log: {log}",
        "on_network": "On the {wifi} network: yes",
        "off_network": "On the {wifi} network: no",
        "measuring": "Measuring (about a minute)...",
    },
    "es": {
        "connect_first": "Conéctate primero a tu Wi-Fi y vuelve a ejecutar install.cmd.",
        "ask_wifi": "Wi-Fi que quieres vigilar [Intro = {default}]: ",
        "wrong_wifi": "No estás conectado a {wifi}. No se ha instalado nada.",
        "ask_mode": "1 = vigilar y reiniciar el router (TP-Link o Mercusys)\n"
                    "2 = solo vigilar (cualquier router)\n"
                    "Elige [Intro = {default}]: ",
        "ask_router": "Dirección del router [Intro = {default}]: ",
        "no_router": "No puedo conectar con http://{router}. Datos para diagnosticarlo:",
        "gateway": "Puerta de enlace",
        "check_address": "No se ha instalado nada. La dirección del router suele ser la puerta de enlace.",
        "no_identity": "El router responde, pero no puedo identificarlo. No se ha instalado nada.",
        "close_page": "Cierra la página web del router si la tienes abierta.",
        "ask_user": "Usuario del router [Intro = admin]: ",
        "ask_password": "Contraseña del router (no se ve al escribir): ",
        "connected": "Conectado a: {model}",
        "wrong_password": "Contraseña incorrecta. No se ha instalado nada.",
        "trying_more": "Probando otros modelos de TP-Link y Mercusys. Puede tardar unos minutos...",
        "no_login": "No he podido entrar en el router. No se ha instalado nada.\n"
                    "Si no es compatible, ejecuta otra vez install.cmd y elige 2 (solo vigilar).",
        "ask_restart": "¿Reiniciar el router AHORA para comprobar que funciona? "
                       "Te quedas sin Internet unos minutos [s/N]: ",
        "test_failed": "La prueba ha fallado: no se ha creado la tarea automática.",
        "task_failed": "No se ha podido crear la tarea programada:",
        "done": "Listo. Comprobación cada {minutes} minutos. Registro: {log}",
        "on_network": "En la red {wifi}: sí",
        "off_network": "En la red {wifi}: no",
        "measuring": "Midiendo (alrededor de un minuto)...",
    },
}

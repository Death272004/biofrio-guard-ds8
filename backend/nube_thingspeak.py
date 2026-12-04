# ============================================================================
# BioFrio Guard - Integracion sencilla con la nube ThingSpeak (Channel + TalkBack)
# ============================================================================

import json
import time
import urllib.parse
import urllib.request

try:
    import requests
except ImportError:
    requests = None

import config

_ultimo_envio_ts = 0.0
_estado_nube = {
    "plataforma": "ThingSpeak",
    "configurada": False,
    "ultimo_envio": None,
    "ultimo_resultado": "Modo demo local (agrega THINGSPEAK_WRITE_API_KEY para subir a la nube)",
}


def _codigo_alerta(estado_sistema):
    estado = str(estado_sistema).upper()
    if "CRITICA" in estado:
        return 2
    if "ALERTA" in estado:
        return 1
    return 0


def obtener_estado_nube():
    _estado_nube["configurada"] = bool(config.THINGSPEAK_WRITE_API_KEY)
    return dict(_estado_nube)


def enviar_lectura_thingspeak(lectura):
    """
    Sube los 7 campos de telemetria a ThingSpeak respetando el limite de 15 s.
    Si no hay API Key configurada, informa modo demo local sin generar error.
    """
    global _ultimo_envio_ts

    if not config.THINGSPEAK_WRITE_API_KEY:
        _estado_nube["configurada"] = False
        _estado_nube["ultimo_resultado"] = "Modo demo local (sin API Key)"
        return False

    ahora = time.time()
    if ahora - _ultimo_envio_ts < config.THINGSPEAK_INTERVALO_S:
        return False

    datos = {
        "api_key": config.THINGSPEAK_WRITE_API_KEY,
        "field1": lectura.get("temperatura_c", 0),
        "field2": lectura.get("humedad_pct", 0),
        "field3": lectura.get("luz_pct", 0),
        "field4": lectura.get("respaldo_pct", 0),
        "field5": 1 if lectura.get("puerta_abierta") else 0,
        "field6": 1 if lectura.get("compresor_activo") else 0,
        "field7": _codigo_alerta(lectura.get("estado_sistema", "")),
    }

    url = "https://api.thingspeak.com/update.json"
    try:
        if requests is not None:
            resp = requests.post(url, data=datos, timeout=6)
            ok = resp.status_code == 200
            detalle = resp.text[:120]
        else:
            cuerpo = urllib.parse.urlencode(datos).encode("utf-8")
            req = urllib.request.Request(url, data=cuerpo, method="POST")
            with urllib.request.urlopen(req, timeout=6) as r:
                ok = r.status == 200
                detalle = r.read().decode("utf-8")[:120]

        _ultimo_envio_ts = ahora
        _estado_nube["configurada"] = True
        _estado_nube["ultimo_envio"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        _estado_nube["ultimo_resultado"] = "OK: " + detalle if ok else "Error HTTP"
        return ok
    except Exception as err:
        _estado_nube["ultimo_resultado"] = f"Sin conexion a ThingSpeak: {err}"
        return False


def consultar_comando_talkback():
    """
    Consulta ThingSpeak TalkBack para recibir comandos remotos desde la nube
    hacia el dispositivo Raspberry Pi Pico W.
    """
    if not config.THINGSPEAK_TALKBACK_ID or not config.THINGSPEAK_TALKBACK_API_KEY:
        return None

    url = (
        f"https://api.thingspeak.com/talkbacks/"
        f"{config.THINGSPEAK_TALKBACK_ID}/commands/execute.json"
    )
    datos = {"api_key": config.THINGSPEAK_TALKBACK_API_KEY}

    try:
        if requests is not None:
            resp = requests.post(url, data=datos, timeout=6)
            if resp.status_code != 200 or not resp.text.strip():
                return None
            cuerpo = resp.json()
        else:
            body = urllib.parse.urlencode(datos).encode("utf-8")
            req = urllib.request.Request(url, data=body, method="POST")
            with urllib.request.urlopen(req, timeout=6) as r:
                texto = r.read().decode("utf-8").strip()
                if not texto:
                    return None
                cuerpo = json.loads(texto)

        cmd = cuerpo.get("command_string", "").strip()
        return cmd if cmd else None
    except Exception:
        return None

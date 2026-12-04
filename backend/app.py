#!/usr/bin/env python3
# ============================================================================
# BioFrio Guard - Servidor principal del backend (100% datos reales MQTT)
# ============================================================================

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

# Asegurar que las importaciones funcionen desde cualquier directorio de ejecucion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import base_datos as db
import config
import estado_sistema
import nube_thingspeak as nube
from cliente_mqtt import PuenteMQTT

puente_mqtt = None


def _serializar_parametro(parametro):
    if isinstance(parametro, (dict, list)):
        return json.dumps(parametro, ensure_ascii=False)
    return "" if parametro is None else str(parametro)


def procesar_mensaje_entrante(topico, texto):
    """Enruta mensajes reales recibidos por MQTT desde Wokwi hacia SQLite y ThingSpeak."""
    try:
        datos = json.loads(texto)
    except Exception:
        return

    if topico == config.TOPICO_LECTURAS:
        db.guardar_lectura(datos)
        estado_sistema.sincronizar_desde_mqtt(datos, es_mqtt=True)
        nube.enviar_lectura_thingspeak(datos)
    elif topico == config.TOPICO_EVENTOS:
        db.guardar_evento(datos)
    elif topico == config.TOPICO_ACK:
        db.confirmar_comando(
            datos.get("comando", ""),
            ejecutado=bool(datos.get("ejecutado", True)),
        )


def despachar_comando(comando, parametro="", origen="panel_web"):
    """Valida, registra en SQLite y envia el comando real por MQTT al circuito."""
    cmd = str(comando).strip().upper()
    if cmd not in config.COMANDOS_VALIDOS:
        return False, f"Comando no valido: {cmd}", None

    ok_val, detalle = estado_sistema.validar_comando(cmd, parametro)
    if not ok_val:
        return False, detalle, None

    cmd_id = db.registrar_comando(
        cmd,
        parametro=_serializar_parametro(parametro),
        origen=origen,
    )

    enviado = False
    if puente_mqtt is not None:
        enviado = puente_mqtt.publicar_comando(cmd, parametro=parametro)

    if enviado:
        msg = f"{detalle} (ID {cmd_id}, esperando confirmacion del circuito)."
    else:
        msg = (
            f"Orden {cmd} registrada (ID {cmd_id}), pero el broker MQTT no esta conectado "
            "para llegar al circuito Wokwi."
        )
    return True, msg, cmd_id


def bucle_talkback_nube():
    """Revisa periodicamente si existen comandos nuevos en ThingSpeak TalkBack."""
    while True:
        cmd = nube.consultar_comando_talkback()
        if cmd:
            ok, msg, _ = despachar_comando(cmd, origen="thingspeak_talkback")
            print("[NUBE->DISPOSITIVO]", msg)
        time.sleep(15)


class ManejadorHTTP(BaseHTTPRequestHandler):
    """Servidor HTTP basico para el panel web y la API JSON."""

    def log_message(self, formato, *args):
        pass

    def _responder_json(self, estado_http, objeto):
        cuerpo = json.dumps(objeto, ensure_ascii=False).encode("utf-8")
        self.send_response(estado_http)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_json_cuerpo(self):
        largo = int(self.headers.get("Content-Length", "0"))
        if largo <= 0:
            return {}
        crudo = self.rfile.read(largo).decode("utf-8", errors="ignore")
        return json.loads(crudo) if crudo else {}

    def do_GET(self):
        parsed = urlparse(self.path)
        ruta = parsed.path
        params = parse_qs(parsed.query)
        limite = int(params.get("limite", ["30"])[0])

        if ruta == "/":
            with open(config.RUTA_PANEL_HTML, "rb") as f:
                html = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if ruta == "/api/estado":
            self._responder_json(
                200,
                {
                    "resumen": db.obtener_resumen(),
                    "interactivo": estado_sistema.obtener_vista_interactiva(),
                    "mqtt": puente_mqtt.estado() if puente_mqtt else {"conectado": False},
                    "nube": nube.obtener_estado_nube(),
                },
            )
            return

        if ruta == "/api/lecturas":
            self._responder_json(200, db.obtener_lecturas(limite=limite))
            return

        if ruta == "/api/eventos":
            self._responder_json(200, db.obtener_eventos(limite=limite))
            return

        if ruta == "/api/comandos":
            self._responder_json(200, db.obtener_comandos(limite=limite))
            return

        if ruta == "/descargar/wokwi.zip":
            ruta_zip = os.path.join(config.BASE_DIR, "entregables", "biofrio_wokwi_project.zip")
            with open(ruta_zip, "rb") as f:
                datos_zip = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="biofrio_wokwi_project.zip"')
            self.send_header("Content-Length", str(len(datos_zip)))
            self.end_headers()
            self.wfile.write(datos_zip)
            return

        if ruta == "/api/wokwi-diagram":
            ruta_diag = os.path.join(config.BASE_DIR, "wokwi", "diagram.json")
            with open(ruta_diag, "rb") as f:
                datos_diag = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(datos_diag)))
            self.end_headers()
            self.wfile.write(datos_diag)
            return

        if ruta == "/circuito.png":
            ruta_img = os.path.join(config.BASE_DIR, "docs", "capturas", "circuito_placa_madre.png")
            with open(ruta_img, "rb") as f:
                datos_img = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(datos_img)))
            self.end_headers()
            self.wfile.write(datos_img)
            return

        self._responder_json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        ruta = urlparse(self.path).path
        try:
            datos = self._leer_json_cuerpo()
        except Exception as err:
            self._responder_json(400, {"error": f"JSON invalido: {err}"})
            return

        if ruta == "/api/comando":
            ok, msg, cmd_id = despachar_comando(
                datos.get("comando", ""),
                datos.get("parametro", ""),
                datos.get("origen", "panel_web"),
            )
            self._responder_json(200 if ok else 400, {"ok": ok, "mensaje": msg, "id": cmd_id})
            return

        if ruta == "/api/umbrales":
            try:
                ok, msg = estado_sistema.actualizar_umbrales_locales(datos)
            except (TypeError, ValueError) as err:
                self._responder_json(400, {"ok": False, "mensaje": f"Umbrales invalidos: {err}"})
                return

            if not ok:
                self._responder_json(400, {"ok": False, "mensaje": msg})
                return

            cmd_id = db.registrar_comando(
                "AJUSTAR_UMBRALES",
                parametro=_serializar_parametro(estado_sistema.umbrales),
                origen="panel_web",
            )
            enviado = False
            if puente_mqtt is not None:
                enviado = puente_mqtt.publicar_comando("AJUSTAR_UMBRALES", parametro=estado_sistema.umbrales)

            self._responder_json(
                200,
                {
                    "ok": True,
                    "mensaje": msg if enviado else "Umbrales guardados; pendientes de conexion MQTT con el circuito.",
                    "id": cmd_id,
                    "umbrales": estado_sistema.umbrales,
                },
            )
            return

        if ruta == "/api/ingesta":
            tipo = datos.get("tipo", "lectura")
            contenido = datos.get("datos", datos)
            if tipo == "evento":
                eid = db.guardar_evento(contenido)
                self._responder_json(200, {"ok": True, "tipo": "evento", "id": eid})
            elif tipo == "ack":
                cid = db.confirmar_comando(
                    contenido.get("comando", ""),
                    ejecutado=bool(contenido.get("ejecutado", True)),
                )
                self._responder_json(200, {"ok": True, "tipo": "ack", "id": cid})
            else:
                lid = db.guardar_lectura(contenido)
                estado_sistema.sincronizar_desde_mqtt(contenido, es_mqtt=True)
                nube.enviar_lectura_thingspeak(contenido)
                self._responder_json(200, {"ok": True, "tipo": "lectura", "id": lid})
            return

        self._responder_json(404, {"error": "Ruta no encontrada"})


def _cargar_ultima_lectura_real():
    """Carga la ultima lectura real guardada en SQLite si existe, sin crear datos falsos."""
    resumen = db.obtener_resumen()
    ultima = resumen.get("ultima_lectura")
    if ultima is not None:
        estado_sistema.sincronizar_desde_mqtt(ultima, es_mqtt=False)


def crear_servidor(host=None, puerto=None, iniciar_mqtt=True):
    global puente_mqtt
    db.iniciar_bd()
    _cargar_ultima_lectura_real()
    puente_mqtt = PuenteMQTT(procesar_mensaje_entrante)
    if iniciar_mqtt:
        puente_mqtt.iniciar()
        hilo_nube = threading.Thread(target=bucle_talkback_nube, daemon=True)
        hilo_nube.start()
    return ThreadingHTTPServer((host or config.HOST_WEB, puerto or config.PUERTO_WEB), ManejadorHTTP)


def main():
    servidor = crear_servidor()
    print("=== BioFrio Guard Backend (Solo Datos Reales MQTT) ===")
    print(f"Panel web disponible en: http://localhost:{config.PUERTO_WEB}")
    print(f"Base de datos SQLite:    {config.RUTA_BD}")
    print(f"Broker MQTT:             {config.MQTT_BROKER}:{config.MQTT_PORT}")
    print("Esperando telemetria real desde el circuito Wokwi...")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nDeteniendo backend...")
    finally:
        if puente_mqtt:
            puente_mqtt.detener()
        servidor.server_close()


if __name__ == "__main__":
    main()

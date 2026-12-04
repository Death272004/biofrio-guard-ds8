# ============================================================================
# BioFrio Guard - Estado real sincronizado con el circuito Raspberry Pi Pico W
# Sin datos ficticios ni alertas simuladas: refleja solo telemetria real MQTT
# ============================================================================

import threading
import time

import config

_lock = threading.Lock()
_ultimo_paquete_mqtt_ts = 0.0
_datos_reales_recibidos = False
_ultima_marca_tiempo = None

umbrales = dict(config.UMBRALES_INICIALES)

sensores_actuales = {
    "dispositivo_id": None,
    "temperatura_c": None,
    "humedad_pct": None,
    "luz_pct": None,
    "respaldo_pct": None,
    "puerta_abierta": None,
}

controles = {
    "modo_automatico": True,
    "compresor_activo": None,
    "cerrojo_cerrado": None,
    "alarma_silenciada": False,
    "alarma_prueba": False,
    "nivel_alarma": "DESCONECTADO",
    "color_rgb": "APAGADO",
    "color_manual": None,
    "lcd_linea1": "Esperando Pico W",
    "lcd_linea2": "Inicia Wokwi...",
    "mensaje_lcd_fijo": None,
    "estado_sistema": "ESPERANDO_CIRCUITO",
}


def _actualizar_texto_lcd():
    fijo = controles["mensaje_lcd_fijo"]
    if fijo is not None:
        controles["lcd_linea1"] = fijo[0][:16]
        controles["lcd_linea2"] = fijo[1][:16]
        return
    if not _datos_reales_recibidos or sensores_actuales["temperatura_c"] is None:
        controles["lcd_linea1"] = "Esperando Pico W"
        controles["lcd_linea2"] = "Inicia Wokwi..."
        return
    comp = "ON" if controles["compresor_activo"] else "OFF"
    puerta = "ABRT" if sensores_actuales["puerta_abierta"] else "CERR"
    controles["lcd_linea1"] = (
        f"T:{sensores_actuales['temperatura_c']:.1f}C "
        f"H:{sensores_actuales['humedad_pct']:.0f}%"
    )[:16]
    controles["lcd_linea2"] = f"C:{comp} {puerta} {controles['estado_sistema'][:5]}"[:16]


def validar_comando(comando, parametro=None):
    """Valida el comando antes de enviarlo por MQTT al circuito real."""
    cmd = str(comando).strip().upper()
    with _lock:
        if cmd == "ACTIVAR_COMPRESOR":
            return True, "Orden de encender compresor enviada al circuito"
        if cmd == "APAGAR_COMPRESOR":
            return True, "Orden de apagar compresor enviada al circuito"
        if cmd == "BLOQUEAR_PUERTA":
            return True, "Orden de bloquear cerrojo enviada al circuito"
        if cmd == "ABRIR_PUERTA":
            return True, "Orden de abrir cerrojo enviada al circuito"
        if cmd == "SILENCIAR_ALARMA":
            return True, "Orden de silenciar alarma enviada al circuito"
        if cmd == "PROBAR_ALARMA":
            return True, "Orden de activar alarma en el circuito enviada"
        if cmd == "REACTIVAR_ALARMA":
            return True, "Orden de reactivar alarma enviada al circuito"
        if cmd == "COLOR_LED":
            color = str(parametro or "").strip().upper()
            if color not in ("VERDE", "AMARILLO", "ROJO", "AZUL"):
                return False, f"Color no valido: {color}"
            return True, f"Orden de LED RGB {color} enviada al circuito"
        if cmd == "MENSAJE_LCD":
            if isinstance(parametro, dict):
                l1 = str(parametro.get("linea1", ""))[:16]
                l2 = str(parametro.get("linea2", ""))[:16]
            else:
                partes = str(parametro or "").split("|", 1)
                l1 = partes[0][:16]
                l2 = partes[1][:16] if len(partes) > 1 else ""
            if l1 or l2:
                controles["mensaje_lcd_fijo"] = (l1, l2)
                return True, "Mensaje personalizado enviado a la LCD del circuito"
            controles["mensaje_lcd_fijo"] = None
            return True, "Orden de restaurar LCD enviada al circuito"
        if cmd == "FORZAR_LECTURA":
            return True, "Solicitud de lectura real inmediata enviada al circuito"
        if cmd == "MODO_AUTO":
            controles["mensaje_lcd_fijo"] = None
            controles["color_manual"] = None
            return True, "Orden de modo automatico enviada al circuito"
        if cmd == "AJUSTAR_UMBRALES" and isinstance(parametro, dict):
            return True, "Umbrales enviados al circuito"
        return False, f"Comando desconocido: {cmd}"


def actualizar_umbrales_locales(nuevos):
    """Valida y guarda los umbrales de referencia para enviar al circuito."""
    with _lock:
        t_min = float(nuevos.get("temp_min", umbrales["temp_min"]))
        t_max = float(nuevos.get("temp_max", umbrales["temp_max"]))
        if t_min >= t_max:
            return False, "La temperatura minima debe ser menor que la maxima"

        umbrales["temp_min"] = round(t_min, 1)
        umbrales["temp_max"] = round(t_max, 1)
        umbrales["hum_max"] = round(float(nuevos.get("hum_max", umbrales["hum_max"])), 1)
        umbrales["luz_max"] = round(float(nuevos.get("luz_max", umbrales["luz_max"])), 1)
        umbrales["ups_min"] = round(float(nuevos.get("ups_min", umbrales["ups_min"])), 1)
        return True, "Umbrales enviados al circuito por MQTT"


def sincronizar_desde_mqtt(lectura, es_mqtt=True):
    """Actualiza el estado del dashboard exclusivamente con telemetria real del circuito."""
    global _ultimo_paquete_mqtt_ts, _datos_reales_recibidos, _ultima_marca_tiempo
    with _lock:
        _datos_reales_recibidos = True
        if es_mqtt:
            _ultimo_paquete_mqtt_ts = time.time()
        _ultima_marca_tiempo = lectura.get("marca_tiempo_dispositivo") or lectura.get("recibido_en")

        sensores_actuales["dispositivo_id"] = lectura.get("dispositivo_id", "pico_biofrio_01")
        sensores_actuales["temperatura_c"] = float(lectura["temperatura_c"])
        sensores_actuales["humedad_pct"] = float(lectura["humedad_pct"])
        sensores_actuales["luz_pct"] = float(lectura["luz_pct"])
        sensores_actuales["respaldo_pct"] = float(lectura["respaldo_pct"])
        sensores_actuales["puerta_abierta"] = bool(lectura.get("puerta_abierta", False))

        controles["compresor_activo"] = bool(lectura.get("compresor_activo", False))
        controles["cerrojo_cerrado"] = bool(lectura.get("cerrojo_cerrado", True))
        if "modo_automatico" in lectura:
            controles["modo_automatico"] = bool(lectura["modo_automatico"])
        if "alarma_silenciada" in lectura:
            controles["alarma_silenciada"] = bool(lectura["alarma_silenciada"])
        if "alarma_prueba" in lectura:
            controles["alarma_prueba"] = bool(lectura["alarma_prueba"])

        est = str(lectura.get("estado_sistema", "OPTIMO_2_8C"))
        controles["estado_sistema"] = est
        if "CRITICA_FRIO" in est:
            controles["nivel_alarma"] = "CRITICA"
            controles["color_rgb"] = controles["color_manual"] or "AZUL"
        elif "CRITICA" in est or "PRUEBA" in est:
            controles["nivel_alarma"] = "CRITICA"
            controles["color_rgb"] = controles["color_manual"] or "ROJO"
        elif "ALERTA" in est:
            controles["nivel_alarma"] = "ADVERTENCIA"
            controles["color_rgb"] = controles["color_manual"] or "AMARILLO"
        else:
            controles["nivel_alarma"] = "NORMAL"
            controles["alarma_silenciada"] = False
            controles["alarma_prueba"] = False
            controles["color_rgb"] = controles["color_manual"] or "VERDE"

        _actualizar_texto_lcd()


def obtener_vista_interactiva():
    """Devuelve el estado real actual del circuito sin valores inventados."""
    with _lock:
        ahora = time.time()
        segundos = None if _ultimo_paquete_mqtt_ts <= 0 else round(ahora - _ultimo_paquete_mqtt_ts, 1)
        circuito_en_linea = _ultimo_paquete_mqtt_ts > 0 and (ahora - _ultimo_paquete_mqtt_ts) < 20.0
        return {
            "datos_reales_recibidos": _datos_reales_recibidos,
            "circuito_en_linea": circuito_en_linea,
            "ultima_marca_tiempo": _ultima_marca_tiempo,
            "segundos_desde_ultima": segundos,
            "umbrales": dict(umbrales),
            "sensores": dict(sensores_actuales),
            "controles": dict(controles),
        }

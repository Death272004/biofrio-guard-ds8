# ============================================================================
# BioFrio Guard - Almacenamiento local resiliente y marcas de tiempo atomicas
# ============================================================================

import time
import machine

try:
    import ujson as json
except ImportError:
    import json

try:
    import ntptime
except ImportError:
    ntptime = None

ARCHIVO_BITACORA = "bitacora_local.jsonl"
ARCHIVO_PENDIENTES = "cola_pendiente.jsonl"
MAX_LINEAS_BITACORA = 80
MAX_LINEAS_PENDIENTES = 60

# Epoch base de respaldo (2026-01-01T00:00:00Z en segundos Unix aproximados)
# Se ajusta automaticamente al sincronizar NTP cuando hay Wi-Fi.
EPOCH_BASE_RESPALDO = 1767225600
_secuencia_atomica = 0
_ntp_sincronizado = False


def sincronizar_reloj_ntp():
    """Intenta ajustar el reloj interno RTC via NTP cuando hay conexion."""
    global _ntp_sincronizado
    if ntptime is None:
        return False
    try:
        ntptime.host = "pool.ntp.org"
        ntptime.settime()
        _ntp_sincronizado = True
        return True
    except Exception:
        return False


def marca_tiempo_atomica():
    """
    Captura de forma atomica (deshabilitando interrupciones brevemente) el
    tiempo actual, los milisegundos transcurridos y un contador secuencial.
    """
    global _secuencia_atomica
    estado_irq = machine.disable_irq()
    try:
        _secuencia_atomica += 1
        seq = _secuencia_atomica
        ms = time.ticks_ms()
        ahora_seg = time.time()
    finally:
        machine.enable_irq(estado_irq)

    # Si el RTC no ha sido sincronizado y marca anos bajos (ej. 1970 o 2000),
    # sumamos un desplazamiento fijo para mantener marcas coherentes.
    if ahora_seg < 1700000000:
        ahora_seg = EPOCH_BASE_RESPALDO + (ms // 1000)

    t = time.localtime(ahora_seg)
    ms_parte = ms % 1000
    iso = "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}.{:03d}Z".format(
        t[0], t[1], t[2], t[3], t[4], t[5], ms_parte
    )
    return {
        "iso": iso,
        "epoch_s": ahora_seg,
        "ticks_ms": ms,
        "seq": seq,
        "ntp": _ntp_sincronizado,
    }


def _leer_lineas(ruta):
    try:
        with open(ruta, "r") as f:
            return [linea.strip() for linea in f if linea.strip()]
    except OSError:
        return []


def _escribir_lineas(ruta, lineas):
    try:
        with open(ruta, "w") as f:
            for linea in lineas:
                f.write(linea + "\n")
        return True
    except OSError:
        return False


def _agregar_linea_acotada(ruta, registro, max_lineas):
    lineas = _leer_lineas(ruta)
    lineas.append(json.dumps(registro))
    if len(lineas) > max_lineas:
        lineas = lineas[-max_lineas:]
    return _escribir_lineas(ruta, lineas)


def guardar_en_bitacora(tipo, datos):
    """Registra todo evento o lectura en la memoria flash local del Pico W."""
    registro = {
        "tipo": tipo,
        "datos": datos,
    }
    return _agregar_linea_acotada(ARCHIVO_BITACORA, registro, MAX_LINEAS_BITACORA)


def encolar_pendiente(topico, datos):
    """Guarda un mensaje que no pudo enviarse por falta de red o MQTT."""
    item = {
        "topico": topico,
        "datos": datos,
    }
    return _agregar_linea_acotada(ARCHIVO_PENDIENTES, item, MAX_LINEAS_PENDIENTES)


def obtener_pendientes():
    """Devuelve la lista de mensajes en espera de envio."""
    lineas = _leer_lineas(ARCHIVO_PENDIENTES)
    pendientes = []
    for linea in lineas:
        try:
            pendientes.append(json.loads(linea))
        except Exception:
            pass
    return pendientes


def limpiar_pendientes_hasta(cantidad_enviada):
    """Elimina del archivo local los mensajes que ya se enviaron con exito."""
    if cantidad_enviada <= 0:
        return
    lineas = _leer_lineas(ARCHIVO_PENDIENTES)
    restantes = lineas[cantidad_enviada:]
    _escribir_lineas(ARCHIVO_PENDIENTES, restantes)

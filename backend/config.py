# ============================================================================
# BioFrio Guard - Configuracion basica del backend
# ============================================================================

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_BD = os.path.join(BASE_DIR, "backend", "biofrio.db")
RUTA_SCHEMA_SQL = os.path.join(BASE_DIR, "sql", "01_crear_tablas.sql")
RUTA_PANEL_HTML = os.path.join(BASE_DIR, "backend", "panel.html")


def _cargar_archivo_env():
    """Carga variables locales desde backend/.env o .env sin dependencias externas."""
    for ruta in (
        os.path.join(BASE_DIR, "backend", ".env"),
        os.path.join(BASE_DIR, ".env"),
    ):
        if not os.path.exists(ruta):
            continue
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                clave, valor = linea.split("=", 1)
                clave = clave.strip()
                valor = valor.strip().strip('"').strip("'")
                if clave and clave not in os.environ:
                    os.environ[clave] = valor


_cargar_archivo_env()

# Servidor web local del panel y API
HOST_WEB = os.getenv("BIOFRIO_HOST", "0.0.0.0")
PUERTO_WEB = int(os.getenv("BIOFRIO_PORT", "8000"))

# Broker MQTT (debe coincidir con wokwi/config_dispositivo.py)
MQTT_HABILITADO = os.getenv("BIOFRIO_MQTT", "1") != "0"
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_PREFIX = os.getenv("MQTT_PREFIX", "utp/ds8/biofrio")

TOPICO_LECTURAS = MQTT_PREFIX + "/lecturas"
TOPICO_EVENTOS = MQTT_PREFIX + "/eventos"
TOPICO_COMANDOS = MQTT_PREFIX + "/comandos"
TOPICO_ACK = MQTT_PREFIX + "/ack"

# Plataforma en la nube: ThingSpeak (opcional; si queda vacio funciona en modo demo local)
THINGSPEAK_CHANNEL_ID = os.getenv("THINGSPEAK_CHANNEL_ID", "")
THINGSPEAK_WRITE_API_KEY = os.getenv("THINGSPEAK_WRITE_API_KEY", "")
THINGSPEAK_READ_API_KEY = os.getenv("THINGSPEAK_READ_API_KEY", "")
THINGSPEAK_TALKBACK_ID = os.getenv("THINGSPEAK_TALKBACK_ID", "")
THINGSPEAK_TALKBACK_API_KEY = os.getenv("THINGSPEAK_TALKBACK_API_KEY", "")
THINGSPEAK_INTERVALO_S = 16  # Limite gratuito de ThingSpeak: 1 envio cada 15s

# Umbrales iniciales de cadena de frio farmaceutica
UMBRALES_INICIALES = {
    "temp_min": 2.0,
    "temp_max": 8.0,
    "hum_max": 75.0,
    "luz_max": 65.0,
    "ups_min": 25.0,
}

# Comandos validos que acepta la Raspberry Pi Pico W y el panel interactivo
COMANDOS_VALIDOS = (
    "ACTIVAR_COMPRESOR",
    "APAGAR_COMPRESOR",
    "BLOQUEAR_PUERTA",
    "ABRIR_PUERTA",
    "SILENCIAR_ALARMA",
    "PROBAR_ALARMA",
    "REACTIVAR_ALARMA",
    "FORZAR_LECTURA",
    "AJUSTAR_UMBRALES",
    "COLOR_LED",
    "MENSAJE_LCD",
    "MODO_AUTO",
)

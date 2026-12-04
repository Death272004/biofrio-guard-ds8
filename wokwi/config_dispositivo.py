# ============================================================================
# BioFrio Guard - Configuracion del dispositivo Raspberry Pi Pico W
# ============================================================================

DISPOSITIVO_ID = "pico_biofrio_01"

# Pines GPIO de sensores
PIN_DHT = 6        # GP6: Sensor digital de temperatura y humedad DHT22
PIN_PIR_IRQ = 10   # GP10: Sensor de movimiento/apertura de puerta con interrupcion
PIN_LDR_ADC = 26   # GP26 (ADC0): Sensor de luz interna de la camara
PIN_POT_ADC = 27   # GP27 (ADC1): Nivel de bateria de respaldo (UPS simulado)

# Pines GPIO de actuadores
PIN_RGB_B = 16     # GP16: Canal azul del LED RGB
PIN_RGB_G = 17     # GP17: Canal verde del LED RGB
PIN_RGB_R = 18     # GP18: Canal rojo del LED RGB
PIN_BUZZER = 21    # GP21: Buzzer piezoelectrico PWM
PIN_SERVO = 15     # GP15: Servomotor de cerrojo/compuerta termica PWM
PIN_RELAY = 12     # GP12: Modulo rele del compresor de frio
PIN_I2C_SCL = 2    # GP2: Reloj I2C para pantalla LCD 16x2
PIN_I2C_SDA = 3    # GP3: Datos I2C para pantalla LCD 16x2

I2C_DIRECCION_LCD = 0x27
I2C_FRECUENCIA = 400000

# Umbrales de la cadena de frio farmaceutica (vacunas/biologicos: 2 C a 8 C)
TEMP_MIN_SEGURA = 2.0
TEMP_MAX_SEGURA = 8.0
TEMP_ENCENDER_COMPRESOR = 6.5
TEMP_APAGAR_COMPRESOR = 4.0
HUMEDAD_MAX_SEGURA = 75.0
LUZ_ALERTA_PCT = 65.0
RESPALDO_MIN_PCT = 25.0

# Temporizadores del sistema orientado a eventos (en milisegundos / segundos)
INTERVALO_IRQ_MS = 100
INTERVALO_SENSORES_S = 2
INTERVALO_LCD_S = 1
INTERVALO_MQTT_S = 4

# Red Wi-Fi simulada en Wokwi y configuracion del broker MQTT
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_PREFIX = "utp/ds8/biofrio"
TOPICO_LECTURAS = MQTT_PREFIX + "/lecturas"
TOPICO_EVENTOS = MQTT_PREFIX + "/eventos"
TOPICO_COMANDOS = MQTT_PREFIX + "/comandos"
TOPICO_ACK = MQTT_PREFIX + "/ack"

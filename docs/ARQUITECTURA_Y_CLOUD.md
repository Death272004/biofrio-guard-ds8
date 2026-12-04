# Arquitectura IoT, Flujo de Datos y Configuración Cloud (BioFrío Guard)

Este documento complementa a [DOCUMENTACION_PROYECTO.md](file:///home/richard/Documents/Ds8/DOCUMENTACION_PROYECTO.md) con los detalles técnicos de arquitectura, flujo de datos y configuración de la plataforma en la nube requeridos en la Sección 4 del proyecto final.

---

## 1. Arquitectura IoT en Capas

![Diagrama de Arquitectura IoT](file:///home/richard/Documents/Ds8/docs/diagrama_arquitectura.png)

1. **Capa de Percepción y Actuación (Wokwi — `wokwi/diagram.json`)**:
   - **Microcontrolador**: `board-pi-pico-w` (Raspberry Pi Pico W con MicroPython y Wi-Fi `Wokwi-GUEST`).
   - **4 Sensores**:
     - `wokwi-dht22` (`GP6`): Temperatura (°C) y Humedad relativa (%).
     - `wokwi-pir-motion-sensor` (`GP10`): Detección de apertura/acceso mediante interrupción de hardware (`Pin.IRQ_RISING | Pin.IRQ_FALLING`).
     - `wokwi-photoresistor-sensor` (`GP26 / ADC0`): Nivel de iluminación interna (%).
     - `wokwi-potentiometer` (`GP27 / ADC1`): Simulación de batería de respaldo UPS (%).
   - **5 Actuadores**:
     - `wokwi-lcd1602` I2C (`GP2 SCL`, `GP3 SDA`, dirección `0x27`): Visualización local en vivo.
     - `wokwi-rgb-led` (`GP18 R`, `GP17 G`, `GP16 B` + banco de 3 resistencias `220 Ω`): Semáforo de estado.
     - `wokwi-buzzer` (`GP21 PWM`): Alarma acústica modulada por nivel de alerta.
     - `wokwi-relay-module` (`GP12`): Control del compresor de refrigeración.
     - `wokwi-servo` (`GP15 PWM`): Control del cerrojo / compuerta térmica.
2. **Capa de Control Local y Resiliencia (`wokwi/*.py`)**:
   - Programación modular orientada a eventos (`uasyncio` + `Pin.irq`).
   - Marcas de tiempo atómicas (`machine.disable_irq` / `machine.enable_irq`) sincronizadas vía NTP.
   - Almacenamiento local resiliente en flash (`bitacora_local.jsonl` y `cola_pendiente.jsonl`) con reenvío automático al recuperar conectividad.
3. **Capa de Mensajería (MQTT)**:
   - Broker público **HiveMQ** (`broker.hivemq.com:1883`).
   - Tópicos:
     - `utp/ds8/biofrio/lecturas` (Telemetría JSON cada 4 s).
     - `utp/ds8/biofrio/eventos` (Alertas térmicas e interrupciones PIR).
     - `utp/ds8/biofrio/comandos` (Órdenes bidireccionales hacia la Pico W).
     - `utp/ds8/biofrio/ack` (Confirmación de ejecución desde la Pico W).
4. **Capa de Backend y Persistencia (`backend/` + `sql/`)**:
   - Backend ligero en Python (`app.py`, `base_datos.py`, `cliente_mqtt.py`, `nube_thingspeak.py`, `panel.html`).
   - Base de datos local **SQLite** (`backend/biofrio.db`) creada desde [01_crear_tablas.sql](file:///home/richard/Documents/Ds8/sql/01_crear_tablas.sql) con 3 tablas: `lecturas_sensores`, `eventos_sistema` y `comandos_ejecutados`.
   - Consultas históricas documentadas en [02_consultas_historicas.sql](file:///home/richard/Documents/Ds8/sql/02_consultas_historicas.sql).
5. **Capa Cloud y Visualización (ThingSpeak + Panel Web Local)**:
   - **ThingSpeak Channel** para gráficas en tiempo real en la nube (`Fields 1–7`).
   - **ThingSpeak TalkBack** para recepción de comandos desde la nube hacia el dispositivo.
   - **Panel Web Local** (`http://localhost:8000`) para monitoreo instantáneo y despacho de comandos.

---

## 2. Diagrama de Flujo de Datos Bidireccional

![Diagrama de Flujo de Datos](file:///home/richard/Documents/Ds8/docs/diagrama_flujo_datos.png)

- **Flujo ascendente (Sensores → Nube)**: Captura de sensores / interrupción PIR → evaluación autónoma local → sellado con marca de tiempo atómica y guardado en flash → publicación MQTT → almacenamiento en SQLite (`biofrio.db`) → sincronización HTTP con ThingSpeak (`api.thingspeak.com/update.json`).
- **Flujo descendente (Nube / Panel → Dispositivo)**: Botón en Panel Web o comando agregado en ThingSpeak TalkBack → validación en `backend/app.py` → registro en `comandos_ejecutados` (`ENVIADO`) → publicación en `utp/ds8/biofrio/comandos` → ejecución inmediata en la Pico W → publicación de confirmación en `utp/ds8/biofrio/ack` → actualización en SQLite (`CONFIRMADO`).

---

## 3. Configuración Paso a Paso de la Plataforma Cloud (ThingSpeak)

### Paso 1: Crear el Canal de Visualización en Tiempo Real
1. Inicia sesión en [https://thingspeak.com](https://thingspeak.com) (cuenta gratuita de MathWorks).
2. Ve a **Channels → My Channels → New Channel** y configura:
   - **Name**: `BioFrio Guard - Cadena de Frio UTP`
   - **Field 1**: `Temperatura (C)`
   - **Field 2**: `Humedad (%)`
   - **Field 3**: `Luz Interna (%)`
   - **Field 4**: `Bateria Respaldo UPS (%)`
   - **Field 5**: `Puerta Abierta (0/1)`
   - **Field 6**: `Compresor Activo (0/1)`
   - **Field 7**: `Nivel Alerta (0=OK, 1=Alerta, 2=Critica)`
3. Guarda el canal y copia tu **Channel ID**, **Write API Key** y **Read API Key** desde la pestaña **API Keys**.

### Paso 2: Crear el Módulo TalkBack (Comandos Nube → Dispositivo)
1. En ThingSpeak ve a **Apps → TalkBack → New TalkBack**.
2. Ponle nombre `BioFrio Comandos` y guarda.
3. Copia el **TalkBack ID** y la **TalkBack API Key**.
4. Para enviar una orden desde la nube hacia la Raspberry Pi Pico W, haz clic en **Add New Command** y escribe cualquiera de estos comandos soportados:
   - `ACTIVAR_COMPRESOR`
   - `APAGAR_COMPRESOR`
   - `BLOQUEAR_PUERTA`
   - `ABRIR_PUERTA`
   - `SILENCIAR_ALARMA`
   - `MODO_AUTO`

### Paso 3: Conectar tus Llaves al Backend
Antes de arrancar el backend, exporta tus credenciales en la terminal (o escríbelas en [config.py](file:///home/richard/Documents/Ds8/backend/config.py)):

```bash
export THINGSPEAK_CHANNEL_ID="TU_CHANNEL_ID"
export THINGSPEAK_WRITE_API_KEY="TU_WRITE_API_KEY"
export THINGSPEAK_READ_API_KEY="TU_READ_API_KEY"
export THINGSPEAK_TALKBACK_ID="TU_TALKBACK_ID"
export THINGSPEAK_TALKBACK_API_KEY="TU_TALKBACK_API_KEY"
python3 backend/app.py
```

*(Si no configuras llaves todavía, el backend funciona automáticamente en modo demostración local guardando todo en SQLite y mostrando el panel en `http://localhost:8000` sin errores.)*

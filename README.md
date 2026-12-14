# BioFrío Guard — Sistema IoT de Cadena de Frío Farmacéutica

**Proyecto Final — Desarrollo de Software VIII (UTP)**  
**Escenario seleccionado:** 4. Cadena de Frío Farmacéutica y Registro de Biológicos.

Sistema ciberfísico integrador basado en **Raspberry Pi Pico W (MicroPython en Wokwi)**, **4 sensores** (`DHT22`, `PIR` con interrupción IRQ, `LDR` y potenciómetro `UPS`), **5 actuadores** (`LCD 16x2 I2C`, `LED RGB`, `Buzzer PWM`, `Relé` de compresor y `Servomotor` de cerrojo), circuito con enrutamiento ortogonal tipo placa madre (**0 cruces y 0 cables sobre piezas**), almacenamiento local resiliente con marcas de tiempo atómicas, mensajería **MQTT (`broker.hivemq.com:1883`)**, backend sencillo en Python con **SQLite**, dashboard web con barra de menú en 4 pantallas y sincronización bidireccional con **ThingSpeak (Channel + TalkBack)**.

- **Circuito guardado en Wokwi (listo para dar Play):** https://wokwi.com/projects/482783232686248961
- **Repositorio GitHub:** https://github.com/Death272004/biofrio-guard-ds8

---

## Integrantes y Aportes en el Desarrollo

*(Completa los nombres del grupo antes de entregar en Teams; también se incluye la misma tabla en `requirements.txt`.)*

| Integrante | Cédula / Usuario | Aporte Principal |
| :--- | :--- | :--- |
| [Nombre Integrante 1] | [Cédula] | Diseño del circuito tipo placa madre en Wokwi y firmware MicroPython |
| [Nombre Integrante 2] | [Cédula] | Backend Python, base de datos SQLite y scripts SQL históricos |
| [Nombre Integrante 3] | [Cédula] | Integración MQTT/ThingSpeak, pruebas, documentación y sustentación |

---

## Estructura del Proyecto

- [entregables/Documentacion_Tecnica_BioFrio_Guard.pdf](entregables/Documentacion_Tecnica_BioFrio_Guard.pdf) — Documento PDF técnico completo: librerías usadas, archivos del proyecto y explicación pieza por pieza del circuito.
- [DOCUMENTACION_PROYECTO.md](DOCUMENTACION_PROYECTO.md) — Documentación ordenada, casual y sin tecnicismos + guía para la sustentación oral.
- [docs/ARQUITECTURA_Y_CLOUD.md](docs/ARQUITECTURA_Y_CLOUD.md) — Arquitectura IoT, diagrama de flujo de datos y configuración paso a paso de ThingSpeak y HiveMQ.
- `wokwi/` — Firmware MicroPython y plano del circuito (`diagram.json`, `main.py`, `config_dispositivo.py`, `sensores.py`, `actuadores.py`, `lcd_i2c.py`, `almacenamiento_local.py`, `mqtt_simple.py`).
- `backend/` — Backend en Python y dashboard web (`app.py`, `config.py`, `base_datos.py`, `estado_sistema.py`, `cliente_mqtt.py`, `nube_thingspeak.py`, `panel.html`). Muestra únicamente telemetría recibida por MQTT desde Wokwi (sin datos ficticios) y permite controlar alarmas, actuadores, LCD y umbrales directamente en la Pico W.
- `sql/` — Creación de tablas ([sql/01_crear_tablas.sql](sql/01_crear_tablas.sql)) y consultas históricas ([sql/02_consultas_historicas.sql](sql/02_consultas_historicas.sql)).
- `docs/capturas/` — Capturas del circuito tipo placa madre ([circuito_placa_madre.png](docs/capturas/circuito_placa_madre.png)), simulación en Wokwi ([captura_wokwi_simulacion.png](docs/capturas/captura_wokwi_simulacion.png)) y dashboard ([captura_dashboard_interactivo.png](docs/capturas/captura_dashboard_interactivo.png)).
- `entregables/` — Paquete ZIP para Wokwi ([biofrio_wokwi_project.zip](entregables/biofrio_wokwi_project.zip)) y PDF técnico ([Documentacion_Tecnica_BioFrio_Guard.pdf](entregables/Documentacion_Tecnica_BioFrio_Guard.pdf)).
- `tools/` — Verificador geométrico del circuito ([verificar_circuito.py](tools/verificar_circuito.py)), generador de diagramas ([generar_diagramas_docs.py](tools/generar_diagramas_docs.py)), generador del PDF técnico ([generar_pdf_documentacion.py](tools/generar_pdf_documentacion.py)) y fuente del lanzador nativo ([launcher.c](tools/launcher.c)).
- **Ejecutables todo-en-uno (instancia única):**
  - **Windows:** [iniciar_windows.bat](iniciar_windows.bat) y [detener_windows.bat](detener_windows.bat).
  - **Linux:** [BioFrio_Guard](BioFrio_Guard) (binario nativo), [BioFrio_Guard.desktop](BioFrio_Guard.desktop), [iniciar_biofrio.sh](iniciar_biofrio.sh) y [detener_biofrio.sh](detener_biofrio.sh).
  - **Multiplataforma:** [iniciar_todo.py](iniciar_todo.py).

---

## Cómo Iniciar el Proyecto en Windows

### 1. Requisitos previos en Windows
- Tener instalado **Python 3.10 o superior** desde [python.org/downloads](https://www.python.org/downloads/).
- Durante la instalación de Python, marcar la casilla **"Add python.exe to PATH"**.
- *(Opcional)* Instalar dependencias extra (el backend también funciona con la librería estándar de Python):
  ```powershell
  pip install -r requirements.txt
  ```

### 2. Descargar o clonar el repositorio
```powershell
git clone https://github.com/Death272004/biofrio-guard-ds8.git
cd biofrio-guard-ds8
```
*(También puedes descargar el repositorio como `.zip` desde GitHub y descomprimirlo.)*

### 3. Iniciar todo con un doble clic (Recomendado)
1. Haz doble clic en **`iniciar_windows.bat`** (o ejecútalo desde PowerShell/CMD: `.\iniciar_windows.bat`).
2. El iniciador detecta automáticamente `py` o `python`, cierra cualquier instancia previa abierta para evitar procesos duplicados, verifica SQLite y el paquete ZIP de Wokwi, inicia el backend local en `http://localhost:8000` y abre automáticamente en tu navegador:
   - El **Dashboard IoT** (`http://localhost:8000`) con sus 4 pantallas (**Resumen**, **Control y Alarmas**, **Historial** y **Circuito Wokwi**).
   - El **circuito guardado en Wokwi** (`https://wokwi.com/projects/482783232686248961`).
3. En la pestaña de Wokwi, presiona el botón verde **Play (Start Simulation)**. En pocos segundos el dashboard pasará automáticamente a **Conectado** y comenzará a recibir las mediciones y permitir el control bidireccional.

### 4. Detener el servidor en Windows
- Haz doble clic en **`detener_windows.bat`** (o ejecuta `python iniciar_todo.py --solo-detener` en PowerShell/CMD).

### 5. Inicio manual en Windows (PowerShell / CMD)
Si prefieres arrancar el servidor manualmente en primer plano:
```powershell
python backend\app.py
```
Luego abre `http://localhost:8000` y [Wokwi — BioFrío Guard](https://wokwi.com/projects/482783232686248961) en tu navegador. Para detenerlo, presiona `Ctrl + C`.

---

## Cómo Iniciar el Proyecto en Linux

### Opción recomendada (todo-en-uno)
```bash
./BioFrio_Guard
# o bien: ./iniciar_biofrio.sh
```
Cierra cualquier ejecución previa abierta, verifica la base de datos SQLite y el `.zip` de Wokwi, inicia una única instancia limpia del backend y abre `http://localhost:8000` junto con tu circuito guardado en Wokwi.

Para detener el servidor en segundo plano:
```bash
./detener_biofrio.sh
```

### Opción manual por pasos
1. **(Opcional) Instalar dependencias:** `pip install -r requirements.txt`
2. **Iniciar el Backend y Dashboard:** `python3 backend/app.py` y abrir `http://localhost:8000`.
3. **Probar el circuito en Wokwi:** Abre [Wokwi — BioFrío Guard](https://wokwi.com/projects/482783232686248961) y presiona **Start Simulation**.
4. **Verificar geométricamente el circuito:** `python3 tools/verificar_circuito.py`

---

## Nota sobre Conexión MQTT

El sistema se conecta automáticamente al broker público `broker.hivemq.com` por el puerto **`1883`**. Si tu red Wi-Fi (por ejemplo, una red institucional o universitaria) bloquea el puerto `1883`, el indicador mostrará `MQTT: Reconectando`; en ese caso basta con usar un Wi-Fi doméstico o el hotspot del celular para que la conexión se establezca automáticamente.

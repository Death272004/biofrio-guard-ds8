# BioFrío Guard — Sistema IoT de Cadena de Frío Farmacéutica

**Proyecto Final — Desarrollo de Software VIII (UTP)**  
**Escenario seleccionado:** 4. Cadena de Frío Farmacéutica y Registro de Biológicos.

Sistema ciberfísico integrador basado en **Raspberry Pi Pico W (MicroPython en Wokwi)**, **4 sensores**, **5 actuadores**, circuito con enrutamiento ortogonal tipo placa madre (0 cruces y 0 cables sobre piezas), programación modular orientada a eventos (interrupción de hardware PIR + temporizadores asíncronos), almacenamiento local resiliente con marcas de tiempo atómicas, mensajería **MQTT (HiveMQ)**, backend sencillo en Python con **SQLite**, panel web en tiempo real y sincronización bidireccional con **ThingSpeak (Channel + TalkBack)**.

---

## Integrantes y Aportes en el Desarrollo

*(Completa los nombres del grupo antes de subir a GitHub y Teams; también se incluye la misma tabla en `requirements.txt` como solicita la guía.)*

| Integrante | Cédula / Usuario | Aporte Principal |
| :--- | :--- | :--- |
| [Nombre Integrante 1] | [Cédula] | Diseño del circuito tipo placa madre en Wokwi y firmware MicroPython |
| [Nombre Integrante 2] | [Cédula] | Backend Python, base de datos SQLite y scripts SQL históricos |
| [Nombre Integrante 3] | [Cédula] | Integración MQTT/ThingSpeak, pruebas, documentación y sustentación |

---

## Estructura del Proyecto

- [DOCUMENTACION_PROYECTO.md](file:///home/richard/Documents/Ds8/DOCUMENTACION_PROYECTO.md) — Documentación ordenada, casual y sin tecnicismos sobre cómo se creó el proyecto + guía para la sustentación oral.
- [docs/ARQUITECTURA_Y_CLOUD.md](file:///home/richard/Documents/Ds8/docs/ARQUITECTURA_Y_CLOUD.md) — Arquitectura IoT, diagrama de flujo de datos y configuración paso a paso de ThingSpeak y HiveMQ.
- `wokwi/` — Proyecto completo de Raspberry Pi Pico W en MicroPython (`diagram.json`, `main.py`, `config_dispositivo.py`, `sensores.py`, `actuadores.py`, `lcd_i2c.py`, `almacenamiento_local.py`, `mqtt_simple.py`).
- `backend/` — Backend con estructura lógica básica (`app.py`, `config.py`, `base_datos.py`, `estado_sistema.py`, `cliente_mqtt.py`, `nube_thingspeak.py`, `panel.html`). **100% datos reales**: no genera lecturas ni alertas ficticias; refleja únicamente telemetría real recibida por MQTT desde Wokwi y envía órdenes bidireccionales al circuito.
- `sql/` — Scripts de creación de tablas ([01_crear_tablas.sql](file:///home/richard/Documents/Ds8/sql/01_crear_tablas.sql)) y consultas históricas ([02_consultas_historicas.sql](file:///home/richard/Documents/Ds8/sql/02_consultas_historicas.sql)).
- `docs/capturas/` — Capturas del circuito estilo placa madre ([circuito_placa_madre.png](file:///home/richard/Documents/Ds8/docs/capturas/circuito_placa_madre.png)), simulación en vivo en Wokwi ([captura_wokwi_simulacion.png](file:///home/richard/Documents/Ds8/docs/capturas/captura_wokwi_simulacion.png)) y dashboard interactivo ([captura_dashboard_interactivo.png](file:///home/richard/Documents/Ds8/docs/capturas/captura_dashboard_interactivo.png)).
- `entregables/` — Paquete ZIP listo para importar en Wokwi y subir a Teams ([biofrio_wokwi_project.zip](file:///home/richard/Documents/Ds8/entregables/biofrio_wokwi_project.zip)).
- `tools/` — Verificador geométrico del circuito ([verificar_circuito.py](file:///home/richard/Documents/Ds8/tools/verificar_circuito.py)), generador de diagramas ([generar_diagramas_docs.py](file:///home/richard/Documents/Ds8/tools/generar_diagramas_docs.py)) y fuente del lanzador ([launcher.c](file:///home/richard/Documents/Ds8/tools/launcher.c)).
- **Ejecutables todo-en-uno**:
  - [BioFrio_Guard](file:///home/richard/Documents/Ds8/BioFrio_Guard) (binario nativo Linux), [BioFrio_Guard.desktop](file:///home/richard/Documents/Ds8/BioFrio_Guard.desktop) (acceso directo gráfico), [iniciar_biofrio.sh](file:///home/richard/Documents/Ds8/iniciar_biofrio.sh), [iniciar_todo.py](file:///home/richard/Documents/Ds8/iniciar_todo.py), [detener_biofrio.sh](file:///home/richard/Documents/Ds8/detener_biofrio.sh) y [iniciar_windows.bat](file:///home/richard/Documents/Ds8/iniciar_windows.bat).

---

## Ejecución Rápida (Todo-en-Uno)

### Opción recomendada (abre todo automáticamente)
En Linux:
```bash
./BioFrio_Guard
# o bien: ./iniciar_biofrio.sh
```
Esto verifica si ya existía alguna ejecución abierta y la cierra primero (para nunca dejar procesos duplicados), prepara la base de datos SQLite y el `.zip` de Wokwi, inicia una nueva instancia limpia del backend (100% datos reales por MQTT) y abre el Dashboard (`http://localhost:8000`) y Wokwi en tu navegador. Para detener el servidor en segundo plano:
```bash
./detener_biofrio.sh
```

En Windows: haz doble clic en [iniciar_windows.bat](file:///home/richard/Documents/Ds8/iniciar_windows.bat).

### Opción manual por pasos
1. **(Opcional) Instalar dependencias:** `pip install -r requirements.txt` (el backend funciona también con la librería estándar de Python).
2. **Iniciar el Backend y Dashboard:** `python3 backend/app.py` y abrir `http://localhost:8000`.
3. **Probar el circuito en Wokwi:** Abre directamente el proyecto guardado en [Wokwi — BioFrío Guard](https://wokwi.com/projects/482783232686248961) (también disponible en [entregables/biofrio_wokwi_project.zip](file:///home/richard/Documents/Ds8/entregables/biofrio_wokwi_project.zip)) y presiona **Start Simulation**.
4. **Verificar geométricamente el circuito:** `python3 tools/verificar_circuito.py`

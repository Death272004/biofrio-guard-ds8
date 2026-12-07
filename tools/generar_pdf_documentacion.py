#!/usr/bin/env python3
"""
Genera el documento PDF tecnico de BioFrio Guard:
- Librerias usadas y para que se usan
- Archivos del proyecto y que parte contienen
- Explicacion pieza por pieza del circuito (Se utiliza para / Se activa cuando)
"""

import base64
import os
import subprocess
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_CIRCUITO = os.path.join(BASE_DIR, "docs", "capturas", "circuito_placa_madre.png")
IMG_ARQ = os.path.join(BASE_DIR, "docs", "diagrama_arquitectura.png")
SALIDA_PDF = os.path.join(BASE_DIR, "entregables", "Documentacion_Tecnica_BioFrio_Guard.pdf")


def img_data_uri(ruta):
    with open(ruta, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def construir_html():
    uri_circuito = img_data_uri(IMG_CIRCUITO)
    uri_arq = img_data_uri(IMG_ARQ)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<title>Documentación Técnica — BioFrío Guard</title>
<style>
  @page {{
    size: Letter;
    margin: 12mm 13mm 12mm 13mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "DejaVu Sans", "Segoe UI", system-ui, sans-serif;
    color: #0f172a;
    font-size: 8.8pt;
    line-height: 1.4;
    margin: 0;
  }}
  .cover {{
    background: linear-gradient(135deg, #0b1220 0%, #16243d 65%, #0e3a5c 100%);
    color: #f8fafc;
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 12px;
  }}
  .cover-tag {{
    display: inline-block;
    background: rgba(56, 189, 248, 0.2);
    border: 1px solid #38bdf8;
    color: #bae6fd;
    font-size: 8.2pt;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    letter-spacing: 0.04em;
    margin-bottom: 10px;
  }}
  .cover h1 {{
    margin: 0 0 6px 0;
    font-size: 21pt;
    letter-spacing: -0.02em;
  }}
  .cover p {{
    margin: 0 0 12px 0;
    color: #cbd5e1;
    font-size: 10.2pt;
  }}
  .cover-meta {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px 16px;
    font-size: 8.5pt;
    color: #e2e8f0;
    border-top: 1px solid rgba(148, 163, 184, 0.3);
    padding-top: 10px;
  }}
  .cover-meta strong {{ color: #38bdf8; }}

  h2 {{
    font-size: 13.5pt;
    color: #0c4a6e;
    border-bottom: 2px solid #0284c7;
    padding-bottom: 4px;
    margin: 18px 0 10px 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.6pt;
    color: #1e293b;
    margin: 12px 0 6px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 8px 0; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.5pt;
  }}
  th {{
    background: #0f172a;
    color: #f8fafc;
    text-align: left;
    padding: 6px 8px;
    font-weight: 700;
  }}
  td {{
    padding: 6px 8px;
    border-bottom: 1px solid #cbd5e1;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  code {{
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 8.2pt;
    background: #e2e8f0;
    color: #0f172a;
    padding: 1px 4px;
    border-radius: 4px;
  }}

  .figure {{
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px;
    background: #ffffff;
    text-align: center;
    margin: 10px 0 14px 0;
    page-break-inside: avoid;
  }}
  .figure img {{
    max-width: 100%;
    max-height: 215px;
    object-fit: contain;
    border-radius: 6px;
  }}
  .figure-cap {{
    font-size: 8pt;
    color: #475569;
    margin-top: 5px;
  }}

  .piece-card {{
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0284c7;
    border-radius: 8px;
    padding: 9px 12px;
    margin-bottom: 9px;
    background: #ffffff;
    page-break-inside: avoid;
  }}
  .piece-card.sensor {{ border-left-color: #16a34a; }}
  .piece-card.actuador {{ border-left-color: #d97706; }}
  .piece-card.soporte {{ border-left-color: #64748b; }}

  .piece-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 5px;
  }}
  .piece-name {{
    font-size: 10.2pt;
    font-weight: 800;
    color: #0f172a;
  }}
  .piece-pin {{
    font-size: 7.8pt;
    font-weight: 700;
    background: #e0f2fe;
    color: #0369a1;
    padding: 2px 8px;
    border-radius: 999px;
  }}
  .piece-card.sensor .piece-pin {{ background: #dcfce7; color: #15803d; }}
  .piece-card.actuador .piece-pin {{ background: #fef3c7; color: #b45309; }}
  .piece-card.soporte .piece-pin {{ background: #f1f5f9; color: #475569; }}

  .piece-list {{
    margin: 0;
    padding-left: 16px;
    font-size: 8.8pt;
  }}
  .piece-list li {{ margin-bottom: 3px; }}

  .page-break {{ page-break-before: always; }}
  .footer-note {{
    margin-top: 14px;
    padding-top: 8px;
    border-top: 1px solid #cbd5e1;
    font-size: 8pt;
    color: #64748b;
    text-align: center;
  }}
</style>
</head>
<body>

  <div class="cover">
    <div class="cover-tag">PROYECTO FINAL · DESARROLLO DE SOFTWARE VIII (UTP)</div>
    <h1>BioFrío Guard — Documentación Técnica</h1>
    <p>Sistema IoT de Cadena de Frío Farmacéutica y Registro de Biológicos con Raspberry Pi Pico W, Wokwi, MQTT, SQLite, ThingSpeak y Dashboard Web Bidireccional.</p>
    <div class="cover-meta">
      <div><strong>Escenario:</strong> Opción 4 — Cadena de Frío Farmacéutica (2 °C a 8 °C)</div>
      <div><strong>Placa principal:</strong> Raspberry Pi Pico W (MicroPython)</div>
      <div><strong>Repositorio GitHub:</strong> github.com/Death272004/biofrio-guard-ds8</div>
      <div><strong>Circuito Wokwi:</strong> wokwi.com/projects/482783232686248961</div>
    </div>
  </div>

  <div class="figure">
    <img src="{uri_arq}" alt="Arquitectura IoT BioFrío Guard" />
    <div class="figure-cap">Figura 1. Arquitectura general del sistema BioFrío Guard: sensores y actuadores en Wokwi, broker MQTT, backend Python con SQLite, dashboard web y nube ThingSpeak.</div>
  </div>

  <h2>1. Librerías Utilizadas y Para Qué Se Usan</h2>

  <h3>1.1 Librerías del Firmware MicroPython (Raspberry Pi Pico W en Wokwi)</h3>
  <table>
    <thead>
      <tr><th style="width:22%;">Librería</th><th style="width:22%;">Dónde se usa</th><th>Para qué se utiliza</th></tr>
    </thead>
    <tbody>
      <tr>
        <td><code>machine</code> (<code>Pin</code>, <code>PWM</code>, <code>ADC</code>, <code>SoftI2C</code>)</td>
        <td><code>sensores.py</code>, <code>actuadores.py</code></td>
        <td>Controla directamente el hardware de la Pico W: entradas/salidas digitales (LED RGB, relé, PIR), interrupciones por hardware (<code>irq</code>), lectura analógica de 16 bits (LDR y potenciómetro UPS), modulación PWM (servomotor y buzzer) y bus I2C por software (pantalla LCD 16x2).</td>
      </tr>
      <tr>
        <td><code>dht</code> (<code>DHT22</code>)</td>
        <td><code>sensores.py</code></td>
        <td>Lee digitalmente la temperatura en grados Celsius y la humedad relativa en porcentaje desde el sensor DHT22.</td>
      </tr>
      <tr>
        <td><code>network</code> (<code>WLAN</code>)</td>
        <td><code>main.py</code></td>
        <td>Conecta la Raspberry Pi Pico W a la red Wi-Fi (<code>Wokwi-GUEST</code>) y verifica el estado de conectividad.</td>
      </tr>
      <tr>
        <td><code>uasyncio</code> / <code>asyncio</code></td>
        <td><code>main.py</code></td>
        <td>Permite ejecutar 4 tareas concurrentes orientadas a eventos (vigilancia de interrupción PIR, lectura/control de sensores, refresco de LCD y comunicación MQTT) sin bloquear la placa.</td>
      </tr>
      <tr>
        <td><code>ujson</code> / <code>json</code></td>
        <td><code>main.py</code>, <code>almacenamiento_local.py</code></td>
        <td>Codifica y decodifica paquetes JSON de telemetría, eventos, confirmaciones ACK, bitácora local y cola de reenvío.</td>
      </tr>
      <tr>
        <td><code>usocket</code> / <code>socket</code> y <code>ustruct</code> / <code>struct</code></td>
        <td><code>mqtt_simple.py</code></td>
        <td>Implementa el protocolo MQTT 3.1.1 directamente sobre TCP (paquetes <code>CONNECT</code>, <code>PUBLISH</code>, <code>SUBSCRIBE</code>, <code>PINGREQ</code>) sin depender de paquetes externos en Wokwi.</td>
      </tr>
      <tr>
        <td><code>ntptime</code></td>
        <td><code>almacenamiento_local.py</code></td>
        <td>Sincroniza el reloj interno de la Pico W por internet (NTP) para generar marcas de tiempo atómicas con fecha/hora UTC y contador secuencial.</td>
      </tr>
      <tr>
        <td><code>time</code> y <code>os</code></td>
        <td>Todos los módulos de <code>wokwi/</code></td>
        <td>Gestiona pausas, reloj monotónico (<code>ticks_ms</code>), lectura/escritura y rotación de archivos locales en memoria flash.</td>
      </tr>
    </tbody>
  </table>

  <h3>1.2 Librerías del Backend Python, Base de Datos, Lanzador y Herramientas</h3>
  <table>
    <thead>
      <tr><th style="width:22%;">Librería</th><th style="width:22%;">Dónde se usa</th><th>Para qué se utiliza</th></tr>
    </thead>
    <tbody>
      <tr>
        <td><code>sqlite3</code></td>
        <td><code>backend/base_datos.py</code></td>
        <td>Crea y consulta la base de datos relacional local <code>biofrio.db</code> (tablas de lecturas, eventos y comandos), regenerando automáticamente el esquema si el archivo falta.</td>
      </tr>
      <tr>
        <td><code>http.server</code> (<code>ThreadingHTTPServer</code>)</td>
        <td><code>backend/app.py</code></td>
        <td>Sirve el dashboard web (<code>panel.html</code>) y la API REST JSON (<code>/api/estado</code>, <code>/api/lecturas</code>, <code>/api/eventos</code>, <code>/api/comandos</code>, <code>/api/comando</code>, <code>/api/umbrales</code>) en múltiples hilos.</td>
      </tr>
      <tr>
        <td><code>paho-mqtt</code> (con respaldo en <code>socket</code> + <code>struct</code>)</td>
        <td><code>backend/cliente_mqtt.py</code></td>
        <td>Conecta el backend al broker MQTT (<code>broker.hivemq.com:1883</code>) para recibir telemetría/eventos de la Pico W y publicar comandos remotos hacia el circuito. Si <code>paho-mqtt</code> no está instalado, usa un cliente TCP MQTT 3.1.1 puro incluido.</td>
      </tr>
      <tr>
        <td><code>urllib.request</code>, <code>urllib.parse</code>, <code>requests</code></td>
        <td><code>backend/nube_thingspeak.py</code>, <code>iniciar_todo.py</code></td>
        <td>Envía lecturas a ThingSpeak Channel, consulta órdenes remotas en ThingSpeak TalkBack y verifica si el servidor local ya responde HTTP 200.</td>
      </tr>
      <tr>
        <td><code>threading</code>, <code>datetime</code>, <code>json</code>, <code>os</code>, <code>sys</code></td>
        <td><code>backend/*.py</code></td>
        <td>Sincroniza acceso seguro entre hilos (<code>Lock</code>), gestiona marcas de tiempo UTC ISO-8601, rutas portables y variables de entorno.</td>
      </tr>
      <tr>
        <td><code>subprocess</code>, <code>signal</code>, <code>zipfile</code>, <code>webbrowser</code>, <code>argparse</code></td>
        <td><code>iniciar_todo.py</code></td>
        <td>Controla el lanzador todo-en-uno de instancia única: detecta y cierra procesos previos (<code>SIGTERM</code>/<code>SIGKILL</code>), empaqueta el <code>.zip</code> de Wokwi, inicia el backend y abre el navegador.</td>
      </tr>
      <tr>
        <td><code>PIL</code> (Pillow)</td>
        <td><code>tools/verificar_circuito.py</code>, <code>tools/generar_diagramas_docs.py</code></td>
        <td>Dibuja y exporta el plano verificado del circuito tipo placa madre, los diagramas de arquitectura y flujo de datos, y el ícono de la aplicación.</td>
      </tr>
      <tr>
        <td>C estándar (<code>unistd.h</code>, <code>libgen.h</code>)</td>
        <td><code>tools/launcher.c</code></td>
        <td>Se compila con <code>gcc</code> para crear el ejecutable binario nativo <code>BioFrio_Guard</code> en Linux.</td>
      </tr>
    </tbody>
  </table>

  <h2 class="page-break">2. Archivos del Proyecto y Qué Parte Contienen</h2>

  <h3>2.1 Carpeta <code>wokwi/</code> — Circuito y Firmware de la Raspberry Pi Pico W</h3>
  <table>
    <thead>
      <tr><th style="width:28%;">Archivo</th><th>Contenido y responsabilidad dentro del proyecto</th></tr>
    </thead>
    <tbody>
      <tr><td><code>wokwi/diagram.json</code></td><td>Plano completo del circuito en Wokwi: 23 componentes y 41 cables enrutados ortogonalmente (0 cruces, 0 superposiciones, 0 cables sobre piezas) y valores iniciales óptimos.</td></tr>
      <tr><td><code>wokwi/config_dispositivo.py</code></td><td>Mapa centralizado de pines GPIO de la Pico W, credenciales Wi-Fi (<code>Wokwi-GUEST</code>), tópicos MQTT (<code>utp/ds8/biofrio/...</code>) y umbrales iniciales de cadena de frío.</td></tr>
      <tr><td><code>wokwi/sensores.py</code></td><td>Lectura de los 4 sensores (DHT22, LDR ADC, potenciómetro UPS ADC y PIR) incluyendo la rutina de interrupción por hardware (<code>IRQ_RISING | IRQ_FALLING</code>) para apertura de puerta.</td></tr>
      <tr><td><code>wokwi/actuadores.py</code></td><td>Control de los 5 actuadores (LCD 16x2, LED RGB, buzzer PWM, relé del compresor y servomotor), reglas autónomas de alarma, histeresis del compresor y ejecución de comandos remotos.</td></tr>
      <tr><td><code>wokwi/lcd_i2c.py</code></td><td>Controlador ligero para la pantalla LCD 16x2 por bus I2C (PCF8574 dirección <code>0x27</code>) en modo 4 bits.</td></tr>
      <tr><td><code>wokwi/almacenamiento_local.py</code></td><td>Resiliencia ante desconexiones: sincronización NTP, marcas de tiempo atómicas (ISO + <code>ticks_ms</code> + secuencia), bitácora local (<code>bitacora_local.jsonl</code>) y cola de reenvío (<code>cola_pendientes.jsonl</code>).</td></tr>
      <tr><td><code>wokwi/mqtt_simple.py</code></td><td>Cliente MQTT 3.1.1 autónomo para MicroPython (conexión, suscripción, publicación, ping y recepción no bloqueante de comandos).</td></tr>
      <tr><td><code>wokwi/main.py</code></td><td>Orquestador asíncrono principal que coordina las 4 tareas en paralelo, la reconexión Wi-Fi/MQTT, el envío de confirmaciones ACK y el formateo limpio de consola sin guiones bajos.</td></tr>
    </tbody>
  </table>

  <h3>2.2 Carpeta <code>backend/</code> — Servidor Web, Base de Datos, MQTT y Dashboard</h3>
  <table>
    <thead>
      <tr><th style="width:28%;">Archivo</th><th>Contenido y responsabilidad dentro del proyecto</th></tr>
    </thead>
    <tbody>
      <tr><td><code>backend/config.py</code></td><td>Configuración del servidor web (puerto <code>8000</code>), ruta de SQLite, tópicos MQTT, variables opcionales de ThingSpeak, umbrales por defecto y lista blanca de comandos válidos.</td></tr>
      <tr><td><code>backend/base_datos.py</code></td><td>Operaciones CRUD sobre SQLite: creación/auto-regeneración de tablas, guardado de lecturas/eventos/comandos, confirmación de ACK y consultas de resumen.</td></tr>
      <tr><td><code>backend/estado_sistema.py</code></td><td>Mantiene en memoria el estado sincronizado recibido por MQTT desde la Pico W (sin datos ficticios ni alertas simuladas) y valida comandos/umbrales antes de despacharlos.</td></tr>
      <tr><td><code>backend/cliente_mqtt.py</code></td><td>Puente MQTT en segundo plano (usa <code>paho-mqtt</code> o respaldo socket TCP puro) para recibir telemetría y publicar comandos al circuito.</td></tr>
      <tr><td><code>backend/nube_thingspeak.py</code></td><td>Integración bidireccional con ThingSpeak: publica lecturas al Channel (respetando el límite gratuito de 15 s) y consulta comandos pendientes en TalkBack.</td></tr>
      <tr><td><code>backend/app.py</code></td><td>Servidor HTTP principal y API JSON que une el dashboard web, SQLite, el cliente MQTT y ThingSpeak.</td></tr>
      <tr><td><code>backend/panel.html</code></td><td>Dashboard web interactivo con barra de menú fija superior dividida en 4 pantallas: <strong>Resumen</strong>, <strong>Control y Alarmas</strong>, <strong>Historial</strong> y <strong>Circuito Wokwi</strong>.</td></tr>
    </tbody>
  </table>

  <h3>2.3 Carpetas <code>sql/</code>, <code>tools/</code>, <code>docs/</code>, <code>entregables/</code> y Raíz</h3>
  <table>
    <thead>
      <tr><th style="width:30%;">Archivo / Carpeta</th><th>Contenido y responsabilidad</th></tr>
    </thead>
    <tbody>
      <tr><td><code>sql/01_crear_tablas.sql</code></td><td>Definición DDL de las 3 tablas SQLite (<code>lecturas_sensores</code>, <code>eventos_sistema</code>, <code>comandos_ejecutados</code>) y sus índices.</td></tr>
      <tr><td><code>sql/02_consultas_historicas.sql</code></td><td>5 consultas SQL analíticas (resumen diario, incidentes térmicos fuera de 2–8 °C, aperturas de puerta PIR, auditoría de comandos y salud del UPS).</td></tr>
      <tr><td><code>BioFrio_Guard</code>, <code>iniciar_todo.py</code>, <code>iniciar_biofrio.sh</code>, <code>detener_biofrio.sh</code>, <code>iniciar_windows.bat</code>, <code>BioFrio_Guard.desktop</code></td><td>Suite de ejecutables todo-en-uno (Linux binario/script/icono y Windows) que cierran cualquier instancia previa abierta, actualizan el ZIP de Wokwi, inician el backend y abren el dashboard y el proyecto guardado de Wokwi.</td></tr>
      <tr><td><code>tools/verificar_circuito.py</code>, <code>tools/generar_diagramas_docs.py</code>, <code>tools/launcher.c</code></td><td>Auditor geométrico del circuito (verifica 0 cruces y 0 cables sobre piezas), generador de diagramas visuales y código fuente en C del ejecutable <code>BioFrio_Guard</code>.</td></tr>
      <tr><td><code>entregables/</code></td><td>Paquete listo para importar en Wokwi (<code>biofrio_wokwi_project.zip</code>) y este documento PDF técnico (<code>Documentacion_Tecnica_BioFrio_Guard.pdf</code>).</td></tr>
      <tr><td><code>README.md</code>, <code>DOCUMENTACION_PROYECTO.md</code>, <code>docs/ARQUITECTURA_Y_CLOUD.md</code>, <code>requirements.txt</code></td><td>Guía rápida, documentación en lenguaje sencillo para la sustentación oral, guía de arquitectura/nube y lista de dependencias con tabla de integrantes.</td></tr>
    </tbody>
  </table>

  <h2 class="page-break">3. Explicación Detallada del Circuito (Pieza por Pieza)</h2>

  <div class="figure">
    <img src="{uri_circuito}" alt="Circuito ordenado tipo placa madre BioFrío Guard" />
    <div class="figure-cap">Figura 2. Circuito tipo placa madre verificado geométricamente: 23 piezas, 41 cables ortogonales, 0 cruces, 0 superposiciones y 0 cables sobre componentes.</div>
  </div>

  <h3>3.1 Microcontrolador Principal</h3>
  <div class="piece-card">
    <div class="piece-head">
      <span class="piece-name">Raspberry Pi Pico W (<code>board-pi-pico-w</code>)</span>
      <span class="piece-pin">Centro del circuito · 3.3 V / Wi-Fi</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Actuar como el cerebro central del sistema IoT; lee los 4 sensores, evalúa los umbrales de cadena de frío, controla los 5 actuadores, guarda respaldo local en memoria y se comunica por Wi-Fi/MQTT con el backend y el dashboard.</li>
      <li><strong>Se activa cuando:</strong> Inicia la simulación en Wokwi (o recibe alimentación eléctrica); ejecuta automáticamente <code>main.py</code> y mantiene sus 4 tareas asíncronas funcionando de forma continua.</li>
    </ul>
  </div>

  <h3>3.2 Sensores (4 entradas de monitoreo)</h3>

  <div class="piece-card sensor">
    <div class="piece-head">
      <span class="piece-name">Sensor de Temperatura y Humedad DHT22 (<code>dht1</code>)</span>
      <span class="piece-pin">Pin GP6 (Datos) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Medir con precisión la temperatura (°C) y la humedad relativa (%) en el interior de la cámara de vacunas y biológicos.</li>
      <li><strong>Se activa cuando:</strong> La Pico W realiza su lectura periódica cada 2 segundos (o al recibir <code>FORZAR_LECTURA</code>). Dispara <strong>Alerta Crítica por Calor</strong> si supera <code>8.0 °C</code>, <strong>Alerta Crítica por Frío</strong> si baja de <code>2.0 °C</code>, y <strong>Alerta Preventiva</strong> si la humedad excede <code>75 %</code> (umbrales ajustables desde el dashboard).</li>
    </ul>
  </div>

  <div class="piece-card sensor">
    <div class="piece-head">
      <span class="piece-name">Sensor de Movimiento PIR (<code>pir1</code>)</span>
      <span class="piece-pin">Pin GP10 (Interrupción IRQ) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Detectar instantáneamente la apertura de la puerta o acceso a la cámara refrigeradora mediante una interrupción de hardware.</li>
      <li><strong>Se activa cuando:</strong> Se detecta movimiento/apertura (flanco ascendente en <code>GP10</code>). Interrumpe al instante sin esperar el ciclo normal, registra el evento <code>PUERTA ABIERTA IRQ</code>, cambia el sistema a <strong>Alerta Preventiva</strong> y notifica inmediatamente por MQTT. Al cesar la señal registra el cierre.</li>
    </ul>
  </div>

  <div class="piece-card sensor">
    <div class="piece-head">
      <span class="piece-name">Módulo Fotorresistor / Sensor de Luz LDR (<code>ldr1</code>)</span>
      <span class="piece-pin">Pin GP26 (ADC0 Analógico) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Medir el porcentaje de luz interna (0 % a 100 %) para proteger vacunas fotosensibles que se degradan si la puerta queda entreabierta o se enciende luz interior.</li>
      <li><strong>Se activa cuando:</strong> La iluminación interna alcanza o supera el umbral configurado (por defecto <code>65 %</code>), cambiando el estado a <strong>Alerta Preventiva</strong> (LED amarillo y aviso acústico suave).</li>
    </ul>
  </div>

  <div class="piece-card sensor">
    <div class="piece-head">
      <span class="piece-name">Potenciómetro — Simulador de Batería de Respaldo UPS (<code>pot1</code>)</span>
      <span class="piece-pin">Pin GP27 (ADC1 Analógico) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Simular el nivel de carga (0 % a 100 %) de la batería de respaldo eléctrica (UPS) que mantiene viva la cámara refrigeradora durante un apagón.</li>
      <li><strong>Se activa cuando:</strong> Al girar la perilla por debajo del mínimo seguro (por defecto <code>25 %</code>), dispara una <strong>Alerta Preventiva</strong> por batería baja para avisar al personal antes de perder energía.</li>
    </ul>
  </div>

  <h3>3.3 Actuadores (5 salidas de respuesta local y remota)</h3>

  <div class="piece-card actuador">
    <div class="piece-head">
      <span class="piece-name">Pantalla LCD 16x2 con Módulo I2C (<code>lcd1</code>)</span>
      <span class="piece-pin">GP2 (SCL) · GP3 (SDA) · Dir. 0x27</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Mostrar en el frente físico de la nevera dos páginas alternas cada segundo: (1) Temperatura, humedad, estado del compresor, puerta y red; (2) Porcentaje de luz, batería UPS y estado sanitario.</li>
      <li><strong>Se activa cuando:</strong> Enciende desde el arranque del sistema y se actualiza continuamente. También cambia al instante cuando el operador envía un mensaje personalizado (<code>MENSAJE_LCD</code>) desde el dashboard.</li>
    </ul>
  </div>

  <div class="piece-card actuador">
    <div class="piece-head">
      <span class="piece-name">LED RGB Semáforo de Estado — Cátodo Común (<code>rgb1</code>)</span>
      <span class="piece-pin">GP18 (Rojo) · GP17 (Verde) · GP16 (Azul)</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Indicar visualmente a distancia el estado de la cadena de frío mediante un código de colores inmediato.</li>
      <li><strong>Se activa cuando:</strong> Cambia de color según la condición detectada: <strong>Verde</strong> en rango óptimo (2–8 °C), <strong>Amarillo</strong> en Alerta Preventiva (puerta, luz, humedad o UPS bajo), <strong>Rojo</strong> en Alerta Crítica por calor (&gt; 8 °C) o Prueba de Alarma, y <strong>Azul</strong> en Alerta Crítica por frío (&lt; 2 °C). También acepta color manual (<code>COLOR_LED</code>) desde el dashboard.</li>
    </ul>
  </div>

  <div class="piece-card actuador">
    <div class="piece-head">
      <span class="piece-name">Buzzer Piezoeléctrico PWM (<code>bz1</code>)</span>
      <span class="piece-pin">Pin GP21 (PWM Slice 2) · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Emitir alertas sonoras diferenciadas para avisar al personal presente en el laboratorio o farmacia.</li>
      <li><strong>Se activa cuando:</strong> Hay una <strong>Alerta Preventiva</strong> (pitido intermitente moderado a <code>1400 Hz</code>), una <strong>Alerta Crítica</strong> por calor/frío (pitido urgente a <code>2200 Hz</code>), o cuando el usuario pulsa <strong>Activar Alarma</strong> (<code>PROBAR_ALARMA</code>) desde el dashboard. Se silencia al normalizarse los sensores o al pulsar <strong>Silenciar Alarma</strong> (<code>SILENCIAR_ALARMA</code>).</li>
    </ul>
  </div>

  <div class="piece-card actuador">
    <div class="piece-head">
      <span class="piece-name">Módulo Relé — Compresor de Refrigeración (<code>relay1</code>)</span>
      <span class="piece-pin">Pin GP12 (Control IN) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Simular el interruptor de potencia que enciende o apaga el compresor de frío de la cámara de vacunas.</li>
      <li><strong>Se activa cuando:</strong> En modo automático, se enciende al subir la temperatura a <code>6.5 °C</code> o más y se apaga al bajar a <code>4.0 °C</code> o menos (control por histéresis para evitar encendidos repetitivos). También puede encenderse o apagarse manualmente desde el dashboard (<code>ACTIVAR_COMPRESOR</code> / <code>APAGAR_COMPRESOR</code>).</li>
    </ul>
  </div>

  <div class="piece-card actuador">
    <div class="piece-head">
      <span class="piece-name">Servomotor PWM — Cerrojo Térmico de Puerta (<code>servo1</code>)</span>
      <span class="piece-pin">Pin GP15 (PWM 50 Hz, Slice 7) · 3.3 V · GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utiliza para:</strong> Simular el seguro electromecánico o compuerta térmica que bloquea la puerta para evitar pérdida de frío.</li>
      <li><strong>Se activa cuando:</strong> Gira a <code>90°</code> (cerrado/bloqueado) al arrancar, automáticamente si ocurre una <strong>Alerta Crítica por Calor</strong> en modo automático, o al recibir <code>BLOQUEAR_PUERTA</code> desde el dashboard. Gira a <code>0°</code> (abierto) cuando el operador envía <code>ABRIR_PUERTA</code>.</li>
    </ul>
  </div>

  <h3>3.4 Componentes Pasivos y Distribución Tipo Placa Madre</h3>

  <div class="piece-card soporte">
    <div class="piece-head">
      <span class="piece-name">3 Resistencias de 220 Ω (<code>r_r</code>, <code>r_g</code>, <code>r_b</code>)</span>
      <span class="piece-pin">En serie con GP18, GP17 y GP16</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utilizan para:</strong> Limitar la corriente eléctrica que entra a cada canal (Rojo, Verde y Azul) del LED RGB, evitando que se queme el LED o se sobrecarguen los pines GPIO de la Raspberry Pi Pico W.</li>
      <li><strong>Se activan cuando:</strong> Circula corriente por cualquiera de los 3 canales del LED RGB al encender un color.</li>
    </ul>
  </div>

  <div class="piece-card soporte">
    <div class="piece-head">
      <span class="piece-name">Nodos de Distribución Ortogonal (<code>wokwi-junction</code>)</span>
      <span class="piece-pin">Anillo perimetral 3.3 V y rieles GND</span>
    </div>
    <ul class="piece-list">
      <li><strong>Se utilizan para:</strong> Repartir ordenadamente la alimentación de <code>3.3 V</code> (anillo exterior rojo) y tierra <code>GND</code> (rieles negros) hacia todos los sensores y actuadores con ángulos rectos de 90°.</li>
      <li><strong>Se activan cuando:</strong> Alimentan de forma continua el circuito desde el inicio, garantizando un diseño limpio tipo placa madre con <strong>0 cruces de cables y 0 cables pasando sobre piezas</strong>.</li>
    </ul>
  </div>

  <div class="footer-note">
    BioFrío Guard · Proyecto Final de Desarrollo de Software VIII (UTP) · Documentación generada automáticamente a partir del código y circuito verificado del repositorio.
  </div>

</body>
</html>
"""


def main():
    os.makedirs(os.path.dirname(SALIDA_PDF), exist_ok=True)
    html = construir_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html)
        html_path = tf.name

    try:
        cmd = [
            "brave",
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={SALIDA_PDF}",
            f"file://{html_path}",
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        tam_kb = os.path.getsize(SALIDA_PDF) / 1024.0
        print(f"[OK] PDF generado en: {SALIDA_PDF} ({tam_kb:.1f} KB)")
    finally:
        try:
            os.remove(html_path)
        except OSError:
            pass


if __name__ == "__main__":
    main()

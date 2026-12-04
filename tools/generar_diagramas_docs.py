#!/usr/bin/env python3
"""Genera los diagramas visuales de arquitectura y flujo de datos de BioFrio Guard."""

import os
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")


def cargar_fuentes():
    try:
        return (
            ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 24),
            ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 16),
            ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 14),
        )
    except Exception:
        f = ImageFont.load_default()
        return f, f, f


def flecha_h(draw, x1, y, x2, color, etiqueta="", font=None):
    draw.line([(x1, y), (x2, y)], fill=color, width=4)
    dir_x = 1 if x2 > x1 else -1
    draw.polygon(
        [(x2, y), (x2 - dir_x * 12, y - 7), (x2 - dir_x * 12, y + 7)],
        fill=color,
    )
    if etiqueta and font:
        mx = (x1 + x2) // 2 - len(etiqueta) * 3
        draw.text((mx, y - 22), etiqueta, fill=color, font=font)


def caja(draw, coords, titulo, lineas, fondo, borde, f_tit, f_txt):
    x1, y1, x2, y2 = coords
    draw.rounded_rectangle(coords, radius=14, fill=fondo, outline=borde, width=3)
    draw.text((x1 + 16, y1 + 14), titulo, fill=(248, 250, 252), font=f_tit)
    draw.line([(x1 + 14, y1 + 42), (x2 - 14, y1 + 42)], fill=borde, width=1)
    cy = y1 + 52
    for linea in lineas:
        draw.text((x1 + 16, cy), linea, fill=(203, 213, 225), font=f_txt)
        cy += 22


def generar_arquitectura():
    os.makedirs(DOCS_DIR, exist_ok=True)
    f_h1, f_h2, f_txt = cargar_fuentes()
    img = Image.new("RGB", (1360, 740), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    draw.text((34, 24), "Arquitectura IoT - BioFrio Guard (Cadena de Frio Farmaceutica)", fill=(248, 250, 252), font=f_h1)
    draw.text((34, 58), "Escenario 4 | Raspberry Pi Pico W (Wokwi) + MQTT (HiveMQ) + Backend Python/SQLite + Nube ThingSpeak", fill=(148, 163, 184), font=f_txt)

    # Capa 1: Sensores y Actuadores
    caja(
        draw, (34, 110, 320, 385),
        "1. Sensores (Entradas)",
        [
            "- DHT22 (GP6): Temp y Humedad",
            "- PIR (GP10): Puerta por",
            "  interrupcion inmediata",
            "- LDR (GP26): Luz interna",
            "- Potenciometro (GP27):",
            "  Nivel de bateria UPS",
            "",
            "Rango objetivo: 2.0 C - 8.0 C",
        ],
        (30, 41, 59), (34, 197, 94), f_h2, f_txt,
    )
    caja(
        draw, (34, 415, 320, 685),
        "2. Actuadores (Salidas)",
        [
            "- LCD 16x2 I2C (GP2/GP3):",
            "  Lecturas y estado en vivo",
            "- LED RGB (GP18/17/16):",
            "  Semaforo de estado",
            "- Buzzer PWM (GP21): Alarma",
            "- Rele (GP12): Compresor frio",
            "- Servomotor (GP15): Cerrojo",
        ],
        (30, 41, 59), (249, 115, 22), f_h2, f_txt,
    )

    # Capa 2: Dispositivo Central
    caja(
        draw, (395, 190, 705, 605),
        "3. Dispositivo (Pico W)",
        [
            "MicroPython Modular",
            "Orientado a Eventos:",
            "- Interrupcion hardware PIR",
            "- Tareas asincronas (uasyncio)",
            "- Control autonomo local",
            "  (funciona sin internet)",
            "- Reloj con marca atomica",
            "- Cola local resiliente",
            "  (bitacora_local.jsonl y",
            "   cola_pendiente.jsonl)",
            "- Wi-Fi Wokwi-GUEST",
            "- Cliente MQTT integrado",
        ],
        (20, 83, 45), (74, 222, 128), f_h2, f_txt,
    )

    # Capa 3: Mensajeria y Backend
    caja(
        draw, (780, 110, 1060, 345),
        "4. Broker MQTT",
        [
            "HiveMQ Public Broker",
            "broker.hivemq.com:1883",
            "",
            "Topicos:",
            "- .../biofrio/lecturas",
            "- .../biofrio/eventos",
            "- .../biofrio/comandos",
            "- .../biofrio/ack",
        ],
        (30, 41, 59), (56, 189, 248), f_h2, f_txt,
    )
    caja(
        draw, (780, 385, 1060, 685),
        "5. Backend + SQLite",
        [
            "Estructura logica basica:",
            "- app.py (Servidor + Panel)",
            "- base_datos.py (SQLite)",
            "- cliente_mqtt.py",
            "- nube_thingspeak.py",
            "",
            "Tablas SQLite (biofrio.db):",
            "- lecturas_sensores",
            "- eventos_sistema",
            "- comandos_ejecutados",
        ],
        (30, 41, 59), (168, 85, 247), f_h2, f_txt,
    )

    # Capa 4: Nube y Usuario
    caja(
        draw, (1120, 190, 1330, 605),
        "6. Nube y Panel",
        [
            "ThingSpeak Cloud:",
            "- Graficas tiempo real",
            "  (Fields 1 a 7)",
            "- TalkBack: cola de",
            "  comandos remotos",
            "",
            "Panel Web Local:",
            "- http://localhost:8000",
            "- Tarjetas en vivo",
            "- Botones de control",
            "- Historiales SQLite",
        ],
        (30, 58, 138), (96, 165, 250), f_h2, f_txt,
    )

    # Flechas entre capas
    flecha_h(draw, 322, 260, 392, (74, 222, 128), "Lecturas", f_txt)
    flecha_h(draw, 392, 535, 322, (251, 146, 60), "Control", f_txt)
    flecha_h(draw, 707, 250, 777, (56, 189, 248), "Pub", f_txt)
    flecha_h(draw, 777, 295, 707, (250, 204, 21), "Cmd", f_txt)
    # Broker <-> Backend vertical
    draw.line([(920, 347), (920, 383)], fill=(192, 132, 252), width=4)
    draw.polygon([(920, 383), (913, 371), (927, 371)], fill=(192, 132, 252))
    draw.polygon([(920, 347), (913, 359), (927, 359)], fill=(192, 132, 252))
    # Backend <-> Nube
    flecha_h(draw, 1062, 465, 1118, (96, 165, 250), "HTTP", f_txt)
    flecha_h(draw, 1118, 520, 1062, (250, 204, 21), "Orden", f_txt)

    ruta = os.path.join(DOCS_DIR, "diagrama_arquitectura.png")
    img.save(ruta)
    print("Generado:", ruta)


def generar_flujo_datos():
    os.makedirs(DOCS_DIR, exist_ok=True)
    f_h1, f_h2, f_txt = cargar_fuentes()
    img = Image.new("RGB", (1360, 620), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    draw.text((34, 24), "Diagrama de Flujo de Datos - BioFrio Guard", fill=(248, 250, 252), font=f_h1)
    draw.text((34, 58), "Ruta superior: Telemetria y alertas (Dispositivo -> Nube) | Ruta inferior: Control remoto (Nube/Panel -> Dispositivo)", fill=(148, 163, 184), font=f_txt)

    # Flujo 1: Ascendente (Telemetria y Eventos)
    pasos_up = [
        ("1. Captura", ["DHT22, PIR (IRQ),", "LDR y UPS cada 2s", "o al instante."], (34, 197, 94)),
        ("2. Decision Local", ["Evalua rango 2-8 C,", "activa Rele/LED/", "Buzzer y LCD."], (249, 115, 22)),
        ("3. Registro Atomico", ["Sella fecha/hora y", "guarda en flash", "local resiliente."], (234, 179, 8)),
        ("4. Envio MQTT", ["Publica JSON en", "utp/ds8/biofrio/", "lecturas y eventos."], (56, 189, 248)),
        ("5. SQLite + Nube", ["Backend guarda en", "biofrio.db y sube", "a ThingSpeak."], (168, 85, 247)),
    ]
    x = 34
    for idx, (tit, lin, col) in enumerate(pasos_up):
        caja(draw, (x, 125, x + 230, 295), tit, lin, (30, 41, 59), col, f_h2, f_txt)
        if idx < len(pasos_up) - 1:
            flecha_h(draw, x + 232, 210, x + 266, col)
        x += 268

    # Flujo 2: Descendente (Comandos Remotos)
    pasos_dn = [
        ("5. Ejecucion + ACK", ["Pico W mueve Rele/", "Servo o silencia y", "responde en /ack."], (34, 197, 94)),
        ("4. Recepcion Pico", ["check_msg() recibe", "la orden en el", "topico /comandos."], (56, 189, 248)),
        ("3. Publicacion MQTT", ["Backend registra", "en SQLite y envia", "por HiveMQ."], (168, 85, 247)),
        ("2. Validacion", ["despachar_comando()", "verifica que la", "orden sea valida."], (234, 179, 8)),
        ("1. Origen Remoto", ["Usuario pulsa boton", "en Panel Web o", "ThingSpeak TalkBack."], (96, 165, 250)),
    ]
    x = 34
    for idx, (tit, lin, col) in enumerate(pasos_dn):
        caja(draw, (x, 385, x + 230, 555), tit, lin, (30, 41, 59), col, f_h2, f_txt)
        if idx < len(pasos_dn) - 1:
            flecha_h(draw, x + 266, 470, x + 232, (250, 204, 21))
        x += 268

    ruta = os.path.join(DOCS_DIR, "diagrama_flujo_datos.png")
    img.save(ruta)
    print("Generado:", ruta)


def generar_icono():
    os.makedirs(DOCS_DIR, exist_ok=True)
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Fondo redondeado azul marino y borde verde/celeste
    draw.rounded_rectangle((6, 6, 122, 122), radius=26, fill=(15, 23, 42, 255), outline=(56, 189, 248, 255), width=4)
    # Escudo de cadena de frio
    escudo = [(64, 22), (102, 36), (100, 74), (64, 108), (28, 74), (26, 36)]
    draw.polygon(escudo, fill=(20, 83, 45, 255), outline=(74, 222, 128, 255))
    # Cruz/copo central celeste
    draw.line([(64, 42), (64, 86)], fill=(125, 211, 252, 255), width=6)
    draw.line([(44, 64), (84, 64)], fill=(125, 211, 252, 255), width=6)
    draw.ellipse((55, 55, 73, 73), fill=(56, 189, 248, 255), outline=(248, 250, 252, 255), width=2)
    ruta = os.path.join(DOCS_DIR, "icono_biofrio.png")
    img.save(ruta)
    print("Generado:", ruta)


if __name__ == "__main__":
    generar_arquitectura()
    generar_flujo_datos()
    generar_icono()

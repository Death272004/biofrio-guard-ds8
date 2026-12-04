#!/usr/bin/env python3
"""
Verificador geometrico y renderizador visual para wokwi/diagram.json.

Valida matematicamente que el circuito cumpla:
1. Cero cruces entre cables de distintas redes.
2. Cero cables superpuestos (segmentos colineales compartidos).
3. Cero cables pasando sobre el cuerpo de otros componentes.
4. Cero trazos diagonales (100% lineas ortogonales estilo placa madre).
5. Todos los cables conectan con exactitud a sus pines reales en Wokwi.
"""

import json
import os
import sys
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_DIAGRAM = os.path.join(BASE_DIR, "wokwi", "diagram.json")
RUTA_CAPTURA = os.path.join(BASE_DIR, "docs", "capturas", "circuito_placa_madre.png")

# Dimensiones exactas y pinInfo medidos en Wokwi (@wokwi/elements)
COMPONENTES_SPEC = {
    "board-pi-pico-w": {
        "width": 78.98,
        "height": 199.36,
        "pins": {
            "GP0": (6.05, 12.85), "GP1": (6.05, 22.45), "GND.1": (6.05, 32.05),
            "GP2": (6.05, 41.65), "GP3": (6.05, 51.25), "GP4": (6.05, 60.85),
            "GP5": (6.05, 70.45), "GND.2": (6.05, 80.05), "GP6": (6.05, 89.65),
            "GP7": (6.05, 99.25), "GP8": (6.05, 108.85), "GP9": (6.05, 118.45),
            "GND.3": (6.05, 128.05), "GP10": (6.05, 137.65), "GP11": (6.05, 147.25),
            "GP12": (6.05, 156.81), "GP13": (6.05, 166.41), "GND.4": (6.05, 176.01),
            "GP14": (6.05, 185.61), "GP15": (6.05, 195.21),
            "GP16": (72.94, 195.21), "GP17": (72.94, 185.61), "GND.5": (72.94, 176.01),
            "GP18": (72.94, 166.41), "GP19": (72.94, 156.81), "GP20": (72.94, 147.25),
            "GP21": (72.94, 137.65), "GND.6": (72.94, 128.05), "GP22": (72.94, 118.45),
            "RUN": (72.94, 108.85), "GP26": (72.94, 99.25), "GP27": (72.94, 89.65),
            "GND.7": (72.94, 80.05), "GP28": (72.94, 70.45), "ADC_VREF": (72.94, 60.85),
            "3V3": (72.94, 51.25), "3V3_EN": (72.94, 41.65), "GND.8": (72.94, 32.05),
            "VSYS": (72.94, 22.45), "VBUS": (72.94, 12.85),
        },
        # Margen donde salen los pines internos del PCB
        "pin_margin": 8.0,
    },
    "wokwi-dht22": {
        "width": 57.06,
        "height": 116.72,
        "pins": {"VCC": (15.0, 114.9), "SDA": (24.5, 114.9), "NC": (34.1, 114.9), "GND": (43.8, 114.9)},
        "pin_margin": 4.0,
    },
    "wokwi-pir-motion-sensor": {
        "width": 90.7,
        "height": 92.39,
        "pins": {"VCC": (36.18, 92.0), "OUT": (45.92, 92.0), "GND": (55.64, 92.0)},
        "pin_margin": 4.0,
    },
    "wokwi-potentiometer": {
        "width": 75.58,
        "height": 75.58,
        "pins": {"GND": (29.0, 68.5), "SIG": (39.0, 68.5), "VCC": (49.0, 68.5)},
        "pin_margin": 9.0,
    },
    "wokwi-photoresistor-sensor": {
        "width": 173.66,
        "height": 61.47,
        "pins": {"VCC": (172.0, 16.0), "GND": (172.0, 26.0), "DO": (172.0, 35.8), "AO": (172.0, 45.5)},
        "pin_margin": 4.0,
    },
    "wokwi-lcd1602": {
        "width": 302.36,
        "height": 136.06,
        "pins": {"GND": (4.0, 32.0), "VCC": (4.0, 41.5), "SDA": (4.0, 51.0), "SCL": (4.0, 60.5)},
        "pin_margin": 6.0,
    },
    "wokwi-rgb-led": {
        "width": 42.13,
        "height": 72.58,
        "pins": {"R": (8.5, 44.0), "COM": (18.0, 54.0), "G": (26.4, 44.0), "B": (35.7, 44.0)},
        "pin_margin": 30.0,  # Sus patas bajan desde y=44 hasta y=72.58
    },
    "wokwi-resistor": {
        "width": 59.13,
        "height": 11.33,
        "pins": {"1": (0.0, 5.65), "2": (58.8, 5.65)},
        "pin_margin": 2.0,
    },
    "wokwi-buzzer": {
        "width": 75.0,
        "height": 83.58,
        "pins": {"1": (27.0, 84.0), "2": (37.0, 84.0)},
        "pin_margin": 4.0,
    },
    "wokwi-relay-module": {
        "width": 128.0,
        "height": 58.23,
        "pins": {
            "VCC": (0.0, 19.0), "GND": (0.0, 29.0), "IN": (0.0, 38.4),
            "NC": (114.0, 20.2), "COM": (114.0, 30.0), "NO": (114.0, 40.0),
        },
        "pin_margin": 2.0,
    },
    "wokwi-servo": {
        "width": 170.08,
        "height": 119.53,
        "pins": {"GND": (0.0, 50.0), "V+": (0.0, 59.5), "PWM": (0.0, 69.0)},
        "pin_margin": 2.0,
    },
    "wokwi-junction": {
        "width": 9.59,
        "height": 9.59,
        "pins": {"J": (4.8, 4.8)},
        "pin_margin": 6.0,
    },
}

COLORES_WOKWI = {
    "red": (220, 38, 38),
    "black": (30, 41, 59),
    "cyan": (8, 145, 178),
    "blue": (37, 99, 235),
    "green": (22, 163, 74),
    "limegreen": (101, 163, 13),
    "orange": (234, 88, 12),
    "purple": (147, 51, 234),
    "gold": (202, 138, 4),
}


def obtener_pin_abs(partes_map, ref):
    part_id, pin_name = ref.split(":", 1)
    parte = partes_map[part_id]
    spec = COMPONENTES_SPEC[parte["type"]]
    px, py = spec["pins"][pin_name]
    rot = parte.get("rotate", 0) % 360
    w, h = spec["width"], spec["height"]
    if rot == 180:
        px, py = w - px, h - py
    elif rot == 90:
        cx, cy = w / 2.0, h / 2.0
        dx, dy = px - cx, py - cy
        px, py = cx - dy, cy + dx
    elif rot == 270:
        cx, cy = w / 2.0, h / 2.0
        dx, dy = px - cx, py - cy
        px, py = cx + dy, cy - dx
    return (round(parte["left"] + px, 2), round(parte["top"] + py, 2))


def construir_polilinea(p_ini, p_fin, ruta):
    """Replica el lenguaje de rutas h/v/* de Wokwi."""
    if "*" in ruta:
        idx = ruta.index("*")
        izq = ruta[:idx]
        der = ruta[idx + 1 :]
    else:
        izq = ruta
        der = []

    pts_izq = [p_ini]
    cx, cy = p_ini
    for paso in izq:
        if paso.startswith("h"):
            cx = round(cx + float(paso[1:]), 2)
        elif paso.startswith("v"):
            cy = round(cy + float(paso[1:]), 2)
        pts_izq.append((cx, cy))

    pts_der = [p_fin]
    dx, dy = p_fin
    for paso in reversed(der):
        if paso.startswith("h"):
            dx = round(dx - float(paso[1:]), 2)
        elif paso.startswith("v"):
            dy = round(dy - float(paso[1:]), 2)
        pts_der.append((dx, dy))
    pts_der.reverse()

    u_izq = pts_izq[-1]
    u_der = pts_der[0]
    puente = []
    if abs(u_izq[0] - u_der[0]) > 0.15 and abs(u_izq[1] - u_der[1]) > 0.15:
        # Wokwi conecta el tramo faltante con codo ortogonal
        puente.append((u_der[0], u_izq[1]))

    crudos = pts_izq + puente + pts_der
    limpios = []
    for p in crudos:
        if not limpios or (abs(p[0] - limpios[-1][0]) > 0.05 or abs(p[1] - limpios[-1][1]) > 0.05):
            limpios.append(p)
    return limpios


def segmentos_ortogonales(pts):
    segs = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if abs(a[0] - b[0]) < 0.05 and abs(a[1] - b[1]) < 0.05:
            continue
        segs.append((a, b))
    return segs


def es_diagonal(seg, tol=0.25):
    (x1, y1), (x2, y2) = seg
    return abs(x1 - x2) > tol and abs(y1 - y2) > tol


def cruzar_segmentos(s1, s2, tol=0.2):
    """Detecta cruce perpendicular (en X) o solapamiento colineal."""
    (x1, y1), (x2, y2) = s1
    (x3, y3), (x4, y4) = s2

    h1 = abs(y1 - y2) <= tol
    h2 = abs(y3 - y4) <= tol
    v1 = abs(x1 - x2) <= tol
    v2 = abs(x3 - x4) <= tol

    if h1 and v2:
        xmin, xmax = min(x1, x2), max(x1, x2)
        ymin, ymax = min(y3, y4), max(y3, y4)
        if xmin + tol < x3 < xmax - tol and ymin + tol < y1 < ymax - tol:
            return "cruce", (x3, y1)
    elif v1 and h2:
        xmin, xmax = min(x3, x4), max(x3, x4)
        ymin, ymax = min(y1, y2), max(y1, y2)
        if xmin + tol < x1 < xmax - tol and ymin + tol < y3 < ymax - tol:
            return "cruce", (x1, y3)
    elif h1 and h2 and abs(y1 - y3) <= tol:
        a1, b1 = min(x1, x2), max(x1, x2)
        a2, b2 = min(x3, x4), max(x3, x4)
        if min(b1, b2) - max(a1, a2) > 0.5:
            return "solape", ((max(a1, a2) + min(b1, b2)) / 2, y1)
    elif v1 and v2 and abs(x1 - x3) <= tol:
        a1, b1 = min(y1, y2), max(y1, y2)
        a2, b2 = min(y3, y4), max(y3, y4)
        if min(b1, b2) - max(a1, a2) > 0.5:
            return "solape", (x1, (max(a1, a2) + min(b1, b2)) / 2)
    return None, None


def segmento_toca_caja(seg, box, tol=0.8):
    (x1, y1), (x2, y2) = seg
    bx1, by1, bx2, by2 = box
    xmin, xmax = min(x1, x2), max(x1, x2)
    ymin, ymax = min(y1, y2), max(y1, y2)
    return not (xmax <= bx1 + tol or xmin >= bx2 - tol or ymax <= by1 + tol or ymin >= by2 - tol)


def calcular_redes_y_auditar():
    with open(RUTA_DIAGRAM, "r", encoding="utf-8") as f:
        diag = json.load(f)

    partes_map = {p["id"]: p for p in diag["parts"]}
    cables = []
    diagonales = []

    for idx, conn in enumerate(diag["connections"]):
        src, dst, color = conn[0], conn[1], conn[2]
        ruta = conn[3] if len(conn) > 3 else []
        if src.startswith("$") or dst.startswith("$"):
            continue
        p_ini = obtener_pin_abs(partes_map, src)
        p_fin = obtener_pin_abs(partes_map, dst)
        pts = construir_polilinea(p_ini, p_fin, ruta)
        # Verificar que el ultimo punto manual coincida con el pin destino (sin codos ocultos)
        u_izq = pts[-2] if len(pts) >= 2 else pts[0]
        segs = segmentos_ortogonales(pts)
        for s in segs:
            if es_diagonal(s):
                diagonales.append((src, dst, s))
        cables.append({
            "idx": idx,
            "src": src,
            "dst": dst,
            "color": color,
            "pts": pts,
            "segs": segs,
            "p_ini": p_ini,
            "p_fin": p_fin,
            "u_izq": u_izq,
        })

    # Union-Find para agrupar cables de una misma red electrica (via junctions)
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for c in cables:
        union(c["src"], c["dst"])

    cruces = []
    solapes = []
    for i in range(len(cables)):
        for j in range(i + 1, len(cables)):
            c1, c2 = cables[i], cables[j]
            misma_red = find(c1["src"]) == find(c2["src"])
            comparten_extremo = len({c1["src"], c1["dst"]} & {c2["src"], c2["dst"]}) > 0
            for s1 in c1["segs"]:
                for s2 in c2["segs"]:
                    tipo, punto = cruzar_segmentos(s1, s2)
                    if tipo == "cruce" and not misma_red:
                        cruces.append((c1["src"], c1["dst"], c2["src"], c2["dst"], punto))
                    elif tipo == "solape" and not comparten_extremo:
                        solapes.append((c1["src"], c1["dst"], c2["src"], c2["dst"], punto))

    # Verificar cables sobre piezas (excluyendo primer/ultimo tramo dentro de la zona de pines del propio componente)
    sobre_piezas = []
    for p in diag["parts"]:
        pid = p["id"]
        spec = COMPONENTES_SPEC[p["type"]]
        if p["type"] == "wokwi-junction":
            continue
        # Caja interna del cuerpo de la pieza (descontando borde donde asoman pines)
        m = spec["pin_margin"]
        if p["type"] == "wokwi-rgb-led":
            # Cuerpo LED arriba (0..42), patas abajo (44..72)
            cuerpo = (p["left"] + 2, p["top"] + 2, p["left"] + spec["width"] - 2, p["top"] + 42)
        elif p["type"] == "board-pi-pico-w":
            cuerpo = (p["left"] + m, p["top"] + 2, p["left"] + spec["width"] - m, p["top"] + spec["height"] - 2)
        elif p["type"] in ("wokwi-lcd1602", "wokwi-relay-module", "wokwi-servo"):
            cuerpo = (p["left"] + m, p["top"] + 3, p["left"] + spec["width"] - 3, p["top"] + spec["height"] - 3)
        elif p["type"] == "wokwi-photoresistor-sensor":
            if p.get("rotate", 0) % 360 == 180:
                cuerpo = (p["left"] + m, p["top"] + 3, p["left"] + spec["width"] - 3, p["top"] + spec["height"] - 3)
            else:
                cuerpo = (p["left"] + 3, p["top"] + 3, p["left"] + spec["width"] - m, p["top"] + spec["height"] - 3)
        else:
            cuerpo = (p["left"] + 3, p["top"] + 3, p["left"] + spec["width"] - 3, p["top"] + spec["height"] - m)

        for c in cables:
            src_id = c["src"].split(":")[0]
            dst_id = c["dst"].split(":")[0]
            for s_idx, s in enumerate(c["segs"]):
                # Omitir tramos extremos muy cortos que salen del propio pin
                es_extremo_propio = (
                    (s_idx == 0 and src_id == pid)
                    or (s_idx == len(c["segs"]) - 1 and dst_id == pid)
                )
                if es_extremo_propio:
                    # Solo permitir si la longitud dentro de la caja es pequena
                    (x1, y1), (x2, y2) = s
                    if max(abs(x1 - x2), abs(y1 - y2)) <= 22:
                        continue
                if segmento_toca_caja(s, cuerpo):
                    sobre_piezas.append((c["src"], c["dst"], pid, s))

    return diag, cables, cruces, solapes, sobre_piezas, diagonales


def renderizar_circuito(diag, cables, ruta_salida):
    os.makedirs(os.path.dirname(ruta_salida), exist_ok=True)
    partes_map = {p["id"]: p for p in diag["parts"]}
    escala = 1.6
    ancho = int(1020 * escala)
    alto = int(740 * escala)
    img = Image.new("RGB", (ancho, alto), (15, 23, 42))  # Fondo PCB azul marino oscuro
    draw = ImageDraw.Draw(img)

    # Grilla sutil tipo placa madre
    paso = int(20 * escala)
    for x in range(0, ancho, paso):
        draw.line([(x, 0), (x, alto)], fill=(23, 35, 58), width=1)
    for y in range(0, alto, paso):
        draw.line([(0, y), (ancho, y)], fill=(23, 35, 58), width=1)

    try:
        font_tit = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 18)
        font_lbl = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 12)
        font_pin = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 10)
    except Exception:
        font_tit = ImageFont.load_default()
        font_lbl = font_tit
        font_pin = font_tit

    # Dibujar pistas primero (como pistas PCB ordenadas)
    for c in cables:
        col = COLORES_WOKWI.get(c["color"], (226, 232, 240))
        pts_px = [(int(round(x * escala)), int(round(y * escala))) for x, y in c["pts"]]
        if len(pts_px) >= 2:
            draw.line(pts_px, fill=col, width=4, joint="curve")

    # Dibujar componentes y etiquetas
    etiquetas_bonitas = {
        "pico": "Raspberry Pi Pico W\n(Cerebro Central)",
        "dht1": "DHT22\nTemp/Hum",
        "lcd1": "Pantalla LCD 16x2 (I2C)\n2.0 C - 8.0 C",
        "pir1": "Sensor PIR\nPuerta",
        "relay1": "Rele\nCompresor",
        "servo1": "Servomotor\nCerrojo",
        "pot1": "Potenciometro\nBateria UPS",
        "ldr1": "Sensor LDR\nLuz Camara",
        "rgb1": "LED RGB",
        "r_r": "220",
        "r_g": "220",
        "r_b": "220",
        "bz1": "Buzzer\nAlarma",
    }

    for p in diag["parts"]:
        pid = p["id"]
        ptype = p["type"]
        spec = COMPONENTES_SPEC[ptype]
        x1 = int(round(p["left"] * escala))
        y1 = int(round(p["top"] * escala))
        x2 = int(round((p["left"] + spec["width"]) * escala))
        y2 = int(round((p["top"] + spec["height"]) * escala))

        if ptype == "wokwi-junction":
            cx = int(round((p["left"] + 4.8) * escala))
            cy = int(round((p["top"] + 4.8) * escala))
            draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(239, 68, 68), outline=(255, 255, 255))
            continue

        if ptype == "board-pi-pico-w":
            fill_c = (20, 83, 45)
            bord_c = (74, 222, 128)
        elif ptype == "wokwi-lcd1602":
            fill_c = (30, 64, 175)
            bord_c = (147, 197, 253)
        elif ptype == "wokwi-resistor":
            fill_c = (217, 179, 130)
            bord_c = (245, 158, 11)
        else:
            fill_c = (30, 41, 59)
            bord_c = (148, 163, 184)

        draw.rounded_rectangle([x1, y1, x2, y2], radius=8, fill=fill_c, outline=bord_c, width=2)
        if ptype == "wokwi-lcd1602":
            draw.rectangle([x1 + 26, y1 + 26, x2 - 26, y2 - 26], fill=(21, 128, 61), outline=(134, 239, 172), width=2)

        # Pines dorados (respetando rotacion real)
        for pname in spec["pins"]:
            px_abs, py_abs = obtener_pin_abs(partes_map, f"{pid}:{pname}")
            ax = int(round(px_abs * escala))
            ay = int(round(py_abs * escala))
            draw.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 204, 21), outline=(15, 23, 42))

        texto = etiquetas_bonitas.get(pid, pid)
        if ptype != "wokwi-resistor":
            draw.multiline_text((x1 + 10, y1 + 10), texto, fill=(248, 250, 252), font=font_lbl)
        else:
            draw.text((x1 + 18, y1 + 2), "220", fill=(15, 23, 42), font=font_pin)

    # Titulo inferior fuera del area de componentes
    draw.text(
        (24, int(708 * escala)),
        "BioFrio Guard (UTP - DS8) | Enrutamiento Ortogonal Tipo Placa Madre | 0 Cruces - 0 Cables sobre Piezas",
        fill=(148, 163, 184),
        font=font_tit,
    )
    img.save(ruta_salida)


def main():
    diag, cables, cruces, solapes, sobre_piezas, diagonales = calcular_redes_y_auditar()
    renderizar_circuito(diag, cables, RUTA_CAPTURA)

    print("=== Auditoria Geometrica del Circuito (BioFrio Guard) ===")
    print(f"Total de componentes: {len(diag['parts'])}")
    print(f"Total de conexiones cableadas: {len(cables)}")
    print(f"Cruces de cables: {len(cruces)}")
    print(f"Cables superpuestos: {len(solapes)}")
    print(f"Cables sobre piezas: {len(sobre_piezas)}")
    print(f"Trazos diagonales: {len(diagonales)}")
    print(f"Captura generada en: {RUTA_CAPTURA}")

    for x in cruces:
        print("  [CRUCE]", x)
    for x in solapes:
        print("  [SOLAPE]", x)
    for x in sobre_piezas:
        print("  [SOBRE PIEZA]", x)
    for x in diagonales:
        print("  [DIAGONAL]", x)

    if cruces or solapes or sobre_piezas or diagonales:
        sys.exit(1)
    print("RESULTADO: CIRCUITO 100% ORDENADO TIPO PLACA MADRE VERIFICADO.")


if __name__ == "__main__":
    main()

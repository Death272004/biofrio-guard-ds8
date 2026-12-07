# ============================================================================
# BioFrio Guard - Funciones basicas para la base de datos SQLite
# ============================================================================

import os
import sqlite3
from datetime import datetime, timezone

import config


def _ahora_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _conectar():
    necesita_esquema = (not os.path.exists(config.RUTA_BD)) or os.path.getsize(config.RUTA_BD) == 0
    conn = sqlite3.connect(config.RUTA_BD, timeout=10)
    conn.row_factory = sqlite3.Row
    if necesita_esquema:
        with open(config.RUTA_SCHEMA_SQL, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
    return conn


def iniciar_bd():
    """Crea la base de datos y las tablas definidas en sql/01_crear_tablas.sql."""
    os.makedirs(os.path.dirname(config.RUTA_BD), exist_ok=True)
    with open(config.RUTA_SCHEMA_SQL, "r", encoding="utf-8") as f:
        script_sql = f.read()
    with _conectar() as conn:
        conn.executescript(script_sql)


def guardar_lectura(datos):
    """Inserta una lectura de sensores con marca de tiempo."""
    ts_disp = str(datos.get("marca_tiempo_dispositivo") or _ahora_iso())
    with _conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO lecturas_sensores (
                dispositivo_id, temperatura_c, humedad_pct, luz_pct, respaldo_pct,
                puerta_abierta, compresor_activo, cerrojo_cerrado, estado_sistema,
                marca_tiempo_dispositivo, creado_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(datos.get("dispositivo_id", "pico_biofrio_01")),
                float(datos.get("temperatura_c", 0.0)),
                float(datos.get("humedad_pct", 0.0)),
                float(datos.get("luz_pct", 0.0)),
                float(datos.get("respaldo_pct", 0.0)),
                1 if datos.get("puerta_abierta") else 0,
                1 if datos.get("compresor_activo") else 0,
                1 if datos.get("cerrojo_cerrado", True) else 0,
                str(datos.get("estado_sistema", "OPTIMO_2_8C")),
                ts_disp,
                _ahora_iso(),
            ),
        )
        return cur.lastrowid


def guardar_evento(evento):
    """Registra un evento del sistema (interrupcion de puerta, alerta termica, etc.)."""
    ts_disp = str(evento.get("marca_tiempo_dispositivo") or _ahora_iso())
    with _conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO eventos_sistema (
                dispositivo_id, tipo_evento, severidad, descripcion,
                valor_referencia, marca_tiempo_dispositivo, creado_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(evento.get("dispositivo_id", "pico_biofrio_01")),
                str(evento.get("tipo_evento", "EVENTO_GENERAL")),
                str(evento.get("severidad", "INFO")),
                str(evento.get("descripcion", "")),
                str(evento.get("valor_referencia", "")),
                ts_disp,
                _ahora_iso(),
            ),
        )
        return cur.lastrowid


def registrar_comando(comando, parametro="", origen="panel_web", dispositivo_id="pico_biofrio_01"):
    """Guarda un comando enviado al dispositivo."""
    with _conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO comandos_ejecutados (
                dispositivo_id, comando, parametro, origen, estado, marca_tiempo
            ) VALUES (?, ?, ?, ?, 'ENVIADO', ?)
            """,
            (dispositivo_id, comando, parametro, origen, _ahora_iso()),
        )
        return cur.lastrowid


def confirmar_comando(comando, ejecutado=True):
    """Marca como CONFIRMADO (o ERROR) el comando mas reciente en espera."""
    nuevo_estado = "CONFIRMADO" if ejecutado else "ERROR"
    with _conectar() as conn:
        fila = conn.execute(
            """
            SELECT id FROM comandos_ejecutados
            WHERE comando = ? AND estado = 'ENVIADO'
            ORDER BY id DESC LIMIT 1
            """,
            (comando,),
        ).fetchone()
        if fila:
            conn.execute(
                """
                UPDATE comandos_ejecutados
                SET estado = ?, confirmado_en = ?
                WHERE id = ?
                """,
                (nuevo_estado, _ahora_iso(), fila["id"]),
            )
            return fila["id"]
    return None


def obtener_lecturas(limite=30):
    with _conectar() as conn:
        filas = conn.execute(
            "SELECT * FROM lecturas_sensores ORDER BY id DESC LIMIT ?",
            (int(limite),),
        ).fetchall()
    return [dict(f) for f in filas]


def obtener_eventos(limite=30):
    with _conectar() as conn:
        filas = conn.execute(
            "SELECT * FROM eventos_sistema ORDER BY id DESC LIMIT ?",
            (int(limite),),
        ).fetchall()
    return [dict(f) for f in filas]


def obtener_comandos(limite=30):
    with _conectar() as conn:
        filas = conn.execute(
            "SELECT * FROM comandos_ejecutados ORDER BY id DESC LIMIT ?",
            (int(limite),),
        ).fetchall()
    return [dict(f) for f in filas]


def obtener_resumen():
    """Devuelve estadisticas historicas y la ultima lectura registrada."""
    with _conectar() as conn:
        est = conn.execute(
            """
            SELECT
                COUNT(*) AS total_lecturas,
                ROUND(MIN(temperatura_c), 2) AS temp_min_c,
                ROUND(MAX(temperatura_c), 2) AS temp_max_c,
                ROUND(AVG(temperatura_c), 2) AS temp_promedio_c,
                ROUND(AVG(humedad_pct), 2) AS hum_promedio_pct,
                ROUND(AVG(respaldo_pct), 2) AS respaldo_promedio_pct
            FROM lecturas_sensores
            """
        ).fetchone()
        ultima = conn.execute(
            "SELECT * FROM lecturas_sensores ORDER BY id DESC LIMIT 1"
        ).fetchone()
        total_eventos = conn.execute(
            "SELECT COUNT(*) AS n FROM eventos_sistema"
        ).fetchone()["n"]
        total_comandos = conn.execute(
            "SELECT COUNT(*) AS n FROM comandos_ejecutados"
        ).fetchone()["n"]

    return {
        "estadisticas": dict(est) if est else {},
        "total_lecturas": est["total_lecturas"] if est else 0,
        "ultima_lectura": dict(ultima) if ultima else None,
        "total_eventos": total_eventos,
        "total_comandos": total_comandos,
    }

-- ============================================================================
-- BioFrio Guard - Escenario 4: Cadena de Frio Farmaceutica y Registro de Biologicos
-- Script 01: Creacion de tablas e indices para almacenamiento local en SQLite
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Tabla principal de lecturas ambientales y estado fisico de la camara
CREATE TABLE IF NOT EXISTS lecturas_sensores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo_id TEXT NOT NULL,
    temperatura_c REAL NOT NULL,
    humedad_pct REAL NOT NULL,
    luz_pct REAL NOT NULL,
    respaldo_pct REAL NOT NULL,
    puerta_abierta INTEGER NOT NULL DEFAULT 0,
    compresor_activo INTEGER NOT NULL DEFAULT 0,
    cerrojo_cerrado INTEGER NOT NULL DEFAULT 1,
    estado_sistema TEXT NOT NULL,
    marca_tiempo_dispositivo TEXT NOT NULL,
    creado_en TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- 2. Tabla de eventos e interrupciones (apertura de puerta, alertas termicas, etc.)
CREATE TABLE IF NOT EXISTS eventos_sistema (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo_id TEXT NOT NULL,
    tipo_evento TEXT NOT NULL,
    severidad TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    valor_referencia TEXT,
    marca_tiempo_dispositivo TEXT NOT NULL,
    creado_en TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- 3. Tabla de auditoria de comandos enviados desde el panel local o la nube
CREATE TABLE IF NOT EXISTS comandos_ejecutados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo_id TEXT NOT NULL,
    comando TEXT NOT NULL,
    parametro TEXT DEFAULT '',
    origen TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'ENVIADO',
    marca_tiempo TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    confirmado_en TEXT
);

-- Indices para acelerar consultas historicas y filtrados
CREATE INDEX IF NOT EXISTS idx_lecturas_tiempo
    ON lecturas_sensores (creado_en DESC, dispositivo_id);

CREATE INDEX IF NOT EXISTS idx_lecturas_estado
    ON lecturas_sensores (estado_sistema);

CREATE INDEX IF NOT EXISTS idx_eventos_tipo_severidad
    ON eventos_sistema (tipo_evento, severidad, creado_en DESC);

CREATE INDEX IF NOT EXISTS idx_comandos_estado_tiempo
    ON comandos_ejecutados (estado, marca_tiempo DESC);

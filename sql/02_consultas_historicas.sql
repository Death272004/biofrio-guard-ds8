-- ============================================================================
-- BioFrio Guard - Escenario 4: Cadena de Frio Farmaceutica y Registro de Biologicos
-- Script 02: Consultas SQL para recuperar historicos y auditoria de cadena de frio
-- ============================================================================

-- 1. Ultimas 50 lecturas registradas con estado de actuadores y marca de tiempo
SELECT
    id,
    dispositivo_id,
    temperatura_c,
    humedad_pct,
    luz_pct,
    respaldo_pct,
    puerta_abierta,
    compresor_activo,
    cerrojo_cerrado,
    estado_sistema,
    marca_tiempo_dispositivo,
    creado_en
FROM lecturas_sensores
ORDER BY id DESC
LIMIT 50;

-- 2. Resumen estadistico global (minima, maxima y promedio de temperatura y humedad)
SELECT
    COUNT(*) AS total_lecturas,
    ROUND(MIN(temperatura_c), 2) AS temp_min_c,
    ROUND(MAX(temperatura_c), 2) AS temp_max_c,
    ROUND(AVG(temperatura_c), 2) AS temp_promedio_c,
    ROUND(MIN(humedad_pct), 2) AS hum_min_pct,
    ROUND(MAX(humedad_pct), 2) AS hum_max_pct,
    ROUND(AVG(humedad_pct), 2) AS hum_promedio_pct,
    ROUND(AVG(respaldo_pct), 2) AS respaldo_promedio_pct
FROM lecturas_sensores;

-- 3. Historial de lecturas fuera del rango seguro de biologicos (2.0 C a 8.0 C)
SELECT
    id,
    dispositivo_id,
    temperatura_c,
    humedad_pct,
    estado_sistema,
    marca_tiempo_dispositivo
FROM lecturas_sensores
WHERE temperatura_c < 2.0 OR temperatura_c > 8.0
ORDER BY id DESC;

-- 4. Historial de aperturas de puerta e interrupciones criticas detectadas
SELECT
    id,
    dispositivo_id,
    tipo_evento,
    severidad,
    descripcion,
    valor_referencia,
    marca_tiempo_dispositivo,
    creado_en
FROM eventos_sistema
WHERE tipo_evento LIKE '%PUERTA%' OR severidad IN ('ALTA', 'CRITICA')
ORDER BY id DESC
LIMIT 50;

-- 5. Historial completo de comandos remotos enviados y su confirmacion
SELECT
    id,
    dispositivo_id,
    comando,
    parametro,
    origen,
    estado,
    marca_tiempo,
    confirmado_en
FROM comandos_ejecutados
ORDER BY id DESC
LIMIT 50;

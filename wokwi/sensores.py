# ============================================================================
# BioFrio Guard - Modulo de lectura de sensores reales e interrupcion PIR
# ============================================================================

import dht
from machine import ADC, Pin

import config_dispositivo as cfg


class GestorSensores:
    """Agrupa los 4 sensores reales de la camara de biologicos en el circuito."""

    def __init__(self):
        self.dht_sensor = dht.DHT22(Pin(cfg.PIN_DHT))
        self.adc_luz = ADC(Pin(cfg.PIN_LDR_ADC))
        self.adc_respaldo = ADC(Pin(cfg.PIN_POT_ADC))
        self.pin_pir = Pin(cfg.PIN_PIR_IRQ, Pin.IN)

        # Estado gestionado por la interrupcion de hardware del sensor PIR
        self.puerta_abierta = bool(self.pin_pir.value())
        self.evento_pir_pendiente = False
        self.ultimo_estado_pir = self.puerta_abierta
        self.conteo_interrupciones = 0

        # Ultimos valores validos del DHT22 (respaldo si un ciclo I/O falla)
        self.ultima_temp = 4.5
        self.ultima_hum = 48.0

        self.pin_pir.irq(
            trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING,
            handler=self._manejar_irq_pir,
        )

    def _manejar_irq_pir(self, pin):
        """Rutina rapida de interrupcion al abrir o cerrar la puerta."""
        nuevo_estado = bool(pin.value())
        self.puerta_abierta = nuevo_estado
        self.ultimo_estado_pir = nuevo_estado
        self.conteo_interrupciones += 1
        self.evento_pir_pendiente = True

    def consumir_evento_puerta(self):
        """Devuelve (hubo_cambio, puerta_abierta) limpiando la bandera."""
        if not self.evento_pir_pendiente:
            return False, self.puerta_abierta
        self.evento_pir_pendiente = False
        return True, self.puerta_abierta

    def leer_todo(self):
        """Lee temperatura, humedad, luz interna y nivel de bateria UPS del circuito."""
        try:
            self.dht_sensor.measure()
            self.ultima_temp = round(float(self.dht_sensor.temperature()), 2)
            self.ultima_hum = round(float(self.dht_sensor.humidity()), 2)
        except OSError:
            pass

        # En el modulo LDR de Wokwi mayor iluminacion reduce la resistencia y el voltaje AO
        crudo_luz = self.adc_luz.read_u16()
        luz_pct = round((1.0 - (crudo_luz / 65535.0)) * 100.0, 1)
        if luz_pct < 0.0:
            luz_pct = 0.0
        elif luz_pct > 100.0:
            luz_pct = 100.0

        crudo_pot = self.adc_respaldo.read_u16()
        respaldo_pct = round((crudo_pot / 65535.0) * 100.0, 1)

        return {
            "temperatura_c": self.ultima_temp,
            "humedad_pct": self.ultima_hum,
            "luz_pct": luz_pct,
            "respaldo_pct": respaldo_pct,
            "puerta_abierta": bool(self.puerta_abierta),
            "interrupciones": self.conteo_interrupciones,
        }

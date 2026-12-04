# ============================================================================
# BioFrio Guard - Modulo de control de los 5 actuadores del sistema
# ============================================================================

from machine import Pin, PWM, SoftI2C

import config_dispositivo as cfg
from lcd_i2c import PantallaLCD


class GestorActuadores:
    """Controla LCD I2C, LED RGB, Buzzer PWM, Rele de frio y Servomotor."""

    def __init__(self):
        # 1. Pantalla LCD 16x2 por I2C
        self.i2c = SoftI2C(
            scl=Pin(cfg.PIN_I2C_SCL),
            sda=Pin(cfg.PIN_I2C_SDA),
            freq=cfg.I2C_FRECUENCIA,
        )
        self.lcd = PantallaLCD(self.i2c, cfg.I2C_DIRECCION_LCD)

        # 2. LED RGB de estado (catodo comun)
        self.led_r = Pin(cfg.PIN_RGB_R, Pin.OUT)
        self.led_g = Pin(cfg.PIN_RGB_G, Pin.OUT)
        self.led_b = Pin(cfg.PIN_RGB_B, Pin.OUT)

        # 3. Buzzer piezoelectrico PWM
        self.buzzer = PWM(Pin(cfg.PIN_BUZZER))
        self.buzzer.duty_u16(0)

        # 4. Modulo rele industrial (compresor de frio)
        self.rele = Pin(cfg.PIN_RELAY, Pin.OUT)
        self.compresor_activo = False
        self.rele.value(0)

        # 5. Servomotor PWM (cerrojo termico / compuerta)
        self.servo = PWM(Pin(cfg.PIN_SERVO))
        self.servo.freq(50)
        self.cerrojo_cerrado = True
        self._mover_servo(cerrado=True)

        # Modos, umbrales dinamicos y control manual remoto
        self.umbrales = {
            "temp_min": cfg.TEMP_MIN_SEGURA,
            "temp_max": cfg.TEMP_MAX_SEGURA,
            "hum_max": cfg.HUMEDAD_MAX_SEGURA,
            "luz_max": cfg.LUZ_ALERTA_PCT,
            "ups_min": cfg.RESPALDO_MIN_PCT,
        }
        self.modo_automatico = True
        self.alarma_silenciada = False
        self.modo_prueba_alarma = False
        self.color_manual = None
        self.mensaje_lcd_fijo = None
        self._pulso_alarma = False
        self.estado_actual = "INICIANDO"

        self._fijar_color_rgb(0, 1, 0)
        self.lcd.escribir_linea(0, "BioFrio Guard")
        self.lcd.escribir_linea(1, "Iniciando...")

    def _fijar_color_rgb(self, r, g, b):
        self.led_r.value(1 if r else 0)
        self.led_g.value(1 if g else 0)
        self.led_b.value(1 if b else 0)

    def _mover_servo(self, cerrado):
        # 90 grados = cerrado/sellado (4915), 0 grados = abierto (1800)
        self.cerrojo_cerrado = bool(cerrado)
        ciclo = 4915 if self.cerrojo_cerrado else 1800
        self.servo.duty_u16(ciclo)

    def _fijar_compresor(self, encendido):
        self.compresor_activo = bool(encendido)
        self.rele.value(1 if self.compresor_activo else 0)

    def silenciar_buzzer(self):
        self.buzzer.duty_u16(0)

    def actualizar_alarma(self, nivel):
        """Modula el sonido de alerta sin bloquear el flujo principal."""
        if self.alarma_silenciada or nivel == "NORMAL":
            self.buzzer.duty_u16(0)
            return

        self._pulso_alarma = not self._pulso_alarma
        if nivel == "CRITICA":
            self.buzzer.freq(2200)
            self.buzzer.duty_u16(30000 if self._pulso_alarma else 0)
        elif nivel == "ADVERTENCIA":
            self.buzzer.freq(1400)
            self.buzzer.duty_u16(18000 if self._pulso_alarma else 0)

    def aplicar_control_autonomo(self, lectura):
        """Evalua reglas de cadena de frio y actualiza actuadores."""
        temp = lectura["temperatura_c"]
        hum = lectura["humedad_pct"]
        luz = lectura["luz_pct"]
        respaldo = lectura["respaldo_pct"]
        puerta = lectura["puerta_abierta"]

        # Control del compresor en modo automatico (con histeresis)
        if self.modo_automatico:
            if temp >= cfg.TEMP_ENCENDER_COMPRESOR:
                self._fijar_compresor(True)
            elif temp <= cfg.TEMP_APAGAR_COMPRESOR:
                self._fijar_compresor(False)

        t_min = self.umbrales["temp_min"]
        t_max = self.umbrales["temp_max"]
        h_max = self.umbrales["hum_max"]
        l_max = self.umbrales["luz_max"]
        u_min = self.umbrales["ups_min"]

        # Clasificacion del estado sanitario de la camara
        if self.modo_prueba_alarma:
            self.estado_actual = "PRUEBA_ALARMA"
            if self.color_manual is None:
                self._fijar_color_rgb(1, 0, 0)
            self.actualizar_alarma("CRITICA")
        elif temp > t_max:
            self.estado_actual = "CRITICA_CALOR"
            if self.color_manual is None:
                self._fijar_color_rgb(1, 0, 0)  # Rojo
            self.actualizar_alarma("CRITICA")
        elif temp < t_min:
            self.estado_actual = "CRITICA_FRIO"
            if self.color_manual is None:
                self._fijar_color_rgb(0, 0, 1)  # Azul
            self.actualizar_alarma("CRITICA")
        elif puerta or luz >= l_max or respaldo <= u_min or hum > h_max:
            self.estado_actual = "ALERTA_PREVENTIVA"
            if self.color_manual is None:
                self._fijar_color_rgb(1, 1, 0)  # Amarillo
            self.actualizar_alarma("ADVERTENCIA")
        else:
            self.estado_actual = "OPTIMO_2_8C"
            self.alarma_silenciada = False
            if self.color_manual is None:
                self._fijar_color_rgb(0, 1, 0)  # Verde
            self.actualizar_alarma("NORMAL")

        if self.color_manual is not None:
            self._fijar_color_rgb(*self.color_manual)

        # Si hay alerta por calor critico y esta en modo auto, asegurar compuerta cerrada
        if self.modo_automatico and self.estado_actual == "CRITICA_CALOR":
            self._mover_servo(cerrado=True)

        return self.estado_actual

    def ejecutar_comando(self, comando, parametro=None):
        """Aplica comandos recibidos desde el panel local o desde la nube."""
        cmd = str(comando).strip().upper()
        if cmd == "ACTIVAR_COMPRESOR":
            self.modo_automatico = False
            self._fijar_compresor(True)
            return True, "Compresor encendido manualmente"
        if cmd == "APAGAR_COMPRESOR":
            self.modo_automatico = False
            self._fijar_compresor(False)
            return True, "Compresor apagado manualmente"
        if cmd == "BLOQUEAR_PUERTA":
            self._mover_servo(cerrado=True)
            return True, "Cerrojo termico bloqueado"
        if cmd == "ABRIR_PUERTA":
            self.modo_automatico = False
            self._mover_servo(cerrado=False)
            return True, "Cerrojo termico abierto"
        if cmd == "SILENCIAR_ALARMA":
            self.alarma_silenciada = True
            self.modo_prueba_alarma = False
            self.silenciar_buzzer()
            return True, "Alarma acustica silenciada"
        if cmd == "PROBAR_ALARMA":
            self.modo_prueba_alarma = True
            self.alarma_silenciada = False
            self._fijar_color_rgb(1, 0, 0)
            self.actualizar_alarma("CRITICA")
            return True, "Prueba de alarma activada"
        if cmd == "REACTIVAR_ALARMA":
            self.alarma_silenciada = False
            self.modo_prueba_alarma = False
            return True, "Alarma reactivada"
        if cmd == "COLOR_LED":
            mapa = {
                "VERDE": (0, 1, 0),
                "AMARILLO": (1, 1, 0),
                "ROJO": (1, 0, 0),
                "AZUL": (0, 0, 1),
            }
            nombre = str(parametro or "VERDE").strip().upper()
            if nombre in mapa:
                self.modo_automatico = False
                self.color_manual = mapa[nombre]
                self._fijar_color_rgb(*self.color_manual)
                return True, "LED RGB fijado en " + nombre
            return False, "Color RGB invalido: " + nombre
        if cmd == "MENSAJE_LCD":
            if isinstance(parametro, dict):
                l1 = str(parametro.get("linea1", ""))[:16]
                l2 = str(parametro.get("linea2", ""))[:16]
            else:
                partes = str(parametro or "").split("|", 1)
                l1 = partes[0][:16]
                l2 = partes[1][:16] if len(partes) > 1 else ""
            if l1 or l2:
                self.mensaje_lcd_fijo = (l1, l2)
                self.lcd.escribir_linea(0, l1)
                self.lcd.escribir_linea(1, l2)
                return True, "Mensaje mostrado en LCD"
            self.mensaje_lcd_fijo = None
            return True, "Pantalla LCD restaurada"
        if cmd == "AJUSTAR_UMBRALES" and isinstance(parametro, dict):
            for clave in ("temp_min", "temp_max", "hum_max", "luz_max", "ups_min"):
                if clave in parametro:
                    self.umbrales[clave] = float(parametro[clave])
            return True, "Umbrales actualizados"
        if cmd == "MODO_AUTO":
            self.modo_automatico = True
            self.alarma_silenciada = False
            self.modo_prueba_alarma = False
            self.color_manual = None
            self.mensaje_lcd_fijo = None
            return True, "Control automatico restaurado"
        return False, "Comando desconocido: " + cmd

    def refrescar_lcd(self, lectura, pagina=0, mqtt_ok=False):
        """Muestra datos clave en la pantalla 16x2 alternando dos vistas."""
        if self.mensaje_lcd_fijo is not None:
            self.lcd.escribir_linea(0, self.mensaje_lcd_fijo[0])
            self.lcd.escribir_linea(1, self.mensaje_lcd_fijo[1])
            return

        temp = lectura["temperatura_c"]
        hum = lectura["humedad_pct"]
        comp = "ON" if self.compresor_activo else "OFF"
        red = "MQ+" if mqtt_ok else "LOC"

        if pagina % 2 == 0:
            l0 = "T:{:.1f}C H:{:.0f}%".format(temp, hum)
            l1 = "C:{} {} {}".format(
                comp,
                "ABRT" if lectura["puerta_abierta"] else "CERR",
                red,
            )
        else:
            l0 = "L:{:.0f}% UPS:{:.0f}%".format(
                lectura["luz_pct"], lectura["respaldo_pct"]
            )
            l1 = self.estado_actual[:16]

        self.lcd.escribir_linea(0, l0)
        self.lcd.escribir_linea(1, l1)

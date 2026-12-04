# ============================================================================
# BioFrio Guard - Controlador basico para pantalla LCD 16x2 con modulo I2C
# ============================================================================

import time


class PantallaLCD:
    """Driver compacto para expansor PCF8574 (direccion tipica 0x27)."""

    MASK_RS = 0x01
    MASK_E = 0x04
    MASK_BACKLIGHT = 0x08

    def __init__(self, i2c, direccion=0x27):
        self.i2c = i2c
        self.direccion = direccion
        self.disponible = False
        self._ultima_l0 = ""
        self._ultima_l1 = ""
        self.inicializar()

    def _escribir_byte(self, dato):
        if not self.i2c:
            return
        self.i2c.writeto(self.direccion, bytes([dato | self.MASK_BACKLIGHT]))

    def _pulsar_enable(self, dato):
        self._escribir_byte(dato | self.MASK_E)
        time.sleep_us(50)
        self._escribir_byte(dato & ~self.MASK_E)
        time.sleep_us(50)

    def _enviar_4bits(self, nibble, modo=0):
        valor = (nibble & 0xF0) | modo
        self._escribir_byte(valor)
        self._pulsar_enable(valor)

    def _comando(self, cmd):
        self._enviar_4bits(cmd & 0xF0, 0)
        self._enviar_4bits((cmd << 4) & 0xF0, 0)
        if cmd <= 0x03:
            time.sleep_ms(2)

    def _caracter(self, codigo):
        self._enviar_4bits(codigo & 0xF0, self.MASK_RS)
        self._enviar_4bits((codigo << 4) & 0xF0, self.MASK_RS)

    def inicializar(self):
        """Detecta la pantalla en el bus I2C y realiza la secuencia HD44780."""
        try:
            encontrados = self.i2c.scan()
            if self.direccion not in encontrados and encontrados:
                self.direccion = encontrados[0]
            if not encontrados:
                self.disponible = False
                return False

            time.sleep_ms(20)
            self._enviar_4bits(0x30)
            time.sleep_ms(5)
            self._enviar_4bits(0x30)
            time.sleep_ms(1)
            self._enviar_4bits(0x30)
            self._enviar_4bits(0x20)  # Modo 4 bits

            self._comando(0x28)  # 2 lineas, matriz 5x8
            self._comando(0x0C)  # Pantalla encendida, cursor apagado
            self._comando(0x06)  # Avance automatico del cursor
            self.limpiar()
            self.disponible = True
            return True
        except Exception:
            self.disponible = False
            return False

    def limpiar(self):
        if not self.disponible:
            return
        try:
            self._comando(0x01)
            self._ultima_l0 = ""
            self._ultima_l1 = ""
        except Exception:
            self.disponible = False

    def escribir_linea(self, fila, texto):
        """Escribe hasta 16 caracteres en la fila 0 o 1 evitando parpadeos."""
        if not self.disponible:
            return
        ajustado = (texto + "                ")[:16]
        if fila == 0 and ajustado == self._ultima_l0:
            return
        if fila == 1 and ajustado == self._ultima_l1:
            return
        try:
            direccion_ddram = 0x80 if fila == 0 else 0xC0
            self._comando(direccion_ddram)
            for ch in ajustado:
                self._caracter(ord(ch))
            if fila == 0:
                self._ultima_l0 = ajustado
            else:
                self._ultima_l1 = ajustado
        except Exception:
            self.disponible = False

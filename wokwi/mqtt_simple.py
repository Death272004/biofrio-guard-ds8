# ============================================================================
# BioFrio Guard - Cliente MQTT 3.1.1 ligero para MicroPython (sin dependencias)
# ============================================================================

import struct
import usocket as socket


def _codificar_texto(texto):
    datos = texto.encode("utf-8") if isinstance(texto, str) else texto
    return struct.pack("!H", len(datos)) + datos


def _codificar_largo_restante(largo):
    salida = bytearray()
    while True:
        byte = largo % 128
        largo //= 128
        if largo > 0:
            byte |= 0x80
        salida.append(byte)
        if largo == 0:
            break
    return bytes(salida)


class ClienteMQTT:
    """Implementacion basica y estable de MQTT 3.1.1 sobre TCP."""

    def __init__(self, client_id, server, port=1883, keepalive=60):
        self.client_id = client_id
        self.server = server
        self.port = port
        self.keepalive = keepalive
        self.sock = None
        self.callback = None
        self._packet_id = 1

    def set_callback(self, fn):
        self.callback = fn

    def _leer_exacto(self, n):
        buffer = b""
        while len(buffer) < n:
            trozo = self.sock.recv(n - len(buffer))
            if not trozo:
                raise OSError("Conexion cerrada por el broker")
            buffer += trozo
        return buffer

    def _leer_largo_restante(self):
        multiplicador = 1
        valor = 0
        while True:
            byte = self._leer_exacto(1)[0]
            valor += (byte & 0x7F) * multiplicador
            if (byte & 0x80) == 0:
                return valor
            multiplicador *= 128

    def connect(self):
        addr = socket.getaddrinfo(self.server, self.port)[0][-1]
        self.sock = socket.socket()
        self.sock.settimeout(5.0)
        self.sock.connect(addr)

        # Paquete CONNECT MQTT 3.1.1
        variable_header = (
            b"\x00\x04MQTT"
            + b"\x04"       # Nivel de protocolo 4 (3.1.1)
            + b"\x02"       # Clean session = 1
            + struct.pack("!H", self.keepalive)
        )
        payload = _codificar_texto(self.client_id)
        restante = _codificar_largo_restante(len(variable_header) + len(payload))
        self.sock.sendall(b"\x10" + restante + variable_header + payload)

        resp = self._leer_exacto(4)
        if resp[0] != 0x20 or resp[3] != 0:
            raise OSError("Broker rechazo la conexion MQTT")
        self.sock.settimeout(0.05)

    def publish(self, topic, msg, retain=False):
        if not self.sock:
            raise OSError("MQTT no conectado")
        topic_b = topic.encode("utf-8") if isinstance(topic, str) else topic
        msg_b = msg.encode("utf-8") if isinstance(msg, str) else msg
        encabezado = 0x30 | (0x01 if retain else 0x00)
        cuerpo = struct.pack("!H", len(topic_b)) + topic_b + msg_b
        paquete = bytes([encabezado]) + _codificar_largo_restante(len(cuerpo)) + cuerpo
        self.sock.sendall(paquete)

    def subscribe(self, topic):
        if not self.sock:
            raise OSError("MQTT no conectado")
        self._packet_id = (self._packet_id + 1) % 65535 or 1
        cuerpo = (
            struct.pack("!H", self._packet_id)
            + _codificar_texto(topic)
            + b"\x00"  # QoS 0
        )
        paquete = b"\x82" + _codificar_largo_restante(len(cuerpo)) + cuerpo
        self.sock.sendall(paquete)

    def ping(self):
        if self.sock:
            self.sock.sendall(b"\xC0\x00")

    def check_msg(self):
        """Revisa sin bloquear si llego un mensaje o respuesta del broker."""
        if not self.sock:
            return None
        try:
            self.sock.settimeout(0.02)
            cabecera = self.sock.recv(1)
        except OSError:
            return None

        if not cabecera:
            raise OSError("Broker cerro la sesion")

        tipo = cabecera[0] & 0xF0
        self.sock.settimeout(1.0)
        largo = self._leer_largo_restante()
        datos = self._leer_exacto(largo) if largo > 0 else b""
        self.sock.settimeout(0.05)

        if tipo == 0x30 and len(datos) >= 2:  # PUBLISH entrante
            t_len = struct.unpack("!H", datos[0:2])[0]
            topic = datos[2 : 2 + t_len].decode("utf-8")
            inicio_msg = 2 + t_len
            if cabecera[0] & 0x06:  # QoS > 0 trae packet_id
                inicio_msg += 2
            mensaje = datos[inicio_msg:]
            if self.callback:
                self.callback(topic, mensaje)
            return topic
        return None

    def disconnect(self):
        if self.sock:
            try:
                self.sock.sendall(b"\xE0\x00")
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

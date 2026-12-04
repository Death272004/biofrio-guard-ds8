# ============================================================================
# BioFrio Guard - Cliente MQTT basico (usa paho-mqtt o socket estandar TCP)
# ============================================================================

import json
import socket
import struct
import threading
import time

try:
    import paho.mqtt.client as paho_mqtt
except ImportError:
    paho_mqtt = None

import config


def _codificar_texto(texto):
    b = texto.encode("utf-8")
    return struct.pack("!H", len(b)) + b


def _codificar_largo(n):
    out = bytearray()
    while True:
        byte = n % 128
        n //= 128
        if n > 0:
            byte |= 0x80
        out.append(byte)
        if n == 0:
            break
    return bytes(out)


class _ClienteSocketMQTT:
    """Respaldo ligero MQTT 3.1.1 con la libreria estandar de Python."""

    def __init__(self, broker, port, client_id, al_mensaje):
        self.broker = broker
        self.port = port
        self.client_id = client_id
        self.al_mensaje = al_mensaje
        self.sock = None
        self.lock = threading.Lock()
        self.packet_id = 1

    def conectar(self):
        s = socket.create_connection((self.broker, self.port), timeout=5)
        vh = b"\x00\x04MQTT\x04\x02" + struct.pack("!H", 60)
        pl = _codificar_texto(self.client_id)
        s.sendall(b"\x10" + _codificar_largo(len(vh) + len(pl)) + vh + pl)
        resp = self._leer_exacto(s, 4)
        if resp[0] != 0x20 or resp[3] != 0:
            s.close()
            raise OSError("Broker rechazo CONNECT")
        s.settimeout(1.0)
        self.sock = s

    def _leer_exacto(self, s, n):
        buf = b""
        while len(buf) < n:
            trozo = s.recv(n - len(buf))
            if not trozo:
                raise OSError("Conexion cerrada")
            buf += trozo
        return buf

    def _leer_largo(self, s):
        mult, val = 1, 0
        while True:
            b = self._leer_exacto(s, 1)[0]
            val += (b & 0x7F) * mult
            if not (b & 0x80):
                return val
            mult *= 128

    def suscribir(self, topico):
        with self.lock:
            self.packet_id = (self.packet_id + 1) % 65535 or 1
            cuerpo = struct.pack("!H", self.packet_id) + _codificar_texto(topico) + b"\x00"
            self.sock.sendall(b"\x82" + _codificar_largo(len(cuerpo)) + cuerpo)

    def publicar(self, topico, texto):
        with self.lock:
            t = topico.encode("utf-8")
            m = texto.encode("utf-8")
            cuerpo = struct.pack("!H", len(t)) + t + m
            self.sock.sendall(b"\x30" + _codificar_largo(len(cuerpo)) + cuerpo)

    def ping(self):
        with self.lock:
            if self.sock:
                self.sock.sendall(b"\xC0\x00")

    def leer_uno(self):
        if not self.sock:
            return
        try:
            cab = self.sock.recv(1)
        except socket.timeout:
            return
        if not cab:
            raise OSError("Desconectado del broker")
        tipo = cab[0] & 0xF0
        largo = self._leer_largo(self.sock)
        datos = self._leer_exacto(self.sock, largo) if largo else b""
        if tipo == 0x30 and len(datos) >= 2:
            t_len = struct.unpack("!H", datos[:2])[0]
            topico = datos[2 : 2 + t_len].decode("utf-8", errors="ignore")
            inicio = 2 + t_len + (2 if (cab[0] & 0x06) else 0)
            texto = datos[inicio:].decode("utf-8", errors="ignore")
            self.al_mensaje(topico, texto)

    def cerrar(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


class PuenteMQTT:
    """Gestiona la conexion MQTT en segundo plano sin bloquear el servidor web."""

    def __init__(self, al_recibir_mensaje):
        self.al_recibir_mensaje = al_recibir_mensaje
        self.conectado = False
        self.modo = "paho-mqtt" if paho_mqtt is not None else "socket-estandar"
        self.ultimo_error = ""
        self._detener = False
        self._cliente_paho = None
        self._cliente_sock = None
        self._hilo = None

    def iniciar(self):
        if not config.MQTT_HABILITADO:
            self.ultimo_error = "MQTT deshabilitado por configuracion"
            return
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def _bucle(self):
        if paho_mqtt is not None:
            self._bucle_paho()
        else:
            self._bucle_socket()

    def _bucle_paho(self):
        cliente = paho_mqtt.Client(client_id=f"biofrio_backend_{int(time.time())}")

        def on_connect(cli, userdata, flags, rc):
            self.conectado = rc == 0
            if self.conectado:
                self.ultimo_error = ""
                cli.subscribe(config.TOPICO_LECTURAS)
                cli.subscribe(config.TOPICO_EVENTOS)
                cli.subscribe(config.TOPICO_ACK)

        def on_disconnect(cli, userdata, rc):
            self.conectado = False

        def on_message(cli, userdata, msg):
            self.al_recibir_mensaje(msg.topic, msg.payload.decode("utf-8", errors="ignore"))

        cliente.on_connect = on_connect
        cliente.on_disconnect = on_disconnect
        cliente.on_message = on_message
        self._cliente_paho = cliente

        while not self._detener:
            try:
                cliente.connect(config.MQTT_BROKER, config.MQTT_PORT, keepalive=60)
                cliente.loop_forever()
            except Exception as err:
                self.conectado = False
                self.ultimo_error = str(err)
                time.sleep(5)

    def _bucle_socket(self):
        while not self._detener:
            cli = _ClienteSocketMQTT(
                config.MQTT_BROKER,
                config.MQTT_PORT,
                f"biofrio_backend_{int(time.time())}",
                self.al_recibir_mensaje,
            )
            try:
                cli.conectar()
                cli.suscribir(config.TOPICO_LECTURAS)
                cli.suscribir(config.TOPICO_EVENTOS)
                cli.suscribir(config.TOPICO_ACK)
                self._cliente_sock = cli
                self.conectado = True
                self.ultimo_error = ""
                ultimo_ping = time.time()
                while not self._detener:
                    cli.leer_uno()
                    if time.time() - ultimo_ping >= 30:
                        cli.ping()
                        ultimo_ping = time.time()
            except Exception as err:
                self.conectado = False
                self.ultimo_error = str(err)
                cli.cerrar()
                self._cliente_sock = None
                time.sleep(5)

    def publicar_comando(self, comando, parametro=""):
        paquete = json.dumps({"comando": comando, "parametro": parametro})
        try:
            if self._cliente_paho is not None and self.conectado:
                self._cliente_paho.publish(config.TOPICO_COMANDOS, paquete)
                return True
            if self._cliente_sock is not None and self.conectado:
                self._cliente_sock.publicar(config.TOPICO_COMANDOS, paquete)
                return True
        except Exception as err:
            self.ultimo_error = str(err)
            self.conectado = False
        return False

    def estado(self):
        return {
            "broker": f"{config.MQTT_BROKER}:{config.MQTT_PORT}",
            "conectado": self.conectado,
            "modo": self.modo,
            "ultimo_error": self.ultimo_error,
        }

    def detener(self):
        self._detener = True
        if self._cliente_paho:
            try:
                self._cliente_paho.disconnect()
            except Exception:
                pass
        if self._cliente_sock:
            self._cliente_sock.cerrar()

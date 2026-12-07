# ============================================================================
# BioFrio Guard - Orquestador principal Orientado a Eventos (Raspberry Pi Pico W)
# ============================================================================

import network
import time

try:
    import uasyncio as asyncio
except ImportError:
    import asyncio

try:
    import ujson as json
except ImportError:
    import json

import config_dispositivo as cfg
import almacenamiento_local as storage
from sensores import GestorSensores
from actuadores import GestorActuadores
from mqtt_simple import ClienteMQTT


class SistemaBioFrio:
    """Coordina lectura real, control autonomo, cola local y comunicacion MQTT."""

    def __init__(self):
        self.sensores = GestorSensores()
        self.actuadores = GestorActuadores()
        self.wlan = network.WLAN(network.STA_IF)
        self.mqtt = None
        self.mqtt_conectado = False
        self.pagina_lcd = 0
        self.ultima_lectura = self._construir_paquete(self.sensores.leer_todo(), "INICIANDO")
        self.estado_previo = "INICIANDO"
        self.cola_confirmaciones = []
        self.forzar_lectura_ahora = False
        self.publicar_ahora = True

    def _construir_paquete(self, lectura, estado):
        ts = storage.marca_tiempo_atomica()
        return {
            "dispositivo_id": cfg.DISPOSITIVO_ID,
            "temperatura_c": lectura["temperatura_c"],
            "humedad_pct": lectura["humedad_pct"],
            "luz_pct": lectura["luz_pct"],
            "respaldo_pct": lectura["respaldo_pct"],
            "puerta_abierta": lectura["puerta_abierta"],
            "compresor_activo": self.actuadores.compresor_activo,
            "cerrojo_cerrado": self.actuadores.cerrojo_cerrado,
            "modo_automatico": self.actuadores.modo_automatico,
            "alarma_silenciada": self.actuadores.alarma_silenciada,
            "alarma_prueba": self.actuadores.modo_prueba_alarma,
            "estado_sistema": estado,
            "marca_tiempo_dispositivo": ts["iso"],
            "ticks_ms": ts["ticks_ms"],
            "seq": ts["seq"],
        }

    def _publicar_o_encolar(self, topico, datos):
        if self.mqtt_conectado and self.mqtt is not None:
            try:
                self.mqtt.publish(topico, json.dumps(datos))
                return True
            except Exception as err:
                print("[MQTT] Error publicando:", err)
                self.mqtt_conectado = False
        storage.encolar_pendiente(topico, datos)
        return False

    def _registrar_evento(self, tipo_evento, severidad, descripcion, valor_ref=""):
        ts = storage.marca_tiempo_atomica()
        evento = {
            "dispositivo_id": cfg.DISPOSITIVO_ID,
            "tipo_evento": tipo_evento,
            "severidad": severidad,
            "descripcion": descripcion,
            "valor_referencia": str(valor_ref),
            "marca_tiempo_dispositivo": ts["iso"],
            "ticks_ms": ts["ticks_ms"],
            "seq": ts["seq"],
        }
        storage.guardar_en_bitacora("evento", evento)
        self._publicar_o_encolar(cfg.TOPICO_EVENTOS, evento)
        tipo_limpio = str(tipo_evento).replace("_", " ")
        desc_limpia = str(descripcion).replace("OPTIMO_2_8C", "OPTIMO 2-8C").replace("_", " ")
        print("[EVENTO]", severidad, tipo_limpio, "-", desc_limpia)

    def _al_recibir_comando_mqtt(self, topico, mensaje):
        try:
            texto = mensaje.decode("utf-8")
            datos = json.loads(texto) if texto.startswith("{") else {"comando": texto}
        except Exception:
            datos = {"comando": str(mensaje)}

        comando = str(datos.get("comando", "")).strip().upper()
        parametro = datos.get("parametro")

        if comando == "FORZAR_LECTURA":
            self.forzar_lectura_ahora = True
            self.publicar_ahora = True
            ok, detalle = True, "Lectura real inmediata solicitada"
        else:
            ok, detalle = self.actuadores.ejecutar_comando(comando, parametro)
            self.forzar_lectura_ahora = True
            self.publicar_ahora = True

        ts = storage.marca_tiempo_atomica()
        ack = {
            "dispositivo_id": cfg.DISPOSITIVO_ID,
            "comando": comando,
            "ejecutado": ok,
            "detalle": detalle,
            "marca_tiempo_dispositivo": ts["iso"],
        }
        self.cola_confirmaciones.append(ack)
        self._registrar_evento(
            "COMANDO_REMOTO",
            "ALTA" if comando == "PROBAR_ALARMA" else ("INFO" if ok else "ADVERTENCIA"),
            detalle,
            comando,
        )

    def _conectar_wifi_paso(self):
        if self.wlan.isconnected():
            return True
        try:
            self.wlan.active(True)
            self.wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
            for _ in range(15):
                if self.wlan.isconnected():
                    print("[WIFI] Conectado:", self.wlan.ifconfig())
                    storage.sincronizar_reloj_ntp()
                    return True
                time.sleep(0.2)
        except Exception as err:
            print("[WIFI] Esperando red:", err)
        return False

    def _conectar_mqtt(self):
        if self.mqtt_conectado:
            return True
        if not self._conectar_wifi_paso():
            return False
        try:
            cliente = ClienteMQTT(
                cfg.DISPOSITIVO_ID + "_" + str(time.ticks_ms()),
                cfg.MQTT_BROKER,
                cfg.MQTT_PORT,
            )
            cliente.set_callback(self._al_recibir_comando_mqtt)
            cliente.connect()
            cliente.subscribe(cfg.TOPICO_COMANDOS)
            self.mqtt = cliente
            self.mqtt_conectado = True
            self.publicar_ahora = True
            print("[MQTT] Conectado a", cfg.MQTT_BROKER)
            return True
        except Exception as err:
            print("[MQTT] Sin conexion:", err)
            self.mqtt_conectado = False
            return False

    async def tarea_vigilar_interrupciones(self):
        """Reacciona de inmediato a la interrupcion hardware del sensor PIR."""
        while True:
            cambio, abierta = self.sensores.consumir_evento_puerta()
            if cambio:
                self.ultima_lectura["puerta_abierta"] = abierta
                estado = self.actuadores.aplicar_control_autonomo(self.ultima_lectura)
                self.ultima_lectura = self._construir_paquete(self.ultima_lectura, estado)
                self.publicar_ahora = True
                if abierta:
                    self._registrar_evento(
                        "PUERTA_ABIERTA_IRQ",
                        "ALTA",
                        "Apertura detectada por interrupcion de hardware PIR",
                        "ABIERTA",
                    )
                else:
                    self._registrar_evento(
                        "PUERTA_CERRADA_IRQ",
                        "INFO",
                        "Cierre de puerta detectado",
                        "CERRADA",
                    )
            await asyncio.sleep_ms(cfg.INTERVALO_IRQ_MS)

    async def tarea_sensores_y_control(self):
        """Mide sensores reales periodicamente y aplica control de cadena de frio."""
        while True:
            lectura = self.sensores.leer_todo()
            estado = self.actuadores.aplicar_control_autonomo(lectura)
            paquete = self._construir_paquete(lectura, estado)

            self.ultima_lectura = paquete
            storage.guardar_en_bitacora("lectura", paquete)

            if estado != self.estado_previo:
                severidad = "CRITICA" if ("CRITICA" in estado or "PRUEBA" in estado) else (
                    "ALTA" if "ALERTA" in estado else "INFO"
                )
                self._registrar_evento(
                    "CAMBIO_ESTADO_TERMICO",
                    severidad,
                    "Estado cambiado a " + estado,
                    lectura["temperatura_c"],
                )
                self.estado_previo = estado
                self.publicar_ahora = True

            await asyncio.sleep(0)
            for _ in range(cfg.INTERVALO_SENSORES_S * 4):
                if self.forzar_lectura_ahora:
                    self.forzar_lectura_ahora = False
                    break
                await asyncio.sleep_ms(250)

    async def tarea_pantalla_lcd(self):
        """Actualiza la pantalla local 16x2 cada segundo."""
        while True:
            self.actuadores.refrescar_lcd(
                self.ultima_lectura,
                self.pagina_lcd,
                self.mqtt_conectado,
            )
            self.pagina_lcd += 1
            await asyncio.sleep(cfg.INTERVALO_LCD_S)

    async def tarea_comunicacion_mqtt(self):
        """Gestiona MQTT, envia telemetria real, procesa comandos y vacia cola."""
        ciclos = 0
        while True:
            if not self.mqtt_conectado:
                self._conectar_mqtt()

            if self.mqtt_conectado and self.mqtt is not None:
                try:
                    # Procesar comandos entrantes desde el dashboard/nube cada 0.5s
                    for _ in range(4):
                        if self.mqtt.check_msg() is None:
                            break

                    # Enviar confirmaciones pendientes de comandos
                    while self.cola_confirmaciones:
                        ack = self.cola_confirmaciones.pop(0)
                        self.mqtt.publish(cfg.TOPICO_ACK, json.dumps(ack))

                    # Reenviar datos guardados durante desconexiones
                    pendientes = storage.obtener_pendientes()
                    enviados = 0
                    for item in pendientes[:10]:
                        self.mqtt.publish(item["topico"], json.dumps(item["datos"]))
                        enviados += 1
                    if enviados > 0:
                        storage.limpiar_pendientes_hasta(enviados)

                    # Publicar telemetria real cada 4s (8 ciclos de 0.5s) o al instante si hubo cambio/comando
                    if self.publicar_ahora or (ciclos % 8 == 0):
                        self.publicar_ahora = False
                        self._publicar_o_encolar(cfg.TOPICO_LECTURAS, self.ultima_lectura)

                    if ciclos % 60 == 0:
                        self.mqtt.ping()
                except Exception as err:
                    print("[MQTT] Desconexion detectada:", err)
                    self.mqtt_conectado = False
                    if self.mqtt:
                        self.mqtt.disconnect()
                        self.mqtt = None
            else:
                if ciclos % 8 == 0:
                    storage.encolar_pendiente(cfg.TOPICO_LECTURAS, self.ultima_lectura)

            ciclos += 1
            await asyncio.sleep_ms(500)

    async def iniciar(self):
        print("=== BioFrio Guard iniciado en Raspberry Pi Pico W ===")
        self._registrar_evento(
            "ARRANQUE_SISTEMA",
            "INFO",
            "Sistema BioFrio Guard inicializado correctamente",
            cfg.DISPOSITIVO_ID,
        )
        await asyncio.gather(
            self.tarea_vigilar_interrupciones(),
            self.tarea_sensores_y_control(),
            self.tarea_pantalla_lcd(),
            self.tarea_comunicacion_mqtt(),
        )


def main():
    sistema = SistemaBioFrio()
    asyncio.run(sistema.iniciar())


if __name__ == "__main__":
    main()

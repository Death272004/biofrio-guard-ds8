# Historia y Guía de Creación de BioFrío Guard

> Este documento cuenta, paso a paso y en palabras sencillas, cómo nació y cómo armamos **BioFrío Guard**, nuestro sistema para cuidar una nevera de vacunas y medicinas delicadas. Aquí no vas a encontrar palabras complicadas ni lenguaje rebuscado: está pensado para que cualquier persona entienda cómo funciona y para que sea súper fácil explicarlo en la presentación oral.

---

## 1. ¿Qué proyecto elegimos y por qué?

Entre las cinco opciones del trabajo final, elegimos la **opción 4: Cadena de Frío Farmacéutica y Registro de Biológicos**, y lo bautizamos **BioFrío Guard**.

La razón fue muy práctica: todos entendemos lo importante que es mantener las vacunas y ciertos medicamentos bien fríos. Si la nevera donde se guardan sube de **8 grados** o baja de **2 grados**, si alguien deja la puerta abierta, si entra demasiada luz o si la batería de respaldo se está quedando vacía, las medicinas se pueden dañar y perder.

Por eso quisimos construir un vigilante automático que:
- Mida todo lo que pasa dentro de la nevera en tiempo real.
- Reaccione solo al instante si algo sale mal, incluso si se cae el internet.
- Guarde un cuaderno con fecha y hora de todo lo que ocurrió.
- Nos permita ver lo que pasa desde una pantalla en la computadora o en internet, y mandar órdenes de regreso a distancia.

---

## 2. Cómo ordenamos el circuito como si fuera una placa madre

Antes de tirar un solo cable, nos propusimos una regla estricta: **el circuito tenía que verse tan limpio y ordenado como la placa madre de una computadora**. Nada de cables enredados, nada de cables cruzándose unos con otros y ningún cable pasando por encima de ninguna pieza.

Para lograrlo, seguimos cuatro ideas muy sencillas:

1. **El cerebro en el centro**: Colocamos la plaquita principal (la Raspberry Pi Pico W) justo en el medio del tablero, igual que el procesador principal de una computadora.
2. **Un anillo exterior solo para la corriente**: En lugar de sacar muchos cables rojos por todos lados, trazamos un único camino rojo ordenado que rodea el borde de afuera del tablero (arriba, a la izquierda y a la derecha). Desde ese borde exterior, cada pieza toma su corriente con un desvío recto en ángulo de 90 grados, sin estorbarle a ningún otro cable.
3. **Dos zonas bien separadas**:
   - **Lado izquierdo**: Pusimos la pantalla informativa arriba, seguida en columna ordenada por el medidor de temperatura y humedad, el detector de movimiento de la puerta, el interruptor de fuerza del enfriador y el motorcito del seguro de la puerta.
   - **Lado derecho**: Pusimos la perilla que simula la batería de respaldo, el medidor de luz interna, la bocina de alarma y la luz de colores con sus tres resistencias alineadas en fila paralela, como si estuvieran soldadas de fábrica.
4. **Carriles propios con esquinas rectas**: Cada cable viaja por su propio carril horizontal o vertical, separado de los demás, como avenidas paralelas en un mapa. Además, hicimos un programita verificador que revisó matemáticamente cada esquina y cada línea hasta confirmar **cero cruces, cero cables montados uno sobre otro y cero cables encima de las piezas**.

Puedes ver cómo quedó el diseño ordenado en [circuito_placa_madre.png](file:///home/richard/Documents/Ds8/docs/capturas/circuito_placa_madre.png) y también su funcionamiento real en vivo dentro del simulador en [captura_wokwi_simulacion.png](file:///home/richard/Documents/Ds8/docs/capturas/captura_wokwi_simulacion.png).

---

## 3. Qué hace cada pieza (explicado en lenguaje de todos los días)

### Las 4 piezas que "sienten" lo que pasa adentro
1. **Medidor de temperatura y humedad**: Funciona como un termómetro digital de alta precisión dentro de la nevera. Vigila que siempre estemos entre 2 y 8 grados y que no haya exceso de humedad.
2. **Detector de movimiento en la puerta**: Actúa como un timbre automático. Apenas alguien abre la puerta o mete la mano, avisa al instante sin esperar su turno.
3. **Medidor de luz interna**: Muchas vacunas se estropean si les da mucha luz. Esta pieza avisa si se prendió una luz adentro o si la puerta quedó entreabierta dejando pasar claridad.
4. **Perilla de batería de respaldo**: Como las neveras médicas tienen una batería de emergencia por si se va la luz eléctrica, esta perilla nos permite simular cuánta carga queda (de 0 % a 100 %) y avisar antes de que se agote.

### Las 5 piezas que "actúan" para proteger las vacunas
1. **Pantalla de dos líneas**: Muestra en vivo la temperatura, la humedad, el porcentaje de luz, la batería restante, si la puerta está abierta y si el sistema está conectado.
2. **Luz de colores (semáforo)**: Permite saber de un solo vistazo cómo está todo:
   - **Verde**: Todo perfecto, entre 2 y 8 grados.
   - **Azul**: Demasiado frío (menos de 2 grados, riesgo de congelación).
   - **Amarillo**: Aviso preventivo (puerta abierta, mucha luz, humedad alta o batería baja).
   - **Rojo**: Peligro por calor (más de 8 grados).
3. **Bocina de alarma**: Emite un pitido suave cuando hay un aviso preventivo y un pitido más agudo y urgente si la temperatura se sale de peligro. Se puede silenciar desde la computadora o internet si ya estamos atendiendo el problema.
4. **Interruptor de fuerza del enfriador**: Simula el encendido y apagado automático del compresor de frío. Si la temperatura sube de 6.5 grados lo enciende, y cuando baja a 4 grados lo apaga para no gastar energía de más ni congelar las vacunas.
5. **Motorcito del seguro de la puerta**: Simula el cerrojo o compuerta de seguridad. Si hace demasiado calor afuera o alguien da la orden a distancia, gira para cerrar y proteger el interior.

---

## 4. Cómo organizamos el cerebro de la plaquita sin que se trabe

Si una plaquita hiciera todo en una sola fila larga (esperar a leer, luego esperar a enviar por internet, luego esperar a pintar la pantalla), se quedaría congelada y no notaría a tiempo si alguien abrió la puerta.

Por eso dividimos su trabajo en **partes pequeñas y separadas**, cada una en su propio archivo, funcionando en equipo por turnos rápidos:
- **Una guardia instantánea para la puerta**: Apenas se activa el detector de la puerta, el sistema se entera en una fracción de segundo, enciende la alerta y anota exactamente a qué hora ocurrió.
- **Un turno para revisar el ambiente y decidir**: Cada dos segundos revisa los cuatro medidores, decide si encender el enfriador, cambia el color del semáforo y revisa si debe sonar la alarma.
- **Un turno para refrescar la pantalla**: Cada segundo actualiza la pantallita para que la información siempre esté al día sin parpadear.
- **Una libreta de respaldo interna**: Todo lo que mide y cada alerta se anota con su fecha y hora exacta dentro de la propia memoria de la plaquita. Si en algún momento se cae el internet, no se pierde ni un solo dato: todo queda en fila esperando y se envía automáticamente apenas vuelve la conexión.
- **Un turno para conversar con internet**: Cada pocos segundos manda los reportes hacia afuera y revisa si le llegó alguna orden nueva (como encender el enfriador manualmente, abrir o cerrar el seguro o silenciar la alarma).

---

## 5. Cómo armamos el programa de la computadora (sencillo y al grano)

Queríamos que la parte que corre en la computadora fuera **fácil de leer, básica y sin complicaciones innecesarias**, pero que cumpliera absolutamente todo lo que pide el proyecto. La organizamos en cinco archivos cortos dentro de la carpeta `backend/`:

1. **`config.py` (La hoja de ajustes)**: Un solo lugar donde están los nombres de los canales de mensajes, dónde se guarda el archivo de datos, el número de puerto del panel web y el espacio para pegar las llaves de la cuenta en internet.
2. **`base_datos.py` (El cuaderno de registros)**: Contiene funciones cortas y directas para guardar y consultar tres listas ordenadas: todas las lecturas con fecha y hora, todos los eventos o alertas que ocurrieron, y todas las órdenes que se enviaron a la nevera junto con su confirmación.
3. **`cliente_mqtt.py` (El mensajero)**: Escucha en segundo plano los mensajes que manda la plaquita y también le envía de regreso las órdenes cuando pulsamos un botón. Lo hicimos tan práctico que funciona incluso si en la computadora no se ha instalado ninguna librería adicional.
4. **`nube_thingspeak.py` (El puente hacia internet)**: Cada vez que llegan datos nuevos, los sube al tablero en línea en **ThingSpeak** para ver gráficas desde cualquier lugar, y además revisa si alguien dejó una orden escrita desde la nube para mandársela a la plaquita. Si todavía no has puesto tu llave personal de ThingSpeak, simplemente trabaja en modo local sin dar ningún error.
5. **`estado_sistema.py`, `app.py` y `panel.html` (El tablero en vivo con datos 100% reales)**: Muestra en la pantalla de tu computadora (`http://localhost:8000`) únicamente lo que realmente está midiendo el circuito en ese momento, sin inventar números ni alertas falsas:
   - **Del circuito hacia el tablero**: Mientras el circuito no esté encendido en Wokwi, el tablero avisa claramente que está esperando conexión real y no dispara ninguna alerta falsa. Apenas enciendes el circuito y mueves la temperatura, la puerta, la luz o la batería en Wokwi, las mediciones y alertas reales aparecen en pantalla y se guardan en el cuaderno de registros.
   - **Del tablero hacia el circuito**: Desde aquí puedes **activar, silenciar o reactivar la alarma real del circuito (bocina y luz roja)**, encender o apagar el enfriador, cerrar o abrir el seguro de la puerta, cambiar el color de la luz indicadora, escribir mensajes en la pantallita de dos líneas y ajustar los límites de alerta directamente en la plaquita.

Puedes ver el tablero en [captura_dashboard_interactivo.png](file:///home/richard/Documents/Ds8/docs/capturas/captura_dashboard_interactivo.png).

---

## 6. Paso a paso para probarlo tú mismo (con un solo clic)

1. **Abrir todo de una vez con el ejecutable**:
   - Haz doble clic o ejecuta [BioFrio_Guard](file:///home/richard/Documents/Ds8/BioFrio_Guard) (o [iniciar_biofrio.sh](file:///home/richard/Documents/Ds8/iniciar_biofrio.sh) en Linux, o [iniciar_windows.bat](file:///home/richard/Documents/Ds8/iniciar_windows.bat) si estás en Windows).
   - Cada vez que lo abres, primero revisa si había una copia anterior abierta, la cierra limpiamente para no dejar procesos colgados, prepara el cuaderno de datos y el paquete para Wokwi, enciende una sola instancia nueva del tablero y abre en tu navegador tanto `http://localhost:8000` como Wokwi.
   - Cuando termines de usarlo, puedes apagar el programa de fondo ejecutando [detener_biofrio.sh](file:///home/richard/Documents/Ds8/detener_biofrio.sh).
2. **Cargar el circuito en Wokwi en segundos**:
   - Desde el mismo dashboard (`http://localhost:8000`), tienes un botón para **Descargar el archivo listo para Wokwi** y otro para copiar el plano ordenado del circuito.
   - Al subirlo en Wokwi y darle al botón verde de iniciar, verás la pantallita encenderse con la temperatura (4.5 °C), la luz verde de estado seguro y los datos reales apareciendo automáticamente en el tablero.
3. **Interactuar de ida y vuelta en vivo**:
   - Cambia la temperatura, dispara movimiento en la puerta, ajusta la luz o baja la batería en Wokwi para ver cómo se disparan las alertas reales en el tablero; y usa los botones del tablero para hacer sonar o silenciar la alarma y mover las piezas del circuito.

---

## 7. Guía casual para defender el proyecto en la Sustentación Oral (50 % de la nota)

Si el profesor te hace preguntas durante la exposición, puedes responder con tranquilidad usando estas ideas claras:

- **¿Por qué eligieron este escenario?**
  *"Elegimos la cadena de frío de vacunas porque es un problema real muy fácil de entender: si la temperatura se sale de 2 a 8 grados o alguien deja la puerta abierta, el producto se daña. Eso nos permitió darle un uso real y lógico a cada sensor y cada actuador."*
- **¿Por qué el circuito está acomodado así?**
  *"Lo diseñamos pensando en una placa madre: el cerebro va al centro, la alimentación corre por un anillo exterior para no cruzarse con nada, y cada pieza tiene sus propios carriles rectos de 90 grados. Verificamos automáticamente que no haya cables cruzados ni cables pasando por encima de ninguna pieza."*
- **¿Qué pasa si se cae el internet?**
  *"La nevera sigue funcionando sola sin problema: el enfriador, el semáforo de colores, la pantalla y la alarma responden localmente al instante. Además, la plaquita guarda cada dato con su fecha y hora en su memoria interna y, cuando regresa la conexión, envía todo lo que quedó pendiente."*
- **¿Cómo funciona la comunicación de ida y vuelta?**
  *"La plaquita publica sus mediciones y alertas hacia el servidor de mensajes, nuestro programa en la computadora las guarda en la base de datos y las sube a ThingSpeak. Cuando alguien presiona un botón en nuestro panel o manda una orden desde ThingSpeak, el mensaje viaja de vuelta a la plaquita, esta mueve el enfriador o el seguro y nos responde confirmando que ya cumplió la orden."*

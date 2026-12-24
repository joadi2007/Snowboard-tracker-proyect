# Snowboard Tracker · revisión de hardware V2

**Prototipo para revisión. Fabricación pendiente de verificación física.** Rama `hardware/pcb-v2`, base `43bb6d1`. Sin cambios de firmware. No se incorporan almacenamiento, batería ni carga.

[Esquemático](review/esquema.pdf) · [Montaje y envolventes](review/montaje.pdf) · [Frente](review/top.png) · [Dorso](review/bottom.png) · [Cobre inferior visto desde abajo](review/inferior.pdf)

## Comparación

| Parámetro | Original | V2 |
|---|---|---|
| Rectángulo envolvente | 55,5 × 54 mm | 74 × 52 mm |
| Superficie nominal | 2997 mm² | 3587,12 mm² con recortes, antes de taladrar |
| Filas ESP, 19 + 19 | 25,4 mm | **22,86 mm provisionales** |
| Paso y distancia del primer al último pin | 2,54 y 45,72 mm | iguales |
| Pads de módulos / taladro | Ø2 / 1,5 mm | 1,7 / 1 mm de biblioteca, pin 1 cuadrado |
| Masa | pistas | dos planos GND |
| AD0 | sin conectar en la portadora | GND |
| Acceso y fijación | sin puntos dedicados ni anclajes | 6 puntos inferiores y 4 NPTH Ø2,7 para M2,5 |

El área aumenta un 19,7 %. La V1 dejaba solo 17,5 mm entre la fila GPS y el borde derecho. Reservé espacio para el cuerpo completo, que en la posición propuesta ocupa 35 mm en esa dirección. Apilé GPS e IMU en la misma columna y recorté 10 × 11 mm arriba a la derecha y 18,86 × 8 mm entre las filas de la antena. El área se calcula sobre el perfil ideal sin radios de fresado. No se ha optimizado contra una caja concreta.

## Revisión eléctrica

Las referencias son las originales. Vista superior con USB abajo, ambas filas del ESP se numeran desde arriba. Se restauraron las huellas estándar de KiCad. En la V1 el pad de EN en ESP_izq1 se llamaba `x` en vez de 2 aunque su red indicaba pin 2. Se corrigió la identidad y sigue marcado sin conexión. Los pines libres de los conectores llevan marcas explícitas en el esquema.

| Red | ESP | Módulo | Prueba inferior |
|---|---|---|---|
| 3V3 | izquierdo 1 | ambos 1 | TP1 |
| GND | izquierdo 14, derecho 1 y 7 | IMU 2 y 7, GPS 4 | TP2 |
| SCL | derecho 3, GPIO22 | IMU 3 | TP3 |
| SDA | derecho 6, GPIO21 | IMU 4 | TP4 |
| GPS_TX → ESP_RX | derecho 11, GPIO17 | GPS 3 | TP5 |
| ESP_TX → GPS_RX | derecho 12, GPIO16 | GPS 2 | TP6 |

- En [tracker_completo](../firmware/tracker_completo/tracker_completo.ino) y [gps_lectura](../firmware/gps_lectura/gps_lectura.ino), Serial2 usa 9600 8N1, RX 17 y TX 16. El README coincide. Se conserva el cruce original. Invertirlo por los nombres predeterminados de UART2 rompería la compatibilidad. Referencias de contraste [NodeMCU-32S de Ai-Thinker](https://hk.botsheet.com/wp-content/uploads/2021/04/nodemcu-32s-datasheet-2.0.pdf#page=13) y [GY-GPS6MV2](https://forum.core-electronics.com.au/t/u-blox-neo-6m-gps-module-018-gy-gps6mv2-comments/173). Confirmar la variante V1.1 y que el GPS real, de abajo arriba con componentes hacia arriba, sea VCC, RX, TX, GND. Si difiere, detener el montaje.
- GY-521 de arriba abajo con componentes visibles y fila izquierda según la hipótesis de montaje. VCC, GND, SCL, SDA, XDA, XCL, AD0, INT. XDA, XCL e INT libres. La V1 dependía del sesgo de AD0 en el módulo. Ahora se fuerza el nivel bajo para 0x68. Comprobar antes que AD0 no esté puenteado a positivo. El firmware de adquisición usa 400 kHz. El logger conserva IO0 e IO2 sin cargas añadidas.
- Se conserva la alimentación desde 3V3 del NodeMCU alimentado por USB. Sin inyección de 5 V ni conversores. Los símbolos representan conectores pasivos, por lo que ERC no valida niveles, reguladores, dirección de señales ni corriente disponible. Confirmar caída de los reguladores locales del GPS y GY-521 alimentados a 3,3 V, tensión efectiva en cada chip y margen del ESP durante arranque, radio y frío. Medir el nivel alto del TX del GPS y la compatibilidad del RX con la salida del ESP.
- No se duplican pull-ups sin conocer las instaladas. Medir con el conjunto apagado la resistencia de SDA y SCL hacia su rail, identificar su tensión y comprobar en funcionamiento nivel alto compatible y subida de 30 a 70 % en ≤300 ns a 400 kHz. Si faltan o son inadecuadas, dimensionarlas con la carga real y revisar el esquema antes de producir. Verificar desacoplo local y transitorios de 3V3 en ambos módulos.

## Implantación y reglas

PCB de dos capas editada mediante pcbnew integrado. Señales inferiores de 0,25 mm, SCL 6,14 mm, SDA 8,24 mm y UART aproximadamente 10,65 mm por línea. Alimentación superior de 0,55 mm con pasos de 0,32 mm entre pads y derivación inferior de 0,50 mm a TP1. Sin vías de señal. GND relleno a ambas caras con conexión directa a pads y separación de zona de 0,25 mm. Revisar aporte térmico al soldar y continuidad de los retornos tras cualquier cambio.

Mínimos del proyecto en mm. Pista 0,25, separación de cobre 0,20, cobre a borde 0,50, taladro a cobre y entre taladros 0,25, taladro pasante 0,30. Se sustituyeron los mínimos originales de pista y separación de 0,50 por reglas convencionales que permiten pasar entre los pines de 2,54 mm. Confirmar tolerancias y radio interior con el fabricante.

Coordenadas en mm respecto de la esquina superior izquierda, X a derecha e Y hacia abajo. Los contornos de Dwgs.User son reservas de diseño. **Los desplazamientos respecto de pines y los centros de los cuerpos son hipótesis**, sin medición de los ejemplares. No constituyen patios validados por DRC.

| Módulo | Pin 1 propuesto | Reserva X × Y | Intervalos X / Y |
|---|---|---|---|
| ESP | (10, 2,5) y (32,86, 2,5) | 28 × 55 | 7,43–35,43 / −2,14–52,86 |
| IMU | (39, 2,5) | 15,6 × 20,3 | 37–52,6 / 1,24–21,54 |
| GPS | (39, 40,5) | 35 × 25 | 37–72 / 24,19–49,19 |

Hay 1,57 mm nominales entre ESP y módulos, y 2,65 mm entre IMU y GPS. No hay solape en esta hipótesis. La reserva de la IMU presupone la fila sobre el lado largo. Verificar también los 3 y 8 mm de altura indicados para IMU y GPS, más zócalos, soldaduras y cable.

- El vaciado entre filas elimina el sustrato y el cobre de esa ventana. El extremo superior del ESP sobresaldría 2,14 mm si estuviera centrado y midiera 55 mm. El área radiante real es desconocida. **No está acreditado el keepout RF**. Contrastar con [Espressif](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/pcb-layout-design.html), medir posición y ancho de antena, revisar cobre lateral, tornillos y caja. Si no queda fuera, rediseñar para la separación recomendada de 15 mm alrededor de la antena. Validar alcance montado.
- USB hacia el borde inferior, sin componentes delante. Un módulo corto podría dejarlo retranqueado. Probar la carcasa del cable. GPS con salida prevista hacia la derecha. La flecha indica la salida deseada del coaxial. Comprobar posición y acceso del conector, radio de curvatura, alivio de tracción y ubicación de la antena cerámica externa con vista al cielo.
- H1–H4 en (3,5 / 10), (3,5 / 43), (58 / 5) y (70 / 17). Verificar cabeza, arandela, separadores aislantes y flexión del extremo GPS. El área de apoyo marcada en Dwgs.User bajo el borde libre de la IMU reserva espacio para un soporte rígido aislante ajustado a la altura real. No hay agujeros del módulo supuestos. El zócalo solo no garantiza retención. Prever sujeción mecánica de los tres módulos y ensayo de vibración e impacto.
- X? hacia derecha e Y? hacia arriba siguen la [orientación ilustrada del GY-521](https://athena.ecs.csus.edu/~dahlquid/eee174/S2016/handouts/Labs/ArduinoLab/SainSmart%20UNO%20Starter%20Kits%20Tutorials.pdf#page=97). Son provisionales. Contrastar flechas y encapsulado de la unidad, medir gravedad en seis caras y signo de giros conocidos antes de quitar los interrogantes.

## Validación y cierre previo a fabricación

KiCad CLI 10.0.5. En V1 ERC y DRC estándar comunicaban cero infracciones con las reglas originales. La paridad abortaba con 134. En V2 se activaron como advertencia las seis comprobaciones DRC ignoradas (filtros, tipo, biblioteca, patio, centrado en vía y geometrías de ajuste) y las cuatro ERC (filtro, cruce de cuatro vías, simulación y etiqueta global única). Sin exclusiones ni comprobaciones ignoradas.

- [ERC](review/ERC.rpt) con todas las severidades, 0 errores y 0 advertencias.
- [DRC](review/DRC.rpt) con todas las severidades, relleno y paridad, 0 infracciones, 0 pads sin conectar y 0 diferencias. El proceso abortó con 134 en el entorno restringido. Fuera de él terminó con código 0. Persisten avisos de Fontconfig ajenos a las reglas eléctricas.
- Comparación adicional del XML de `sch export netlist --format kicadxml` contra los pads del archivo PCB por referencia, número y nombre de red. Coincidieron 56 de 56, incluidos los pines sin uso. Los cuatro orificios carecen de red. Respecto de V1 se añade AD0 a GND y una toma por red.
- Revisadas las vistas del esquema y caras. Los renders representan la portadora y las huellas, sin modelos completos de los módulos. Los PDF superiores existentes se regeneraron para V2.

**Antes de pedir placas**, imprimir a escala 1:1 y presentar los módulos, medir con calibre centros entre filas y offsets a cada borde, comprobar pines cuadrados y ajuste de taladros de 1 mm, polaridad, USB, antenas, fijaciones y acceso trasero a TP1–TP6. Validar en banco alimentación, pull-ups, ejes, recepción NMEA y dirección 0x68. Ajustar geometría y soporte según mediciones, repetir ERC, DRC, paridad e inspección de Gerbers y taladros. Ensayar un prototipo con frío, condensación, golpes y vibración antes de uso en nieve.

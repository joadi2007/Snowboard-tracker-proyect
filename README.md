# Tracker de sesiones de snowboard

Proyecto personal que une electrónica, programación y snowboard: una placa chica con un sensor de movimiento (acelerómetro + giroscopio) y un módulo GPS que va en la tabla o en el bolsillo y registra la sesión. Después los datos se analizan en la compu para detectar saltos, giros, bajadas y velocidades.

> **Estado del proyecto** · El diseño de la [PCB V2 de dos capas](hardware/PCB_REVISION.md) está publicado en `main`. Pasaron las pruebas de Python y la compilación de los seis sketches. El análisis se probó con datos simulados. Falta validar los módulos en banco, fabricar el prototipo y probarlo en nieve.

[Estado y resultados](PROJECT_STATUS.md) · [Hoja de ruta](ROADMAP.md) · [Validación local](AGENTS.md#validaciones-sin-placa)

## Objetivo

- Medir saltos (tiempo en el aire y altura estimada) y clasificar los giros según el eje (spin, backflip, frontflip, flip lateral, combinado).
- Detectar bajadas y calcular velocidad máxima y velocidad media mientras se baja.
- Guardar los datos y visualizarlos en un dashboard.
- Terminar con una PCB propia, diseñada en KiCad, y una carcasa resistente al frío y la humedad.

## Cómo funciona

```
[MPU6050] --I2C--> [ESP32 + firmware] --USB--> [Python en la compu]
[GPS NEO-6M] -serie->                          guarda, calibra, grafica,
                                               detecta saltos y bajadas
```

El diagrama muestra el flujo de `tracker_completo`. El sketch independiente `tracker_logger` ensaya la grabación en la memoria interna del ESP32 con datos ficticios. El análisis se hace en Python en la compu.

## Hardware

- ESP32 DevKit de 38 pines (ESP-32S, USB micro)
- Módulo MPU6050 GY-521 (IMU de 6 ejes)
- Módulo GPS NEO-6M con antena
- Protoboard y cables dupont para las primeras pruebas

### Conexiones previstas para la V2

| Señal | ESP32 | Módulo |
|---|---|---|
| Alimentación | 3V3 | VCC del MPU6050 y del GPS |
| Tierra | GND | GND de ambos módulos y AD0 del MPU6050 |
| I2C SDA | GPIO21 | SDA del MPU6050 |
| I2C SCL | GPIO22 | SCL del MPU6050 |
| Datos del GPS al ESP32 | GPIO17 (RX de `Serial2`) | TX del GPS |
| Datos del ESP32 al GPS | GPIO16 (TX de `Serial2`) | RX del GPS |

En el firmware el GPS se abre así, con los pines de recepción y transmisión en ese orden:

```cpp
Serial2.begin(9600, SERIAL_8N1, 17, 16);
```

## Firmware (`firmware/`)

| Sketch | Qué hace |
|---|---|
| `datos_falsos` | Manda por USB datos inventados con el mismo formato que el firmware real, para probar la cadena sin sensores. |
| `i2c_scanner` | Busca dispositivos en el bus I2C. Sirve para comprobar que el MPU6050 aparece en la dirección 0x68. |
| `mpu6050_lectura` | Lee el MPU6050 a 100 Hz con el giroscopio en ±2000 °/s y el acelerómetro en ±16 g. |
| `gps_lectura` | Lee el GPS con la librería TinyGPSPlus y manda velocidad y altitud una vez por segundo. |
| `tracker_completo` | Lee la IMU y el GPS y transmite las muestras por USB. |
| `tracker_logger` | Guarda sesiones de datos ficticios en LittleFS y permite descargarlas por USB. |

En el flujo de `tracker_completo` y `datos_falsos`, las líneas de muestras tienen los siguientes formatos y frecuencias objetivo. Las líneas que empiezan con `#` son diagnósticos.

```
I,t,ax,ay,az,gx,gy,gz     IMU, 100 por segundo
G,t,velocidad,altitud     GPS, 1 por segundo
```

## Análisis en Python (`analysis/`)

| Script | Qué hace |
|---|---|
| `simular_sesion.py` | Genera una sesión de saltos y giros a 100 Hz, con ruido y sesgo del giroscopio. |
| `detectar_saltos.py` | Detecta los saltos por caída libre, estima altura y tiempo en el aire, mide el giro en cada eje y clasifica la maniobra. Acepta la ruta de un CSV como argumento. |
| `calibrar.py` | Mide el sesgo del giroscopio en los primeros 3 segundos con la placa quieta y lo resta. Se niega a calibrar si la placa se movía. |
| `simular_gps.py` | Genera una sesión GPS a 1 Hz con subidas, bajadas y paradas. |
| `detectar_gps.py` | Separa subida, bajada y parada usando la velocidad vertical, y calcula velocidad máxima y media en bajada. |
| `grabar_serial.py` | Lee el puerto USB, descarta las líneas dañadas y guarda `sesion_imu.csv` y `sesion_gps.csv` con el tiempo desde 0. |
| `descargar_sesion.py` | Descarga las sesiones de `tracker_logger`, comprueba su integridad y guarda por separado la IMU y el GPS. |

Estos comandos analizan los CSV simulados incluidos en el repositorio. Ejecutalos desde la raíz con Python 3.14.10 y las [dependencias del proyecto](requirements.txt).

```bash
python3 analysis/detectar_saltos.py analysis/sesion_simulada_cal.csv
python3 analysis/detectar_gps.py analysis/sesion_gps_simulada.csv
```

Para regenerar las simulaciones y calibrar sin sobrescribir los CSV de referencia, seguí el [procedimiento de validación](.agents/skills/project-validation/SKILL.md).

### Decisiones de diseño

- **Salto:** se detecta cuando la magnitud de la aceleración cae cerca de cero (caída libre). La altura se estima como `g·T²/8`, asumiendo que se aterriza al mismo nivel del despegue, así que es una aproximación.
- **Giros:** se integra la velocidad angular de cada eje durante el vuelo. La convención de ejes (x a lo largo de la tabla, y de canto a canto, z vertical) es provisoria y hay que verificarla con el sensor real.
- **Rangos del sensor:** ±2000 °/s para el giroscopio y ±16 g para el acelerómetro, porque los rangos por defecto se saturan con giros rápidos. El detector avisa si algún giro pudo saturarse.
- **Calibración:** el giroscopio tiene un pequeño error de fábrica que cambia con la temperatura. Por eso, al encender el dispositivo hay que dejarlo **quieto unos segundos** antes de empezar a moverlo.
- **Velocidad media:** se calcula solo mientras se baja. Promediar toda la sesión mete la aerosilla y las paradas y el número no representa la bajada.

## Placa base (`hardware/`)

La [revisión V2](hardware/PCB_REVISION.md) incorpora dos capas de cobre, planos de masa en ambas caras, seis puntos de prueba y cuatro orificios de montaje. Los informes de [ERC](hardware/review/ERC.rpt) y [DRC](hardware/review/DRC.rpt) de KiCad 10.0.5 registran cero infracciones.

Antes de fabricar, hay que medir la separación entre filas del ESP32, comprobar el [montaje](hardware/review/montaje.pdf) con una impresión a escala 1:1 y verificar alimentación, conectores, antenas y sujeción de la IMU. Las dimensiones de los módulos siguen siendo provisionales.

## Estructura del repo

```
Snowboard-tracker-proyect/
├── firmware/    sketches del ESP32 (Arduino IDE o CLI)
├── analysis/    scripts de Python para simular, grabar y analizar los datos
├── hardware/    proyecto de KiCad V2, revisión e informes
├── scripts/     compilación de los sketches
└── tests/       pruebas de captura y descarga de sesiones
```

## Tecnologías

C++ (Arduino IDE) para el firmware, Python (`numpy`, `matplotlib`, `pyserial`) para el análisis y KiCad para el diseño electrónico.

## Autor

Joaco ([@joadi2007](https://github.com/joadi2007)), estudiante de electrónica e informática.

## Licencia

MIT. Ver el archivo `LICENSE`.

# Snowboard Tracker · Estado al 25 de diciembre de 2026

La rama `main` incluye el diseño de la **PCB V2 de dos capas** incorporado en el [commit 2202727](https://github.com/joadi2007/Snowboard-tracker-proyect/commit/220272700c71e2757a5ee11c61a565d568c8fc83). El [informe de revisión](hardware/PCB_REVISION.md) compara la V2 con la V1. Falta verificar el montaje y el funcionamiento en banco antes de fabricar la placa.

## Banco · ESP32 y MPU6050 en protoboard

Se reprocesaron las seis últimas capturas USB de 20 s con `mpu6050_lectura`. Cada una contiene **2.000 muestras válidas a 100 Hz**. Los 11.994 intervalos internos del ESP32 fueron de 10 ms. En las 12.000 muestras no se observaron pérdidas ni descartes durante la grabación. Con la lectura continua, incluida la cuenta regresiva, no reapareció el corte de unos 2,8 s de las cuatro tomas anteriores. La causa exacta del corte sigue sin aislarse.

En las tres pruebas de reposo no se detectaron giros. El ángulo Z final varió entre −0,050° y +0,141° y las medias de la magnitud de aceleración entre 10,120 y 10,125 m/s².

Las tres tomas de rotación guardaban el modo sin indicar el objetivo. Para comparar los resultados se asignaron las referencias manuales según el orden y la amplitud observada.

| Toma | Referencia por giro | Ida | Vuelta | Residual con pausa |
|---|---:|---:|---:|---:|
| 4 | 180° | −182,993° | +186,934° | +3,959° |
| 5 | 180° | −184,831° | +180,970° | −3,685° |
| 6 | 360° | −362,611° | +364,392° | +1,288° |

Los seis ángulos coinciden con las integraciones anteriores. En la toma 6, el mínimo de 1° reclasificó un tercer evento de −0,433° como perturbación. Se conserva en el diagnóstico y en el residual, calculado desde el comienzo de la ida hasta el final de la vuelta.

Las diferencias absolutas frente a la referencia manual fueron de 0,970° a 6,934°. Incluyen el error del gesto. **Falta validar la precisión angular con una referencia mecánica independiente y calibrar el acelerómetro** en varias orientaciones. Estas pruebas cubren giros horizontales sobre Z en banco.

## Comprobaciones locales

| Control | Resultado |
|---|---|
| Firmware | Compilaron los 6 sketches con Arduino CLI 1.6.0, `esp32:esp32` 4.0.0, GCC Xtensa 15.2.0 y TinyGPSPlus 1.0.3. Se usó el perfil `esp32:esp32:esp32` sin cargar la placa. |
| Python | Pasaron 26 pruebas de [sesiones](tests/test_sesiones.py) y [rotaciones](tests/test_prueba_rotacion.py), incluidos cortes, relojes, referencia de 360° y una perturbación experimental anonimizada. |
| PCB V2 | KiCad 10.0.5 reprodujo [ERC](hardware/review/ERC.rpt) y [DRC](hardware/review/DRC.rpt) sobre la V2 versionada con cero infracciones, pads sin conectar o diferencias con el esquema. |

Las pruebas se ejecutaron con Python 3.14.10 y la biblioteca estándar. Las dependencias para simulación, análisis y captura están fijadas en [requirements.txt](requirements.txt).

## Simulaciones

Se regeneraron los CSV de IMU, IMU calibrada y GPS en un directorio temporal. Los tres coincidieron byte a byte con las referencias del repositorio. Los detectores informaron **6 saltos y 3 bajadas** en esos escenarios. El README también registra captura USB con datos falsos. La existencia de archivos de sesión por sí sola no acredita mediciones reales.

## Problemas pendientes

- `tracker_completo` transmite lecturas por USB. `tracker_logger` registra datos ficticios en LittleFS. Falta integrar y validar el registro autónomo con sensores reales.
- El análisis de rotación separa tramos discontinuos. Falta evaluar huecos de GPS, atrasos de escritura y su efecto en las métricas de sesión.
- La separación de filas del ESP y las envolventes V2 son provisionales. Quedan por decidir alimentación autónoma, ubicación, sujeción y carcasa. El dashboard sigue pendiente.

## Pruebas físicas sin evidencia de ejecución

- **Banco** — Verificar alimentación, pinout y ejes del montaje final. Probar la captura conjunta de IMU y GPS, la persistencia y la descarga con datos reales.
- **Montaje** — Medir y presentar módulos a escala 1:1 según la revisión V2. Verificar antenas, USB y fijaciones antes de autorizar fabricación.
- **Prototipo y nieve** — Ensayar frío, condensación, impactos, vibración y autonomía. Contrastar eventos y velocidades con referencias de campo.

## Integración continua

El [workflow](.github/workflows/ci.yml) ejecuta por separado las pruebas de Python y la compilación de los seis sketches ESP32. El [historial de ejecuciones](https://github.com/joadi2007/Snowboard-tracker-proyect/actions/workflows/ci.yml) permite consultar cada commit.

La simulación y los [controles de KiCad](AGENTS.md#kicad-local) se ejecutaron localmente. Para incorporar ERC y DRC a CI falta comprobar que KiCad 10.0.5 en Linux reproduce los informes obtenidos en macOS.

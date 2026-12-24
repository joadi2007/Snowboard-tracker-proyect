# Snowboard Tracker · Estado al 24 de diciembre de 2026

La rama `hardware/pcb-v2` contiene el diseño de la **PCB V2 de dos capas** desde el [commit 2202727](https://github.com/joadi2007/Snowboard-tracker-proyect/commit/220272700c71e2757a5ee11c61a565d568c8fc83). El [informe de revisión](hardware/PCB_REVISION.md) compara la V2 con la V1. Falta verificar el montaje y el funcionamiento en banco antes de fabricar la placa.

## Comprobaciones locales

| Control | Resultado |
|---|---|
| Firmware | Compilaron los 6 sketches con Arduino CLI 1.6.0, `esp32:esp32` 4.0.0, GCC Xtensa 15.2.0 y TinyGPSPlus 1.0.3. Se usó el perfil `esp32:esp32:esp32` sin cargar la placa. |
| Sesiones | Pasaron las 7 pruebas de [test_sesiones.py](tests/test_sesiones.py) con puerto simulado y archivos temporales. Cubren captura, descarga, corrupción, cortes, reinicio y conservación de archivos. |
| PCB V2 | KiCad 10.0.5 completó [ERC](hardware/review/ERC.rpt) y [DRC](hardware/review/DRC.rpt) con cero infracciones, pads sin conectar o diferencias con el esquema. El DRC con paridad abortó con código 134 en el entorno restringido y terminó con código 0 al repetirlo fuera de él. |

Las pruebas se ejecutaron con Python 3.14.10 y la biblioteca estándar. Las dependencias para simulación, análisis y captura están fijadas en [requirements.txt](requirements.txt).

## Simulaciones

Se regeneraron los CSV de IMU, IMU calibrada y GPS en un directorio temporal. Los tres coincidieron byte a byte con las referencias del repositorio. Los detectores informaron **6 saltos y 3 bajadas** en esos escenarios. El README también registra captura USB con datos falsos. La existencia de archivos de sesión por sí sola no acredita mediciones reales.

## Problemas pendientes

- `tracker_completo` transmite lecturas por USB. `tracker_logger` registra datos ficticios en LittleFS. Falta integrar y validar el registro autónomo con sensores reales.
- Los detectores presuponen muestreo uniforme. Falta evaluar huecos de GPS, atrasos de escritura y su efecto en las métricas.
- La separación de filas del ESP y las envolventes V2 son provisionales. Quedan por decidir alimentación autónoma, ubicación, sujeción y carcasa. El dashboard sigue pendiente.

## Pruebas físicas sin evidencia de ejecución

- **Banco** — Confirmar módulos, pinout, alimentación, pull-ups, dirección I²C, orientación de la IMU y recepción GPS. Medir cadencias y verificar captura, persistencia y descarga con datos reales.
- **Montaje** — Medir y presentar módulos a escala 1:1 según la revisión V2. Verificar antenas, USB y fijaciones antes de autorizar fabricación.
- **Prototipo y nieve** — Ensayar frío, condensación, impactos, vibración y autonomía. Contrastar eventos y velocidades con referencias de campo.

## Integración continua

La [ejecución de GitHub Actions para 2202727](https://github.com/joadi2007/Snowboard-tracker-proyect/actions/runs/51655938658) completó con éxito las pruebas de sesiones en Python y la compilación de los seis sketches ESP32. El [workflow](.github/workflows/ci.yml) ejecuta ambos trabajos de forma independiente.

La simulación y los [controles de KiCad](AGENTS.md#kicad-local) se ejecutaron localmente. Para incorporar ERC y DRC a CI falta comprobar que KiCad 10.0.5 en Linux reproduce los informes obtenidos en macOS.

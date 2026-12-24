# Snowboard Tracker · Estado al 24 de diciembre de 2026

La revisión de software parte de `43bb6d1`. Los resultados de hardware corresponden a un prototipo V2 local. La placa publicada en esta revisión es la V1 descrita en el [README](README.md).

## Comprobado en este entorno

| Control | Resultado |
|---|---|
| Firmware | Compilaron los 6 sketches con Arduino CLI 1.6.0, `esp32:esp32` 4.0.0, GCC Xtensa 15.2.0 y TinyGPSPlus 1.0.3. Se usó el perfil `esp32:esp32:esp32` sin cargar la placa. |
| Sesiones | Pasaron las 7 pruebas de [test_sesiones.py](tests/test_sesiones.py) con puerto simulado y archivos temporales. Cubren captura, descarga, corrupción, cortes, reinicio y conservación de archivos. |
| PCB V2 | KiCad 10.0.5 completó ERC. El DRC con paridad abortó con código 134 en el entorno restringido y terminó con código 0 fuera de él. Cero infracciones, pads sin conectar o diferencias con el esquema. Hubo avisos de Fontconfig. |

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

[GitHub Actions](.github/workflows/ci.yml) define dos trabajos independientes para pruebas y compilación en cada push, pull request o ejecución manual. Ambos controles se pueden repetir desde la raíz del proyecto con las versiones indicadas.

```sh
python3 -B -m unittest discover -s tests -v
bash scripts/compile-esp32.sh
```

ERC y DRC se ejecutan localmente. Antes de exigirlos en CI, queda probar la [imagen oficial de KiCad](https://github.com/orgs/KiCad/packages/container/kicad/versions?filters%5Bversion_type%5D=tagged) `10.0.5-full` con la revisión versionada y comparar informes, bibliotecas y códigos de salida. La V1 registró un aborto en la comprobación de paridad. La V2 solo se comprobó en macOS.

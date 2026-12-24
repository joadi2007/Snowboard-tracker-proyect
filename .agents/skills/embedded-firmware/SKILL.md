---
name: embedded-firmware
description: Revisar o compilar los sketches Arduino ESP32 de Snowboard Tracker y comprobar su compatibilidad con la captura USB y la descarga LittleFS.
---

# Firmware ESP32

- Elegí la ruta de datos. `tracker_completo` lee sensores y `datos_falsos` simula el flujo para `grabar_serial.py`. `tracker_logger` genera muestras ficticias en LittleFS para `descargar_sesion.py`. Los sketches individuales sirven para diagnóstico.
- Contrastá SDA 21, SCL 22 y MPU6050 en `0x68` con el esquema. En `Serial2` el ESP recibe por GPIO17 y transmite por GPIO16 a 9600 8N1. Distinguí ese puerto del USB a 115200.
- Revisá las filas `I` y `G` contra `analysis/sesiones.py`. Tiempo en segundos, aceleración en m/s², giro en °/s, velocidad en km/h y altitud en metros. Las cadencias objetivo son 100 Hz y 1 Hz. Considerá atrasos y ausencia de posición GPS válida.
- En descargas verificá inicio, número de sesión, bytes de datos incluidos los saltos de línea y cierre global `# FIN`. Conservá `LittleFS.begin(false)` ante fallos de montaje. La secuencia `x` y luego `X` formatea la memoria.
- Usá la [compilación compartida con CI](../../../scripts/compile-esp32.sh). Ante diferencias, compará el FQBN del script y las versiones locales con el [workflow](../../../.github/workflows/ci.yml). Si cambia el protocolo, ejecutá también las pruebas de sesiones.

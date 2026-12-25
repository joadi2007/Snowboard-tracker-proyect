# Snowboard Tracker · Hoja de ruta

**Etapa 2 en curso.** Se midieron giros horizontales de 180° y 360° con referencia manual en protoboard. Las [seis capturas de banco](PROJECT_STATUS.md) muestran continuidad a 100 Hz. La precisión angular y el funcionamiento conjunto con GPS siguen pendientes.

| Etapa | Criterio para avanzar |
|---|---|
| 1. Base de desarrollo · completada | Pasaron las pruebas de Python y la compilación ESP32 en CI. Se reprodujeron localmente las detecciones de las sesiones sintéticas. |
| 2. Validar los módulos en banco | Calibrar el acelerómetro. Validar la precisión angular con una referencia mecánica independiente en ambos sentidos y a distintas velocidades. Verificar pinout, alimentación, ejes y continuidad con IMU y GPS juntos. |
| 3. Registrar sin computadora | Acordar autonomía y almacenamiento. Integrar sensores reales con el logger y recuperar sesiones íntegras tras reinicios y falta de espacio. |
| 4. Prototipar PCB V2 y carcasa | Medir los módulos, verificar el montaje 1:1 y cerrar la revisión eléctrica, mecánica y de fabricación. Con aprobación, fabricar y ensayar un prototipo montado. |
| 5. Validar métricas y visualización | Contrastar saltos, giros, bajadas y velocidades con eventos de referencia. Mostrar la sesión en un dashboard e identificar estimaciones y datos faltantes. |
| 6. Probar en nieve | Ensayar primero frío, humedad y vibración. Luego registrar salidas de referencia y documentar autonomía, errores y ajustes de calibración. |

Antes de cerrar la carcasa, decidir dónde se fijará el tracker y cómo se alimentará. La ubicación condiciona los ejes del sensor y la interpretación de los giros.

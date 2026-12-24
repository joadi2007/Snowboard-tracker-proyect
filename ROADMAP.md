# Snowboard Tracker · Hoja de ruta

Secuencia propuesta. El [estado actual](PROJECT_STATUS.md) registra las comprobaciones y los bloqueos.

| Etapa | Criterio para avanzar |
|---|---|
| 1. Reproducir la base de desarrollo | Obtener una ejecución satisfactoria de los dos trabajos de CI y reproducir localmente las detecciones de las sesiones sintéticas. |
| 2. Validar los módulos en banco | Confirmar pinout y alimentación. Obtener por USB una sesión con IMU y GPS reales, verificar ejes, tiempos y pérdidas de muestras. |
| 3. Registrar sin computadora | Acordar autonomía y almacenamiento. Integrar sensores reales con el logger y recuperar sesiones íntegras tras reinicios y falta de espacio. |
| 4. Prototipar PCB y carcasa | Medir los módulos, verificar el montaje 1:1 y cerrar la revisión eléctrica, mecánica y de fabricación. Con aprobación, fabricar y ensayar un prototipo montado. |
| 5. Validar métricas y visualización | Contrastar saltos, giros, bajadas y velocidades con eventos de referencia. Mostrar la sesión en un dashboard e identificar estimaciones y datos faltantes. |
| 6. Probar en nieve | Ensayar primero frío, humedad y vibración. Luego registrar salidas de referencia y documentar autonomía, errores y ajustes de calibración. |

Antes de cerrar la carcasa, decidir dónde se fijará el tracker y cómo se alimentará. La ubicación condiciona los ejes del sensor y la interpretación de los giros.

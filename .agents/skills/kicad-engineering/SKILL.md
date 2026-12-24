---
name: kicad-engineering
description: Revisar esquema, PCB, pinout y preparación para fabricación de la portadora KiCad de Snowboard Tracker.
---

# Revisión KiCad

- Identificá la revisión en los archivos `.kicad_sch`, `.kicad_pcb` y `.kicad_pro`. Contrastá la V2 con la [revisión de hardware](../../../hardware/PCB_REVISION.md). Indicá si revisaste los archivos locales o los de Git.
- Seguí cada señal desde el GPIO hasta el pin del módulo por referencia, número de pad y red. Comprobá el cruce UART desde la perspectiva del ESP, AD0 y la correspondencia de TP1–TP6 con el esquema y el firmware.
- Usá los [controles locales de KiCad](../../../AGENTS.md#kicad-local) sin guardar la placa. Revisá código de salida, exclusiones, reglas ignoradas y conexiones abiertas. Si el proceso aborta, descartá ese resultado aunque exista un informe anterior.
- Para fabricación, separá lo verificable en CAD de lo que necesita calibre, plantilla 1:1 o banco. Las reservas de `Dwgs.User` son hipótesis. Verificá especialmente filas del ESP, USB, antenas, fijación de la IMU y tolerancias del fabricante. ERC con conectores pasivos deja pendientes alimentación y niveles lógicos.

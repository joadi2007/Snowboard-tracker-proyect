# Snowboard Tracker

## Criterios de trabajo

- Revisá `git status --short --branch` y preservá los cambios locales. Consultá [estado y evidencia](PROJECT_STATUS.md) para saber qué está probado y [etapas](ROADMAP.md) para planificar.
- En tareas de documentación o diagnóstico, mantené intactos hardware, firmware, algoritmos y capturas. Requerí autorización para instalar dependencias, flashear, borrar sesiones, fabricar, hacer commits o pushes.
- Escribí en español. Conservá un sketch por carpeta en `firmware/` con el mismo nombre que el `.ino`. El ESP32 adquiere o registra datos. El análisis se hace en `analysis/`.
- Separá cotas de diseño, hipótesis y medidas reales. Identificá la procedencia de cada sesión antes de usarla como evidencia.

## Validaciones sin placa

Desde la raíz, usá los mismos controles que [GitHub Actions](.github/workflows/ci.yml). El workflow fija las versiones de Python, Arduino CLI, el núcleo ESP32 y TinyGPSPlus. Verificá que los ejecutables necesarios estén en el `PATH`.

```sh
python3 -B -m unittest discover -s tests -v
arduino-cli version
arduino-cli core list
arduino-cli lib list
bash scripts/compile-esp32.sh
```

Las pruebas solo requieren la biblioteca estándar. Para reproducir el análisis, usá Python 3.14.10 con las versiones de [requirements.txt](requirements.txt) y el procedimiento de [project-validation](.agents/skills/project-validation/SKILL.md).

## KiCad local

Para repetir la revisión V2, comprobá la versión antes de abrir los archivos. Los informes quedan en un directorio temporal.

```sh
(
set -e
test "$(kicad-cli version)" = "10.0.5"
tmp=$(mktemp -d)
echo "$tmp"
base="hardware/Snowboard Tracker"
kicad-cli sch erc --severity-all --exit-code-violations -o "$tmp/ERC.rpt" "$base.kicad_sch"
kicad-cli pcb drc --severity-all --exit-code-violations --refill-zones \
  --schematic-parity -o "$tmp/DRC.rpt" "$base.kicad_pcb"
)
```

Consultá [embedded-firmware](.agents/skills/embedded-firmware/SKILL.md) para revisar el protocolo y [kicad-engineering](.agents/skills/kicad-engineering/SKILL.md) para interpretar los controles de diseño.

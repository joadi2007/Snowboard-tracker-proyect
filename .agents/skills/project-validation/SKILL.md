---
name: project-validation
description: Reproducir simulaciones y pruebas de sesiones de Snowboard Tracker, verificar CSV y clasificar la evidencia al informar el estado del proyecto.
---

# Validación reproducible

Para las [validaciones locales](../../../AGENTS.md) distinguí las pruebas de puerto simulado del análisis de eventos. Ejecutá este último desde la raíz. Activá el entorno con las [dependencias del proyecto](../../../requirements.txt) o definí `PYTHON` con la ruta absoluta al intérprete. Aislá las salidas porque la calibración escribe junto al CSV de entrada.

```sh
(
set -e
root=$PWD
py="${PYTHON:-python3}"
tmp=$(mktemp -d)
mkdir "$tmp/analysis"
cp analysis/*.py "$tmp/analysis/"
cd "$tmp"
export MPLBACKEND=Agg MPLCONFIGDIR="$tmp/mpl"
"$py" analysis/simular_sesion.py
"$py" analysis/calibrar.py
"$py" analysis/detectar_saltos.py analysis/sesion_simulada_cal.csv
"$py" analysis/simular_gps.py
"$py" analysis/detectar_gps.py
for csv in analysis/*.csv; do cmp "$csv" "$root/$csv"; done
)
```

Contrastá eventos con `saltos` y `tramos` de los generadores. Si cambia un CSV, revisá versiones, semillas y redondeo antes de actualizar referencias. Para capturas, comprobá cabeceras, valores finitos y tiempos crecientes por flujo. Buscá huecos porque los detectores suponen intervalos uniformes.

Al actualizar [PROJECT_STATUS.md](../../../PROJECT_STATUS.md), indicá revisión, entorno, entradas, resultados y controles omitidos. Diferenciá la ejecución local de una ejecución en GitHub.

#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
shopt -s nullglob
sketches=(firmware/*/)
if (( ${#sketches[@]} == 0 )); then
  echo "No se encontraron sketches en firmware/" >&2
  exit 1
fi

build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
export ARDUINO_BUILD_CACHE_PATH="$build/cache"
for dir in "${sketches[@]}"; do
  dir=${dir%/}
  name=${dir##*/}
  if [[ ! -f "$dir/$name.ino" ]]; then
    echo "Falta el sketch principal $dir/$name.ino" >&2
    exit 1
  fi
  echo "Compilando $name"
  arduino-cli compile --fqbn esp32:esp32:esp32 --build-path "$build/$name" "$dir"
done

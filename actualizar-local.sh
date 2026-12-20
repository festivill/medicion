#!/usr/bin/env bash
# Desde la copia nueva, actualiza una instalación Git local sin usar la red.
set -euo pipefail
umask 077

salir() { printf '%s\n' "$1" >&2; exit 1; }

origen=$(cd -- "$(dirname -- "$0")" && pwd -P)
destino=$(cd -- "${1:-$HOME/medicion}" && pwd -P)
for ruta in "$origen" "$destino"; do
    [[ -f "$ruta/app.py" && -f "$ruta/VERSION" && -f "$ruta/main.py" &&
       "$(git -C "$ruta" rev-parse --show-toplevel)" == "$ruta" ]] ||
        salir "No se encontró una instalación Git de Medición en $ruta."
done

actual=$(git -C "$destino" rev-parse HEAD)
nuevo=$(git -C "$origen" rev-parse HEAD)
if [[ "$actual" == "$nuevo" ]]; then
    echo "Medición ya está en la versión $(cat "$destino/VERSION")."
    exit 0
fi
[[ "$(git -C "$destino" branch --show-current)" == main ]] ||
    salir 'La instalación está en otra rama. Se conserva sin cambios.'
git -C "$origen" merge-base --is-ancestor "$actual" "$nuevo" ||
    salir 'La instalación tiene otros cambios confirmados. Se conserva sin cambios.'
git -C "$origen" diff --quiet "$actual" "$nuevo" -- '*.db' '*.meg' '*.pdf' '*.docx' autosave.json caratulas .venv ||
    salir 'Esta actualización contiene archivos de datos. Se conserva la instalación sin cambios.'

# El lanzador de Linux abre main.py desde la carpeta de Medición.
for proc in /proc/[0-9]*; do
    if [[ "$proc/cwd" -ef "$destino" ]] &&
        grep -azqE '(^|/)main\.py$' "$proc/cmdline" 2>/dev/null; then
        salir 'Guardá y cerrá Medición antes de actualizar.'
    fi
done

mkdir -p "$HOME/backups"
copia=$(mktemp -d "$HOME/backups/medicion-$(date +%Y%m%d-%H%M%S)-XXXXXXXX")
echo "Guardando respaldo en $copia/medicion.tar.gz"
tar -C "$destino" --exclude='./.venv' --exclude='*/__pycache__' -czf "$copia/medicion.tar.gz" .
tar -tzf "$copia/medicion.tar.gz" >/dev/null

# Git conserva los cambios locales y aborta si se pisan archivos editados.
git -C "$destino" fetch -q --no-tags --no-write-fetch-head "$origen" "$nuevo"
git -C "$destino" merge -q --ff-only --no-overwrite-ignore "$nuevo"
echo "Medición $(cat "$destino/VERSION") lista. Abrila desde el acceso directo de siempre."

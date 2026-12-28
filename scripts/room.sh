#!/usr/bin/env bash
# Builds rooms from Art/rooms/<Id>.py, and takes pictures of them. Needs no Unity.
#
#   scripts/room.sh Rain            build one room (or several, or --all)
#   scripts/room.sh Rain --look     and render it to dist/look/Rain.jpg
#   scripts/room.sh Rain --look --part kettle      or closer: see Art/lib/look.py
#   scripts/room.sh Rain --faults   and list what floats, flickers or is inside out
#   ... --as-is                     without building it again first
#
# Uses Blender 5.0 if BLENDER names it or it is where it installs itself;
# otherwise uv (https://docs.astral.sh/uv/) fetches the same thing as a
# Python module, which is what a cloud session wants.
set -euo pipefail
cd "$(dirname "$0")/.."

look=0; faults=0; build=1; rooms=(); closer=()
while [ $# -gt 0 ]; do
  word=$1; shift
  case "$word" in
    --look) look=1 ;;
    --faults) faults=1 ;;
    --as-is) build=0 ;;
    --parts) closer+=("$word") ;;
    --part|--view) closer+=("$word" "$1"); shift ;;
    --all) for f in Art/rooms/*.py; do rooms+=("$(basename "$f" .py)"); done ;;
    -*) echo "room.sh: what is $word?" >&2; exit 1 ;;
    *) rooms+=("$word") ;;
  esac
done
if [ ${#rooms[@]} = 0 ]; then sed -n '2,13p' "$0" | cut -c3-; exit 1; fi

if [ -z "${BLENDER:-}" ]; then
  for try in \
    "/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
    "/Applications/Blender.app/Contents/MacOS/Blender" \
    "$(command -v blender || true)"; do
    if [ -x "$try" ] && "$try" --version | grep -q "^Blender 5\.0"; then BLENDER=$try; break; fi
  done
fi
# Otherwise Python goes through a set in another order every time, and no two builds of a room are the same.
export PYTHONHASHSEED=0
run() {
  local script=$1; shift
  if [ -n "${BLENDER:-}" ]; then
    "$BLENDER" -b --factory-startup --python-use-system-env --python-exit-code 1 -P "$script" -- "$@"
  else
    # bmesh and mathutils cannot be imported until bpy has been, so that comes first whatever a room says.
    uv run --no-project --python 3.11 --with "bpy==5.0.1" python -c '
import bpy, os, runpy, sys
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")' "$script" -- "$@"
  fi
}

for id in "${rooms[@]}"; do
  if [ ! -f "Art/rooms/$id.py" ]; then echo "room.sh: there is no Art/rooms/$id.py" >&2; exit 1; fi
  if [ $build = 1 ]; then
    run "Art/rooms/$id.py" | grep -a "^\[kit\]\|Error\|error" || { echo "room.sh: $id did not build" >&2; exit 1; }
  fi
  if [ $faults = 1 ]; then run Art/lib/faults.py "$id" | grep -a "^\[faults\]\|Error"; fi
  if [ $look = 1 ]; then run Art/lib/look.py "$id" ${closer[@]+"${closer[@]}"} | grep -a "^\[look\]\|Error"; fi
done

#!/usr/bin/env bash
# Builds rooms from Art/rooms/<Id>.py, and takes pictures of them. Needs no Unity.
#
#   scripts/room.sh Rain            build one room (or several, or --all)
#   scripts/room.sh Rain --look     and render it to dist/look/Rain.jpg
#
# Uses Blender 5.0 if BLENDER names it or it is where it installs itself;
# otherwise uv (https://docs.astral.sh/uv/) fetches the same thing as a
# Python module, which is what a cloud session wants.
set -euo pipefail
cd "$(dirname "$0")/.."

look=0; rooms=()
for word in "$@"; do
  case "$word" in
    --look) look=1 ;;
    --all) for f in Art/rooms/*.py; do rooms+=("$(basename "$f" .py)"); done ;;
    -*) echo "room.sh: what is $word?" >&2; exit 1 ;;
    *) rooms+=("$word") ;;
  esac
done
if [ ${#rooms[@]} = 0 ]; then sed -n '2,9p' "$0" | cut -c3-; exit 1; fi

if [ -z "${BLENDER:-}" ]; then
  for try in \
    "/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
    "/Applications/Blender.app/Contents/MacOS/Blender" \
    "$(command -v blender || true)"; do
    if [ -x "$try" ] && "$try" --version | grep -q "^Blender 5\.0"; then BLENDER=$try; break; fi
  done
fi
run() {
  local script=$1; shift
  if [ -n "${BLENDER:-}" ]; then
    "$BLENDER" -b --factory-startup --python-exit-code 1 -P "$script" -- "$@"
  else
    uv run --no-project --python 3.11 --with "bpy==5.0.1" python "$script" -- "$@"
  fi
}

for id in "${rooms[@]}"; do
  if [ ! -f "Art/rooms/$id.py" ]; then echo "room.sh: there is no Art/rooms/$id.py" >&2; exit 1; fi
  run "Art/rooms/$id.py" | grep -a "^\[kit\]\|Error\|error" || { echo "room.sh: $id did not build" >&2; exit 1; }
  if [ $look = 1 ]; then run Art/lib/look.py "$id" | grep -a "^\[look\]\|Error"; fi
done

#!/usr/bin/env bash
# Builds every room, puts the world together and bakes its light, with nobody at the editor.
#
#   scripts/world.sh           a quick bake, a few minutes: right for looking at your own room
#   scripts/world.sh --final   the one people see
#   scripts/world.sh --cpu     on the processor: slower, but it needs no graphics memory
#
# Close the project in Unity first. UNITY says where the editor is if it
# is not in the usual place.
set -euo pipefail
cd "$(dirname "$0")/.."

version=$(sed -n 's/^m_EditorVersion: //p' ProjectSettings/ProjectVersion.txt)
if [ -z "${UNITY:-}" ]; then
  for try in \
    "/c/Program Files/Unity/Hub/Editor/$version/Editor/Unity.exe" \
    "$HOME/Unity/Hub/Editor/$version/Editor/Unity" \
    "/opt/unity/Editor/Unity" \
    "/Applications/Unity/Hub/Editor/$version/Unity.app/Contents/MacOS/Unity"; do
    if [ -x "$try" ]; then UNITY=$try; break; fi
  done
fi
if [ -z "${UNITY:-}" ]; then
  echo "world.sh: no Unity $version found; set UNITY to the editor" >&2
  exit 1
fi

args=()
for word in "$@"; do
  case "$word" in
    --final) args+=(-final) ;;
    --cpu) args+=(-cpu) ;;
    *) echo "world.sh: what is $word?" >&2; exit 1 ;;
  esac
done
mkdir -p Logs
echo "world.sh: working; Logs/world.log says how far it is"
if "$UNITY" -batchmode -projectPath . -executeMethod Udurgh.Editor.WorldTools.Batch -logFile Logs/world.log "${args[@]}"; then
  echo "world.sh: done. The world is in Assets/Udurgh/World/LosPetitUsagi.unity"
else
  grep -aE "error CS|Exception|the bake did not" Logs/world.log | sort -u | head -20 >&2 || true
  echo "world.sh: failed; see Logs/world.log" >&2
  exit 1
fi

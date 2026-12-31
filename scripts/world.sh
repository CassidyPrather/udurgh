#!/usr/bin/env bash
# Builds every room, puts the world together and bakes its light, with nobody at the editor.
#
#   scripts/world.sh --cpu           a quick bake, twenty minutes
#   scripts/world.sh --final --cpu   the one people see: up to 80 minutes on twelve threads
#   scripts/world.sh --final --glim  the same in a quarter of the time, on the graphics card
#
# --glim uses Glim, and installs it first (scripts/glim.sh). --cpu bakes on the processor. With neither,
# Unity uses the graphics card in its own way, which here usually never ends (docs/BAKING.md).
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

# The editor holds this open for as long as it has the project.
if [ -f Temp/UnityLockfile ] && ! rm Temp/UnityLockfile 2>/dev/null; then
  echo "world.sh: the project is open in Unity; close it first" >&2
  exit 1
fi

args=()
for word in "$@"; do
  case "$word" in
    --final) args+=(-final) ;;
    --cpu) args+=(-cpu) ;;
    --glim) args+=(-glim); scripts/glim.sh ;;
    *) echo "world.sh: what is $word?" >&2; exit 1 ;;
  esac
done
mkdir -p Logs
echo "world.sh: working; Logs/world.log says how far it is"
# For Windows whatever the project was last on: a bake for Android cannot read the coloured glass the sun comes through.
if "$UNITY" -batchmode -projectPath . -buildTarget Win64 -executeMethod Udurgh.Editor.WorldTools.Batch -logFile Logs/world.log "${args[@]}"; then
  echo "world.sh: done. The world is in Assets/Udurgh/World/LosPetitUsagi.unity"
else
  grep -aE "error CS|Exception|the bake did not" Logs/world.log | sort -u | head -20 >&2 || true
  echo "world.sh: failed; see Logs/world.log" >&2
  exit 1
fi

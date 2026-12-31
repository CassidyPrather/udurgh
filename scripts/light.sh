#!/usr/bin/env bash
# The baked world, to and from the GitHub release called "light".
#
#   scripts/light.sh pull     download the last published bake into Assets/Udurgh/World
#   scripts/light.sh push     publish the one that is there
#
# Close the project in Unity first. Needs gh (https://cli.github.com).
set -euo pipefail
cd "$(dirname "$0")/.."

world=Assets/Udurgh/World
parcel=dist/light.tar.gz
if [ -f Temp/UnityLockfile ] && ! rm Temp/UnityLockfile 2>/dev/null; then
  echo "light.sh: the project is open in Unity; close it first" >&2
  exit 1
fi
mkdir -p dist

case "${1:-}" in
  push)
    if [ ! -f "$world/LosPetitUsagi.unity" ] || [ ! -d "$world/LosPetitUsagi" ]; then
      echo "light.sh: there is no baked world here; run scripts/world.sh first" >&2
      exit 1
    fi
    git rev-parse HEAD > "$world/baked-from.txt"
    # The scene points at the compiled Udon programs, which are not in git either.
    tar -czf "$parcel" --exclude=world.json --exclude=world.json.meta --exclude=VRCLightVolumes/Temp --exclude=VRCLightVolumes/Temp.meta "$world" Assets/SerializedUdonPrograms
    if ! gh release view light >/dev/null 2>&1; then
      gh release create light --prerelease --title "Baked light" \
        --notes "The world, put together and lit. scripts/light.sh pull puts it where it goes."
    fi
    gh release upload light "$parcel" --clobber
    echo "light.sh: published $(du -h "$parcel" | cut -f1) baked from $(git rev-parse --short HEAD)"
    ;;
  pull)
    gh release download light --pattern light.tar.gz --dir dist --clobber
    # Unpacked next to the old one first. A parcel that is damaged, or a full disk, leaves what is there as it was.
    fresh=dist/light.new
    rm -rf "$fresh"
    mkdir -p "$fresh"
    tar -xzf "$parcel" -C "$fresh"
    test -f "$fresh/$world/LosPetitUsagi.unity"
    find "$world" -mindepth 1 -maxdepth 1 ! -name 'world.json*' -exec rm -rf {} +
    cp -R "$fresh/." .
    rm -rf "$fresh"
    echo "light.sh: baked from $(cut -c1-7 "$world/baked-from.txt"); this is $(git rev-parse --short HEAD)"
    ;;
  *) sed -n '2,7p' "$0" | cut -c3-; exit 1 ;;
esac

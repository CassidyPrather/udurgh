#!/usr/bin/env bash
# Installs Glim (https://github.com/z3y/glim, MIT) into this copy of the project: the lightmapper that
# scripts/world.sh --glim uses. It needs a graphics card with Vulkan. Git ignores it.
#
#   scripts/glim.sh            install, or do nothing if it is there
#   scripts/glim.sh remove     take it out again
set -euo pipefail
cd "$(dirname "$0")/.."

version=0.19.0
sum=fe11524c7c58f6d7a3b235b513bd1fd8aeed3a8f335b262e25d17bf773f0fecb
name=io.github.z3y.glim
place=Packages/$name

case "${1:-}" in
  remove)
    rm -rf "$place"
    echo "glim.sh: taken out"
    ;;
  "")
    if grep -qs "\"version\": \"$version\"" "$place/package.json"; then
      echo "glim.sh: $version is there"
      exit 0
    fi
    mkdir -p dist
    curl -fsSL -o dist/glim.zip "https://github.com/z3y/glim/releases/download/v$version/$name-$version.zip"
    echo "$sum  dist/glim.zip" | sha256sum -c - >/dev/null
    rm -rf "$place"
    mkdir -p "$place"
    python -m zipfile -e dist/glim.zip "$place"
    rm dist/glim.zip
    echo "glim.sh: installed $version"
    ;;
  *) sed -n '2,6p' "$0" | cut -c3-; exit 1 ;;
esac

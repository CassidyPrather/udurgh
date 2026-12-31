#!/usr/bin/env bash
# Every machine has a copy of the repository of its own, so that no two of them build over each other.
set -euo pipefail
if [ ! -d /work/udurgh/.git ]; then
  git clone --branch "${BRANCH:-main}" "${REPO:-https://github.com/CassidyPrather/udurgh.git}" /work/udurgh
fi
cd /work/udurgh
exec "$@"

#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
make -C "${SOURCE_DIR}/vendor/rf-tools/build" -B starmeteo
make -C "${SOURCE_DIR}/vendor/rpitx/src/librpitx" -B librpitx
install -d "${SOURCE_DIR}/bin"
install -m 0755 "${SOURCE_DIR}/vendor/rf-tools/build/starmeteo" \
  "${SOURCE_DIR}/bin/starmeteo"
"${CXX:-c++}" -std=c++11 -Wall -O3 -Wno-unused-variable \
  -I"${SOURCE_DIR}/vendor/rpitx/src" \
  -o "${SOURCE_DIR}/bin/pocsag" \
  "${SOURCE_DIR}/vendor/rpitx/src/pocsag/pocsag.cpp" \
  "${SOURCE_DIR}/vendor/rpitx/src/librpitx/librpitx.a" \
  -lm -lrt -lpthread

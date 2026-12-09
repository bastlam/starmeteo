#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
make -C "${SOURCE_DIR}/vendor/rf-tools/build" -B starmeteo
install -d "${SOURCE_DIR}/bin"
install -m 0755 "${SOURCE_DIR}/vendor/rf-tools/build/starmeteo" \
  "${SOURCE_DIR}/bin/starmeteo"

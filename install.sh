#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="${INSTALL_DIR:-/home/bastien/starmeteoV2}"
OWNER="${STARMETEO_OWNER:-bastien:bastien}"
VENDOR_RF_TOOLS="${SOURCE_DIR}/vendor/rf-tools"
VENDOR_RPITX="${SOURCE_DIR}/vendor/rpitx"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Ce script doit être lancé avec sudo." >&2
  exit 1
fi

install -d -m 0755 "${INSTALL_DIR}/bin"
echo "Compilation de l'encodeur rf-tools épinglé..."
make -C "${VENDOR_RF_TOOLS}/build" -B starmeteo
echo "Compilation du transmetteur rpitx épinglé..."
make -C "${VENDOR_RPITX}/src/librpitx" -B librpitx
"${CXX:-c++}" -std=c++11 -Wall -O3 -Wno-unused-variable \
  -I"${VENDOR_RPITX}/src" \
  -o "${SOURCE_DIR}/pocsag" \
  "${VENDOR_RPITX}/src/pocsag/pocsag.cpp" \
  "${VENDOR_RPITX}/src/librpitx/librpitx.a" \
  -lm -lrt -lpthread
install -m 0755 "${VENDOR_RF_TOOLS}/build/starmeteo" "${INSTALL_DIR}/bin/starmeteo"
install -m 0755 "${SOURCE_DIR}/pocsag" "${INSTALL_DIR}/bin/pocsag"
rm -f "${SOURCE_DIR}/pocsag"

if [[ "$(readlink -f "${SOURCE_DIR}")" != "$(readlink -f "${INSTALL_DIR}")" ]]; then
  install -m 0755 "${SOURCE_DIR}/starmeteo_v2.py" "${INSTALL_DIR}/starmeteo_v2.py"
  install -m 0755 "${SOURCE_DIR}/tui.py" "${INSTALL_DIR}/tui.py"
  install -m 0644 "${SOURCE_DIR}/config.default.json" "${INSTALL_DIR}/config.default.json"
else
  chmod 0755 "${INSTALL_DIR}/starmeteo_v2.py" "${INSTALL_DIR}/tui.py"
  chmod 0644 "${INSTALL_DIR}/config.default.json"
fi
if [[ ! -e "${INSTALL_DIR}/config.json" ]]; then
  install -m 0640 -o "${OWNER%%:*}" -g "${OWNER#*:}" \
    "${SOURCE_DIR}/config.default.json" "${INSTALL_DIR}/config.json"
fi
chown -R "${OWNER}" "${INSTALL_DIR}/config.json" "${INSTALL_DIR}/config.default.json" \
  "${INSTALL_DIR}/starmeteo_v2.py" "${INSTALL_DIR}/tui.py"

install -m 0644 "${SOURCE_DIR}/systemd/starmeteo-v2.service" \
  /etc/systemd/system/starmeteo-v2.service
ln -sfn "${INSTALL_DIR}/tui.py" /usr/local/bin/starmeteo-config
systemctl daemon-reload
systemctl enable --now starmeteo-v2.service

"${INSTALL_DIR}/starmeteo_v2.py" --config "${INSTALL_DIR}/config.json" validate
systemctl --no-pager --full status starmeteo-v2.service || true
echo
echo "Installation V2 prête. TUI: starmeteo-config"

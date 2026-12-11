#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_USER="${STARMETEO_USER:-${SUDO_USER:-}}"
if [[ -z "${TARGET_USER}" || "${TARGET_USER}" == "root" ]]; then
  TARGET_USER="$(stat -c '%U' "${SOURCE_DIR}")"
fi
TARGET_HOME="$(getent passwd "${TARGET_USER}" | cut -d: -f6)"
if [[ -z "${TARGET_HOME}" || "${TARGET_HOME}" == "/" ]]; then
  echo "Impossible de déterminer le dossier personnel de ${TARGET_USER}." >&2
  exit 1
fi
TARGET_GROUP="$(id -gn "${TARGET_USER}")"
INSTALL_DIR="${INSTALL_DIR:-${TARGET_HOME}/starmeteoV2}"
OWNER="${STARMETEO_OWNER:-${TARGET_USER}:${TARGET_GROUP}}"
VENDOR_RF_TOOLS="${SOURCE_DIR}/vendor/rf-tools"
VENDOR_RPITX="${SOURCE_DIR}/vendor/rpitx"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Ce script doit être lancé avec sudo." >&2
  exit 1
fi

install -d -m 0755 "${INSTALL_DIR}/bin"
echo "Compilation de l'encodeur rf-tools épinglé..."
make -C "${VENDOR_RF_TOOLS}/build" -B starmeteo
SYSTEM_POCSAG="${SYSTEM_POCSAG:-/usr/local/bin/pocsag}"
if [[ -x "${SYSTEM_POCSAG}" ]]; then
  echo "Utilisation du transmetteur rpitx installé: ${SYSTEM_POCSAG}"
  install -m 0755 "${SYSTEM_POCSAG}" "${SOURCE_DIR}/pocsag"
else
  echo "Compilation du transmetteur rpitx épinglé..."
  make -C "${VENDOR_RPITX}/src/librpitx" -B librpitx
  "${CXX:-c++}" -std=c++11 -Wall -O3 -Wno-unused-variable \
    -I"${VENDOR_RPITX}/src" \
    -o "${SOURCE_DIR}/pocsag" \
    "${VENDOR_RPITX}/src/pocsag/pocsag.cpp" \
    "${VENDOR_RPITX}/src/librpitx/librpitx.a" \
    -lm -lrt -lpthread
fi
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
LOG_DIR="${INSTALL_DIR}/logs"
install -d -m 0755 -o "${OWNER%%:*}" -g "${OWNER#*:}" "${LOG_DIR}"

python3 - "${SOURCE_DIR}/systemd/starmeteo-v2.service" \
  /etc/systemd/system/starmeteo-v2.service "${INSTALL_DIR}" <<'PY'
import sys

source, target, install_dir = sys.argv[1:]
with open(source, "r") as handle:
    content = handle.read()
content = content.replace("@INSTALL_DIR@", install_dir)
with open(target, "w") as handle:
    handle.write(content)
PY
chmod 0644 /etc/systemd/system/starmeteo-v2.service

python3 - "${INSTALL_DIR}/config.json" "${INSTALL_DIR}" <<'PY'
import json
import os
import sys
import tempfile

config_path, install_dir = sys.argv[1:]
with open(config_path, "r") as handle:
    config = json.load(handle)
for key in ("encoder", "pocsag"):
    path = config["paths"][key]
    if not os.path.isabs(path):
        config["paths"][key] = os.path.join(install_dir, path)
temporary_path = config_path + ".tmp"
with open(temporary_path, "w") as handle:
    json.dump(config, handle, indent=2, ensure_ascii=False)
    handle.write("\n")
os.chmod(temporary_path, 0o640)
os.replace(temporary_path, config_path)
PY
chown "${OWNER}" "${INSTALL_DIR}/config.json"
ln -sfn "${INSTALL_DIR}/tui.py" /usr/local/bin/starmeteo-config
systemctl daemon-reload
systemctl enable --now starmeteo-v2.service

"${INSTALL_DIR}/starmeteo_v2.py" --config "${INSTALL_DIR}/config.json" validate
systemctl --no-pager --full status starmeteo-v2.service || true
echo
echo "Installation V2 prête. TUI: starmeteo-config"

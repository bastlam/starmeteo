#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${INSTALL_DIR:-/home/bastien/starmeteoV2}"
SERVICE_NAME="starmeteo-v2.service"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
LAUNCHER="/usr/local/bin/starmeteo-config"
PURGE=0

usage() {
  cat <<'EOF'
Usage: sudo ./uninstall.sh [--purge]

Sans option :
  - arrête et désactive le service ;
  - supprime l'unité systemd et le lanceur /usr/local/bin/starmeteo-config ;
  - conserve les sources et config dans /home/bastien/starmeteoV2.

Avec --purge :
  - effectue les opérations ci-dessus ;
  - supprime aussi /home/bastien/starmeteoV2, binaires inclus.

L'installation historique /home/bastien/starmeteo et son contenu ne sont
jamais supprimés.
EOF
}

case "${1:-}" in
  "")
    ;;
  --purge)
    PURGE=1
    ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    echo "Option inconnue: $1" >&2
    usage >&2
    exit 2
    ;;
esac

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Ce script doit être lancé avec sudo." >&2
  exit 1
fi

if systemctl list-unit-files "${SERVICE_NAME}" --no-pager 2>/dev/null \
  | grep -q "^${SERVICE_NAME}"; then
  systemctl stop "${SERVICE_NAME}" 2>/dev/null || true
  systemctl disable "${SERVICE_NAME}" 2>/dev/null || true
fi

rm -f "${SERVICE_PATH}"
systemctl daemon-reload
systemctl reset-failed "${SERVICE_NAME}" 2>/dev/null || true

if [[ -L "${LAUNCHER}" ]] && \
  [[ "$(readlink -f "${LAUNCHER}")" == "${INSTALL_DIR}/tui.py" ]]; then
  rm -f "${LAUNCHER}"
fi

rm -f /tmp/starmeteo-update.lock

if [[ "${PURGE}" -eq 1 ]]; then
  resolved_install_dir="$(readlink -f "${INSTALL_DIR}")"
  case "${resolved_install_dir}" in
    /|/home|/home/bastien|/home/bastien/starmeteo)
      echo "Refus de supprimer un dossier protégé: ${resolved_install_dir}" >&2
      exit 1
      ;;
  esac
  rm -rf -- "${resolved_install_dir}"
  echo "StarMeteo V2 désinstallé et ${resolved_install_dir} supprimé."
else
  echo "Intégration système supprimée."
  echo "Sources et configuration conservées dans ${INSTALL_DIR}."
  echo "Pour supprimer aussi les binaires et la configuration :"
  echo "  sudo ${INSTALL_DIR}/uninstall.sh --purge"
fi

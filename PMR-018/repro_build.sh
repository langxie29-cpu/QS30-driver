#!/usr/bin/env bash
# PMR-018 reproducible clean build for PMR-017 firmware (r1 vs r2).
# Usage: ./repro_build.sh <new-empty-dir>
# No flash / upload commands anywhere.
set -euo pipefail

die() { echo "[ERROR] $*" >&2; exit 1; }
log() { echo "[INFO ] $*"; }

# ---- Workdir check: must be PMR-018 --------------------------------------
WORKDIR_BASE="${PWD}"
[ "$(basename "${WORKDIR_BASE}")" = "PMR-018" ] \
  || die "current working directory must be PMR-018, got: ${WORKDIR_BASE}"

# ---- Argument 1: a brand-new empty directory ----------------------------
[ "$#" -eq 1 ] || die "usage: $0 <new-empty-dir>"
OUT_DIR="$1"
[ -n "${OUT_DIR}" ] || die "empty output directory path"
if [ -e "${OUT_DIR}" ]; then
  [ -d "${OUT_DIR}" ] || die "argument is not a directory: ${OUT_DIR}"
  if [ -n "$(ls -A "${OUT_DIR}" 2>/dev/null)" ]; then
    die "target directory is not empty: ${OUT_DIR}"
  fi
else
  mkdir -p "${OUT_DIR}"
fi
OUT_DIR="$(realpath "${OUT_DIR}")"
log "Output directory: ${OUT_DIR}"

# ---- Environment: realpath PLATFORMIO_CORE_DIR, existing pio, no telemetry
export PLATFORMIO_CORE_DIR="$(realpath "${PLATFORMIO_CORE_DIR:-${HOME}/.platformio}")"
export PLATFORMIO_SETTING_ENABLE_TELEMETRY=false
export PLATFORMIO_NO_ANSI=true
log "PLATFORMIO_CORE_DIR=${PLATFORMIO_CORE_DIR}"

PIO="${PIO_CMD:-$(command -v platformio || true)}"
[ -n "${PIO}" ] || die "platformio executable not found"
[ -x "${PIO}" ] || die "platformio not executable: ${PIO}"
log "platformio: ${PIO} ($("${PIO}" --version 2>/dev/null | head -n 1 || true))"

# ---- Source firmware -----------------------------------------------------
SRC="$(realpath ../PMR-017/firmware)"
[ -d "${SRC}" ] || die "source firmware dir not found: ${SRC}"

# ---- Log directory (kept for inspection) --------------------------------
LOG_DIR="${OUT_DIR}/logs"
mkdir -p "${LOG_DIR}"
log "Logs: ${LOG_DIR}"

# ---- Helper: prepare + build one variant ---------------------------------
prepare_and_build() {
  local variant="$1"      # r1 | r2
  local dest="${OUT_DIR}/${variant}"
  local sdksrc="sdkconfig.esp32s3"
  local sdkfile="/dev/null"

  log "=== [${variant}] copying firmware from ${SRC} -> ${dest}"
  cp -a "${SRC}" "${dest}"
  [ -f "${dest}/sdkconfig.defaults" ] || die "${variant}: sdkconfig.defaults missing"

  # Append reproducible build flag (idempotent: only if not present)
  if ! grep -q '^CONFIG_APP_REPRODUCIBLE_BUILD=y$' "${dest}/sdkconfig.defaults"; then
    printf '\nCONFIG_APP_REPRODUCIBLE_BUILD=y\n' >> "${dest}/sdkconfig.defaults"
  fi
  log "=== [${variant}] sdkconfig.defaults:"
  tail -n 5 "${dest}/sdkconfig.defaults"

  [ ! -e "${dest}/.pio" ] || die "dirty firmware source"

  # Build (no upload/flash)
  log "=== [${variant}] platformio run -d ${dest} -e esp32s3 -j 4"
  if ! "${PIO}" run -d "${dest}" -e esp32s3 -j 4 \
        > "${LOG_DIR}/${variant}.build.log" 2>&1; then
    echo "--- tail ${LOG_DIR}/${variant}.build.log ---" >&2
    tail -n 80 "${LOG_DIR}/${variant}.build.log" >&2
    die "${variant}: build failed"
  fi
  log "=== [${variant}] build OK -> ${LOG_DIR}/${variant}.build.log"

  # Verify sdkconfig.esp32s3: 8MB flash size + reproducible build
  sdkfile="${dest}/sdkconfig.esp32s3"
  [ -f "${sdkfile}" ] || die "${variant}: ${sdkfile} not found"
  cp "${sdkfile}" "${LOG_DIR}/${variant}.sdkconfig.esp32s3"
  {
    echo "--- [${variant}] sdkconfig.esp32s3: flash size / reproducible ---"
    grep -E 'CONFIG_ESPTOOLPY_FLASHSIZE|CONFIG_APP_REPRODUCIBLE_BUILD' "${sdkfile}" || true
  } | tee "${LOG_DIR}/${variant}.sdkconfig-check.txt"

  grep -q '^CONFIG_APP_REPRODUCIBLE_BUILD=y$' "${sdkfile}" \
    || die "${variant}: CONFIG_APP_REPRODUCIBLE_BUILD=y missing in sdkconfig.esp32s3"
  # 8MB flash: expect CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y and _FLASHSIZE="8MB"
  grep -q '^CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y$' "${sdkfile}" \
    || die "${variant}: 8MB flash size not enabled in sdkconfig.esp32s3"

  local bin="${dest}/.pio/build/esp32s3/firmware.bin"
  [ -f "${bin}" ] || die "${variant}: firmware.bin not found: ${bin}"
  log "=== [${variant}] firmware.bin size: $(stat -c '%s' "${bin}") bytes"
  sha256sum "${bin}" | tee "${LOG_DIR}/${variant}.firmware.sha256"
}

# ---- Build r1 and r2 ------------------------------------------------------
prepare_and_build r1
prepare_and_build r2

# ---- Compare firmware.bin via sha256 and cmp ----------------------------
BIN1="${OUT_DIR}/r1/.pio/build/esp32s3/firmware.bin"
BIN2="${OUT_DIR}/r2/.pio/build/esp32s3/firmware.bin"
{
  echo "=== SHA256 comparison ==="
  sha256sum "${BIN1}" "${BIN2}"
  echo "=== cmp comparison ==="
} | tee "${LOG_DIR}/compare.txt"

if cmp -s "${BIN1}" "${BIN2}"; then
  echo "cmp: IDENTICAL (byte-for-byte)" | tee -a "${LOG_DIR}/compare.txt"
  log "REPRODUCIBLE BUILD CONFIRMED: r1 and r2 firmware.bin are identical"
else
  echo "cmp: DIFFERENT" | tee -a "${LOG_DIR}/compare.txt"
  cmp -l "${BIN1}" "${BIN2}" | head -n 20 >> "${LOG_DIR}/compare.txt" || true
  die "firmware.bin differs between r1 and r2 (see ${LOG_DIR}/compare.txt)"
fi

log "Done. Logs kept in: ${LOG_DIR}"

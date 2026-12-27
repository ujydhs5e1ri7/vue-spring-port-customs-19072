#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
PATCH_FILE="${PATCH_OVERRIDE:-${SCRIPT_DIR}/reference.patch}"

if [[ ! -f "${PATCH_FILE}" ]]; then
  echo "Error: patch file not found at ${PATCH_FILE}" >&2
  exit 1
fi

cd "${ROOT_DIR}"

if command -v git >/dev/null 2>&1; then
  if git apply --check "${PATCH_FILE}" 2>/dev/null; then
    git apply "${PATCH_FILE}"
    echo "[solve.sh] Applied $(basename "${PATCH_FILE}") cleanly via git apply."
  elif git apply --reverse --check "${PATCH_FILE}" 2>/dev/null; then
    echo "[solve.sh] $(basename "${PATCH_FILE}") is already applied."
  else
    echo "Error: $(basename "${PATCH_FILE}") does not apply cleanly to workspace/." >&2
    exit 1
  fi
else
  patch -p1 --forward < "${PATCH_FILE}"
  echo "[solve.sh] Applied $(basename "${PATCH_FILE}") cleanly via patch."
fi

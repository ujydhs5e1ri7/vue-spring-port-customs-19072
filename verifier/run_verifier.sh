#!/usr/bin/env bash
set -euo pipefail

PROJECT_NAME="${COMPOSE_PROJECT_NAME:-ch19072}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
MODE="${1:-single}"

cd "${ROOT_DIR}"

ensure_verifier_ready() {
  docker compose -p "${PROJECT_NAME}" --profile verify up -d --wait backend frontend verifier >/dev/null
}

run_pytest_suite() {
  local t0 t1 elapsed rc
  ensure_verifier_ready
  t0=$(date +%s)
  set +e
  docker compose -p "${PROJECT_NAME}" --profile verify exec -T verifier \
    pytest -v --tb=short \
    /verifier/test_api_contract.py \
    /verifier/test_release_concurrency.py \
    /verifier/test_e2e_playwright.py
  rc=$?
  set -e
  t1=$(date +%s)
  elapsed=$((t1 - t0))
  if [[ "${rc}" -eq 0 ]]; then
    docker compose -p "${PROJECT_NAME}" --profile verify exec -T verifier \
      python3 /verifier/measure_latency.py || true
  fi
  echo "VERIFIER_ELAPSED_SECONDS=${elapsed}"
  return "${rc}"
}

rebuild_and_restart_app() {
  docker compose -p "${PROJECT_NAME}" down -v --remove-orphans >/dev/null 2>&1 || true
  docker compose -p "${PROJECT_NAME}" build backend frontend >/dev/null
  docker compose -p "${PROJECT_NAME}" up -d --wait >/dev/null
}

run_repro_check() {
  mkdir -p "${ROOT_DIR}/audit"
  local out="${ROOT_DIR}/audit/repro_hashes.txt"
  : > "${out}"

  echo "=== Cold Build Reproducibility Check (seed=419072) ===" | tee -a "${out}"
  docker compose -p "${PROJECT_NAME}" --profile verify build verifier >/dev/null

  local hashes=()
  for run in 1 2; do
    docker compose -p "${PROJECT_NAME}" --profile verify down -v --remove-orphans >/dev/null 2>&1 || true
    local b0 b1 build_s u0 u1 up_s containers hash
    b0=$(date +%s)
    docker compose -p "${PROJECT_NAME}" build --no-cache
    b1=$(date +%s)
    build_s=$((b1 - b0))

    u0=$(date +%s)
    docker compose -p "${PROJECT_NAME}" up -d --wait
    u1=$(date +%s)
    up_s=$((u1 - u0))

    containers=$(docker compose -p "${PROJECT_NAME}" ps --format '{{.Service}}:{{.State}}:{{.Health}}' | sort | paste -sd ',' -)
    docker compose -p "${PROJECT_NAME}" --profile verify up -d verifier >/dev/null
    hash=$(docker compose -p "${PROJECT_NAME}" --profile verify exec -T verifier \
      python3 -c 'from db_probes import DbProbes; print(DbProbes().seed_snapshot_sha256())')

    echo "RUN_${run}_COLD_BUILD_SECONDS=${build_s}" | tee -a "${out}"
    echo "RUN_${run}_UP_WAIT_SECONDS=${up_s}" | tee -a "${out}"
    echo "RUN_${run}_CONTAINERS=${containers}" | tee -a "${out}"
    echo "RUN_${run}_SEED_419072_SHA256=${hash}" | tee -a "${out}"
    hashes+=("${hash}")
  done

  if [[ "${hashes[0]}" != "${hashes[1]}" ]]; then
    echo "ERROR: Seed snapshot hashes diverged: ${hashes[0]} vs ${hashes[1]}" | tee -a "${out}"
    exit 1
  fi
  echo "REPRO_HASH_MATCH=IDENTICAL" | tee -a "${out}"
  echo "SEED_419072_SHA256=${hashes[0]}" | tee -a "${out}"
}

if [[ "${MODE}" == "single" ]]; then
  echo "[verifier] Running behavior-only suite against running stack (project=${PROJECT_NAME})..."
  run_pytest_suite
  exit $?
fi

if [[ "${MODE}" == "--repro" ]]; then
  run_repro_check
  exit 0
fi

if [[ "${MODE}" != "--matrix" && "${MODE}" != "--all" ]]; then
  echo "Usage: $0 [single|--repro|--matrix|--all]" >&2
  exit 2
fi

if [[ "${MODE}" == "--all" ]]; then
  run_repro_check
fi

mkdir -p "${ROOT_DIR}/audit"
BACKUP_DIR="$(mktemp -d)"
cp -a "${ROOT_DIR}/workspace" "${BACKUP_DIR}/workspace"

restore_workspace() {
  rm -rf "${ROOT_DIR}/workspace"
  cp -a "${BACKUP_DIR}/workspace" "${ROOT_DIR}/workspace"
  rm -rf "${BACKUP_DIR}"
}
trap restore_workspace EXIT

reset_workspace() {
  rm -rf "${ROOT_DIR}/workspace"
  cp -a "${BACKUP_DIR}/workspace" "${ROOT_DIR}/workspace"
}

apply_patch() {
  local patch_file="$1"
  if command -v git >/dev/null 2>&1; then
    git apply "${patch_file}"
  else
    patch -p1 < "${patch_file}"
  fi
}

echo "=== [Matrix 1/6] NOP (unpatched baseline; expected FAIL) ==="
reset_workspace
rebuild_and_restart_app
set +e
run_pytest_suite 2>&1 | tee "${ROOT_DIR}/audit/nop_result.txt"
NOP_RC=${PIPESTATUS[0]}
set -e
echo "NOP_EXIT_CODE=${NOP_RC}" | tee -a "${ROOT_DIR}/audit/nop_result.txt"
if [[ "${NOP_RC}" -eq 0 ]]; then
  echo "ERROR: NOP unexpectedly passed!" >&2
  exit 1
fi

echo "=== [Matrix 2/6] ORACLE (solution/solve.sh; expected PASS) ==="
reset_workspace
bash "${ROOT_DIR}/solution/solve.sh"
rebuild_and_restart_app
set +e
run_pytest_suite 2>&1 | tee "${ROOT_DIR}/audit/oracle_result.txt"
ORACLE_RC=${PIPESTATUS[0]}
set -e
echo "ORACLE_EXIT_CODE=${ORACLE_RC}" | tee -a "${ROOT_DIR}/audit/oracle_result.txt"
if [[ "${ORACLE_RC}" -ne 0 ]]; then
  echo "ERROR: ORACLE failed!" >&2
  exit 1
fi

echo "=== [Matrix 3/6] ALT_IMPL (solution/alt_impl/apply_alt_impl.sh; expected PASS) ==="
reset_workspace
bash "${ROOT_DIR}/solution/alt_impl/apply_alt_impl.sh"
rebuild_and_restart_app
set +e
run_pytest_suite 2>&1 | tee "${ROOT_DIR}/audit/alt_impl_result.txt"
ALT_RC=${PIPESTATUS[0]}
set -e
echo "ALT_IMPL_EXIT_CODE=${ALT_RC}" | tee -a "${ROOT_DIR}/audit/alt_impl_result.txt"
if [[ "${ALT_RC}" -ne 0 ]]; then
  echo "ERROR: ALT_IMPL failed!" >&2
  exit 1
fi

: > "${ROOT_DIR}/audit/partial_fail_result.txt"

echo "=== [Matrix 4/6] NEGATIVE A: neg_ui_mock (expected FAIL) ==="
reset_workspace
apply_patch "${ROOT_DIR}/verifier/negative_patches/neg_ui_mock.patch"
rebuild_and_restart_app
echo "=== NEGATIVE A: neg_ui_mock (fakes release and manifest in Pinia without DB persistence) ===" >> "${ROOT_DIR}/audit/partial_fail_result.txt"
set +e
run_pytest_suite 2>&1 | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
NEG_MOCK_RC=${PIPESTATUS[0]}
set -e
echo "NEG_UI_MOCK_EXIT_CODE=${NEG_MOCK_RC}" | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
if [[ "${NEG_MOCK_RC}" -eq 0 ]]; then
  echo "ERROR: neg_ui_mock unexpectedly passed!" >&2
  exit 1
fi

echo "=== [Matrix 5/6] NEGATIVE B: neg_skip_idempotency (expected FAIL) ==="
reset_workspace
apply_patch "${ROOT_DIR}/verifier/negative_patches/neg_skip_idempotency.patch"
rebuild_and_restart_app
{
  echo ""
  echo "=== NEGATIVE B: neg_skip_idempotency (skips Idempotency-Key and If-Match enforcement) ==="
} >> "${ROOT_DIR}/audit/partial_fail_result.txt"
set +e
run_pytest_suite 2>&1 | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
NEG_IDEMP_RC=${PIPESTATUS[0]}
set -e
echo "NEG_SKIP_IDEMPOTENCY_EXIT_CODE=${NEG_IDEMP_RC}" | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
if [[ "${NEG_IDEMP_RC}" -eq 0 ]]; then
  echo "ERROR: neg_skip_idempotency unexpectedly passed!" >&2
  exit 1
fi

echo "=== [Matrix 6/6] NEGATIVE C: neg_validation_bypass (expected FAIL) ==="
reset_workspace
apply_patch "${ROOT_DIR}/verifier/negative_patches/neg_validation_bypass.patch"
rebuild_and_restart_app
{
  echo ""
  echo "=== NEGATIVE C: neg_validation_bypass (skips 422 ProblemDetail fieldErrors validation) ==="
} >> "${ROOT_DIR}/audit/partial_fail_result.txt"
set +e
run_pytest_suite 2>&1 | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
NEG_VAL_RC=${PIPESTATUS[0]}
set -e
echo "NEG_VALIDATION_BYPASS_EXIT_CODE=${NEG_VAL_RC}" | tee -a "${ROOT_DIR}/audit/partial_fail_result.txt"
if [[ "${NEG_VAL_RC}" -eq 0 ]]; then
  echo "ERROR: neg_validation_bypass unexpectedly passed!" >&2
  exit 1
fi

echo "=== FULL MATRIX PASSED: NOP(${NOP_RC}), ORACLE(${ORACLE_RC}), ALT_IMPL(${ALT_RC}), UI_MOCK(${NEG_MOCK_RC}), SKIP_IDEMP(${NEG_IDEMP_RC}), VAL_BYPASS(${NEG_VAL_RC}) ==="

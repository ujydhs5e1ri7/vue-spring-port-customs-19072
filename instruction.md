# Maritime Port Customs-Clearance Console: Full-Stack API Integration Task

## 1. Context & Baseline Workspace

You are maintaining a full-stack Maritime Port Customs-Clearance Console in `workspace/`:

- Backend (`workspace/backend/`): Spring Boot 3.3.5 (Java 21), Spring Data JDBC, Log4j2, Flyway 10.20.1, and PostgreSQL 16 (`postgresql` JDBC 42.7.4), serving REST endpoints under `/api/v1/**` on port `8080`.
- Frontend (`workspace/frontend/`): Vue 3.5.13, Pinia 2.2.8, Axios 1.7.9, Vite 6.0.3, TypeScript 5.7.2, served by Nginx 1.27 (`http://frontend`) making cross-origin API calls to `http://backend:8080`.
- Deterministic Seed (`seed=419072`, `V1__init_schema.sql` + `V2__seed_port_customs.sql`):
  - 4 vessels (`VSL-419072-01` to `VSL-419072-04`) with fixed UTC berth windows (`BERTH-A1`, `BERTH-A2`, `BERTH-B1`, `BERTH-C3`)
  - 96 containers (`CONT-419072-001` to `CONT-419072-096`, 24 per vessel) with exact `NUMERIC(14,2)` duties and `TIMESTAMPTZ` pickup slots
  - 36 customs holds (28 `ACTIVE` holds on `CUSTOMS_HOLD` containers plus 8 `RESOLVED` historical holds)
  - 8 initial customs releases (`REL-419072-001` to `REL-419072-008`)
  - 4 vessel manifest PDF uploads (`MAN-419072-01` to `MAN-419072-04`)

Do not alter or delete the seeded Flyway migrations (`V1__init_schema.sql`, `V2__seed_port_customs.sql`) or modify the seeded berth records in `vessels`. Preserve existing read/health endpoints (`GET /api/v1/health`, `GET /api/v1/vessels`, `GET /api/v1/containers/{id}`, `GET /api/v1/releases`, `GET /api/v1/manifests`).

## 2. Four Coupled Integration Mismatches to Repair

### Mismatch 1: Pagination & Casing Drift (`GET /api/v1/containers`)

Symptom: The Spring Boot API returns camelCase fields (`pageIndex`, `pageSize`, `totalElements`, `totalPages`, `containerNo`, `clearanceStatus`, `dutyAmountUsd`, `berthPickupAt`) with 0-based `page` indexing, while the Pinia store sends 1-based page numbers and reads snake_case keys (`items`, `total_elements`, `container_no`, `clearance_status`, `duty_amount_usd`), leaving the workbench table blank and breaking page 2+ navigation.

Contract:
- `GET /api/v1/containers` accepts 0-based `page` (default `0`), `size` (default `20`), and optional filters `vesselId`, `status`, `q`, ordered deterministically by `id ASC`.
- You may either align the Spring pagination envelope (`{items, pageIndex, pageSize, totalElements, totalPages}`) and Vue client to one consistent contract, OR preserve the Spring `{content, pageIndex, pageSize, totalElements, totalPages}` envelope and normalize requests/responses in a Vue Axios adapter.
- The Vue workbench must show `96` in `data-testid="container-total"`, render 20 rows on page 1 (`CONT-419072-001` through `CONT-419072-020`), advance via `data-testid="page-next"` to 20 disjoint rows on page 2 (`CONT-419072-021` through `CONT-419072-040`), and paginate cleanly through page 5 (`CONT-419072-081` through `CONT-419072-096`).

### Mismatch 2: BigDecimal Duty Precision & UTC Berth-Window Serialization

Symptom:
1. Spring serializes `BigDecimal` duties (`declaredValueUsd`, `dutyAmountUsd`) as decimal strings to avoid floating-point loss, while the Vue total reducer concatenates/coerces strings improperly and renders `$NaN`.
2. Vue's berth-window and release datetime inputs post naive local timestamps (`YYYY-MM-DDTHH:MM`) without UTC offset, causing Spring `OffsetDateTime` deserialization to reject requests with HTTP `400 Bad Request`.

Contract:
- Monetary fields (`declaredValueUsd`, `dutyAmountUsd`, `dutyPaidUsd`, `totalDeclaredDutyUsd`) must preserve exact 2-decimal cent precision matching PostgreSQL `NUMERIC(14,2)` (exact decimal string such as `"1809.68"` or exact JSON decimal number).
- Vue must sum displayed page duties using exact integer-cent arithmetic (never `NaN` or float drift) and render the exact total in `data-testid="page-duty-total"`.
- `PUT /api/v1/containers/{id}/berth-window` accepts `{"berthPickupAt": "2026-10-12T11:30:00Z"}` (UTC ISO-8601 `OffsetDateTime`) and returns HTTP `200 OK` with updated `ETag: "<version>"` and UTC `Z` `berthPickupAt`.
- If `berthPickupAt` falls outside the parent vessel's `[berthWindowStart, berthWindowEnd]`, the backend must reject with HTTP `422 Unprocessable Entity` (`application/problem+json`) containing `fieldErrors[]` for `berthPickupAt` and leave the database unchanged.
- Vue must serialize `<input type="datetime-local">` values to UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SSZ`) before sending to the backend.

### Mismatch 3: CORS Preflight Exposure & Idempotent ETag-Guarded Release (`POST /api/v1/releases`)

Symptom:
1. Spring CORS omits `http://frontend`, `http://localhost:5173`, `http://127.0.0.1:5173`, and `http://port-customs.local:5173`, omits `PUT`/`PATCH`/`DELETE`, omits allowed headers `Idempotency-Key`/`If-Match`/`X-Request-Id`, and hides `ETag` from browser JavaScript, blocking cross-origin `POST /api/v1/releases` preflights.
2. `POST /api/v1/releases` ignores `Idempotency-Key` and `If-Match`, does not emit `ETag`, and inserts duplicate `customs_releases` rows on double-click or concurrent retries.

Contract:
- CORS for origins `http://frontend`, `http://localhost:5173`, `http://127.0.0.1:5173`, and `http://port-customs.local:5173` must allow methods `GET, POST, PUT, PATCH, DELETE, OPTIONS`, allow headers `Content-Type, Idempotency-Key, If-Match, X-Request-Id`, and expose `ETag, X-Request-Id, Idempotency-Key` via `Access-Control-Expose-Headers` on both `OPTIONS` preflight and actual responses.
- `GET /api/v1/containers/{id}`, `PUT /api/v1/containers/{id}/berth-window`, and `POST /api/v1/releases` must return strong `ETag: "<version>"` and `X-Request-Id`.
- `POST /api/v1/releases` accepts `{"containerId", "brokerCode", "pickupSlotAt"}` with required headers `Idempotency-Key` (8..128 non-blank chars) and `If-Match` (`"<version>"`, `W/"<version>"`, or `<version>`):
  - Missing `If-Match`: HTTP `428 Precondition Required` (`application/problem+json`), zero DB writes.
  - Missing/invalid `Idempotency-Key`: HTTP `400 Bad Request` (`application/problem+json`), zero DB writes.
  - Invalid body fields or `pickupSlotAt` outside vessel berth window: HTTP `422 Unprocessable Entity` (`application/problem+json`) with `fieldErrors[]`, zero DB writes.
  - Active customs hold on container (`CUSTOMS_HOLD`): HTTP `409 Conflict` (`application/problem+json`), zero DB writes.
  - Repeated request with the same `Idempotency-Key` for the same `containerId` (sequential or concurrent): idempotent replay returning HTTP `200 OK` (or `201 Created`) with the original `releaseCode`, updated `ETag`, and strictly 1 row in `customs_releases`.
  - Reuse of an `Idempotency-Key` on a different `containerId`: HTTP `409 Conflict`, zero DB writes.
  - Stale `If-Match` or already-released container with a new `Idempotency-Key`: HTTP `409 Conflict` (`application/problem+json`) with current `ETag` header and `currentVersion`/`currentStatus` properties, zero DB writes.
  - Valid first release: atomically sets `clearance_status = 'RELEASED'`, increments `version = version + 1`, records `duty_paid_usd = container.duty_amount_usd` in `customs_releases`, and returns HTTP `201 Created` with the new `ETag` and `Idempotency-Key`.
  - Concurrency invariants: 16 concurrent identical-key requests produce strictly 1 DB release row with the same `releaseCode`; 16 concurrent distinct-key requests with the same initial `If-Match` produce strictly 1x `201 Created` and 15x `409 Conflict` with 1 DB release row and `version` incremented by 1.
- Vue `ReleaseModal.vue` must capture the container's `ETag` when opened, keep a stable `Idempotency-Key` per release attempt, send both `Idempotency-Key` and `If-Match`, prevent duplicate release creation on double-click, display `data-testid="release-conflict-banner"` on HTTP `409`, and provide `data-testid="release-reload-btn"` to refresh latest container state and `ETag`.

### Mismatch 4: Multipart PDF Manifest Upload & RFC-7807 HTTP 422 `fieldErrors[]` Mapping

Symptom:
1. Vue posts a JSON object instead of `multipart/form-data` for manifest PDF uploads, while the Spring controller expects a mismatched part name (`manifestFile` instead of `file`).
2. Backend validation failures return a generic HTTP `400` map instead of RFC-7807 HTTP `422 Unprocessable Entity` `ProblemDetail` with `fieldErrors[]`, and Vue leaves inline field error spans blank.

Contract:
- `POST /api/v1/manifests` accepts `multipart/form-data` with parts:
  - `file`: valid non-empty PDF (<= 2 MB, `%PDF-` header bytes)
  - `vesselId`: existing vessel ID
  - `manifestRef`: unique reference matching `^[A-Z0-9-]{4,40}$`
  - `declarantCode`: non-blank code (3..40 chars)
  - `berthWindowAt`: UTC ISO-8601 timestamp within the target vessel's berth window
  - `totalDeclaredDutyUsd`: positive decimal (`> 0.00`, scale <= 2)
- Valid upload computes SHA-256 of the PDF bytes, persists 1 row in `manifest_uploads`, and returns HTTP `201 Created` with `X-Request-Id` and the saved manifest DTO.
- Invalid fields or non-PDF payload return HTTP `422 Unprocessable Entity` with `Content-Type: application/problem+json` and RFC-7807 `fieldErrors[]`:
  ```json
  {
    "type": "https://port-customs.local/problems/validation-error",
    "title": "Validation Failed",
    "status": 422,
    "detail": "One or more manifest fields failed validation.",
    "instance": "/api/v1/manifests",
    "fieldErrors": [
      { "field": "manifestRef", "message": "Manifest reference must match ^[A-Z0-9-]{4,40}$." },
      { "field": "file", "message": "Uploaded manifest must be a valid PDF file." }
    ]
  }
  ```
- Vue `ManifestUploadPanel.vue` must post real `FormData` (letting the browser set the multipart boundary), parse `fieldErrors[]` from HTTP `422`, and render each field message in `data-testid="manifest-error-<field>"` (`file`, `vesselId`, `manifestRef`, `declarantCode`, `berthWindowAt`, `totalDeclaredDutyUsd`).

## 3. Verification Commands

From the repository root:
```bash
docker compose build && docker compose up -d --wait
bash verifier/run_verifier.sh
```

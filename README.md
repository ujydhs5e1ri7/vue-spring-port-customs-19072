# Vue 3 + Spring Boot 3.3 Maritime Port Customs-Clearance Console (`vue_spring_port_customs_19072`)

Full-stack API-frontend integration benchmark built on Vue 3.5, Pinia 2.2, Axios 1.7, Vite 6.0, Nginx 1.27, Spring Boot 3.3.5 (Java 21), Spring Data JDBC, Flyway 10.20, and PostgreSQL 16. All runtime verification, deterministic seeding (`seed=419072`), and headless Chromium Playwright checks run fully offline over an isolated internal Docker bridge network.

## Repository Layout

- `task.yaml`, `instruction.md`: Task metadata and full-stack integration contract specification.
- `docker-compose.yml`, `docker/`: Offline 3-container application stack (`postgres`, `backend`, `frontend`) plus `verifier` profile (`python:3.12-slim-bookworm` + `pg8000` + Playwright Chromium).
- `workspace/backend/`: Spring Boot 3.3.5 API with Flyway schema (`V1__init_schema.sql`) and deterministic seed (`V2__seed_port_customs.sql`: 4 vessels, 96 containers, 36 holds, 8 releases, 4 manifests).
- `workspace/frontend/`: Vue 3 + Pinia + Axios + TypeScript SPA served by Nginx 1.27.
- `solution/solve.sh`, `solution/reference.patch`: Reference fix (aligned pagination envelope + BigDecimal cent math + WebMvcConfigurer CORS + optimistic CAS idempotent releases + FormData/RFC-7807 422).
- `solution/alt_impl/`: Independent valid second implementation (`apply_alt_impl.sh`, `alt_impl.patch`: Vue Axios normalizer + numeric BigDecimal + CorsFilter bean + pessimistic `SELECT ... FOR UPDATE` row locking).
- `verifier/`: Behavior-only API contract, concurrency/idempotency, latency, and Playwright E2E verifier plus 3 negative control patches (`verifier/negative_patches/`).
- `audit/`: Cold-build reproducibility hashes, matrix logs (`nop`, `oracle`, `alt_impl`, `partial_fail`), SPDX compliance scan, and `SHA256SUMS`.

## Quick Verification

Verify integrity manifest and patch cleanliness without Docker:
```bash
sha256sum -c audit/SHA256SUMS
git apply --check solution/reference.patch
git apply --check solution/alt_impl/alt_impl.patch
```

Run the complete offline Docker verification matrix (2x `--no-cache` cold builds, seed SHA-256 parity, NOP, Oracle, Alt Impl, and 3 negative controls):
```bash
bash verifier/run_verifier.sh --all
```

# License and Provenance Statement

## Task Identification

| Field | Value |
| --- | --- |
| Task ID | `vue_spring_port_customs_19072` |
| Track / Category | `B5 / fullstack-api-integration (Vue + Spring Boot, Expert)` |
| Repository | `vue_spring_port_customs_19072` |
| Delivery Date (UTC) | `2026-12-27` |
| Contributor | `CairnBuild <cairnbuild@users.noreply.local>` |

## Originality and Provenance

All task specifications (`task.yaml`, `instruction.md`), starting workspace sources (`workspace/backend/`, `workspace/frontend/`, Flyway migrations `V1__init_schema.sql` and `V2__seed_port_customs.sql`), reference and alternate solutions (`solution/solve.sh`, `solution/reference.patch`, `solution/alt_impl/apply_alt_impl.sh`, `solution/alt_impl/alt_impl.patch`), negative control patches (`verifier/negative_patches/`), behavior-only API, concurrency, and Playwright verifiers (`verifier/`), synthetic maritime customs fixtures (`seed=419072`), and audit records in this repository were authored clean-room by the contributor specifically for this delivery.

This delivery was not created by stripping code from an existing third-party repository or reusing confidential employer, port authority, broker, or shipping-line records. All 4 vessels (`VSL-419072-01` through `VSL-419072-04`), 96 containers (`CONT-419072-001` through `CONT-419072-096`), 36 customs holds, 8 initial customs releases, and 4 manifest records are synthetic entries generated deterministically from `seed=419072` solely for offline evaluation.

## License Grant and AI Training / Evaluation Rights

All original materials in this repository are licensed under the MIT License (full text below).

In addition to the permissions in the MIT License, the contributor grants the commissioning party, the platform, and their designated licensees a perpetual, irrevocable, worldwide, non-exclusive, royalty-free, transferable, and sublicensable license to use, copy, store, distribute, publicly display, modify, adapt, translate, reformat, and create derivative works from all original materials in this repository for:

- Training, pre-training, post-training, fine-tuning, reinforcement learning, and distillation of artificial intelligence and machine learning models.
- Automated and human benchmark evaluation, scoring, calibration, and robustness auditing.
- Redaction, re-packaging, synthetic augmentation, and incorporation into internal or commercial benchmark datasets.

## Data Hygiene and Compliance Attestation

Before delivery, the repository was scanned with automated license, sensitive token, and PII checks (`audit/compliance_scan.txt`). The contributor attests that this repository contains:

- No real bills of lading, customs declarations, vessel manifests, EDI feeds, or trade logs.
- No live API keys, access tokens, personal access tokens, or private keys.
- No real personal identifying information (including real phone numbers, national IDs, physical addresses, or personal emails).
- No unauthorized third-party proprietary code, paid assets without redistribution rights, or restrictive share-alike dependencies.

## Third-Party Dependencies and Assets

All external open-source packages declared in this repository are permissive and listed below. See `audit/spdx_inventory.json` for the automated SPDX dependency inventory.

| Component | Version | Ecosystem | SPDX License | Source URL | Usage Scope |
| --- | --- | --- | --- | --- | --- |
| `spring-boot-starter-parent` | `3.3.5` | Maven | `Apache-2.0` | https://github.com/spring-projects/spring-boot | Backend web, JDBC, and Log4j2 runtime |
| `spring-boot-starter-log4j2` | `3.3.5` | Maven | `Apache-2.0` | https://logging.apache.org/log4j/2.x/ | Permissive logging backend (replaces default logging starter) |
| `spring-boot-starter-data-jdbc` | `3.3.5` | Maven | `Apache-2.0` | https://github.com/spring-projects/spring-data-relational | Spring Data JDBC database access |
| `flyway-core` | `10.20.1` | Maven | `Apache-2.0` | https://github.com/flyway/flyway | Database schema and seed migrations |
| `flyway-database-postgresql` | `10.20.1` | Maven | `Apache-2.0` | https://github.com/flyway/flyway | PostgreSQL Flyway adapter |
| `postgresql` | `42.7.4` | Maven | `BSD-2-Clause` | https://github.com/pgjdbc/pgjdbc | PostgreSQL JDBC driver |
| `vue` | `3.5.13` | npm | `MIT` | https://github.com/vuejs/core | Frontend UI framework |
| `pinia` | `2.2.8` | npm | `MIT` | https://github.com/vuejs/pinia | Vue state management |
| `axios` | `1.7.9` | npm | `MIT` | https://github.com/axios/axios | Frontend HTTP client |
| `vite` | `6.0.3` | npm | `MIT` | https://github.com/vitejs/vite | Frontend bundler |
| `@vitejs/plugin-vue` | `5.2.1` | npm | `MIT` | https://github.com/vitejs/vite-plugin-vue | Vue SFC Vite plugin |
| `typescript` | `5.7.2` | npm | `Apache-2.0` | https://github.com/microsoft/TypeScript | Frontend static typing |
| `vue-tsc` | `2.1.10` | npm | `MIT` | https://github.com/vuejs/language-tools | Vue TypeScript type checker |
| `pytest` | `8.3.4` | PyPI | `MIT` | https://github.com/pytest-dev/pytest | Verifier test runner |
| `playwright` | `1.49.1` | PyPI | `Apache-2.0` | https://github.com/microsoft/playwright-python | Headless Chromium E2E testing |
| `pg8000` | `1.31.2` | PyPI | `BSD-3-Clause` | https://github.com/tlocke/pg8000 | Pure-Python PostgreSQL verification probes |
| `ruff` | `0.8.4` | PyPI | `MIT` | https://github.com/astral-sh/ruff | Static linter for verifier Python suite |
| `eclipse-temurin:21-jdk-alpine` | `21` | Docker | `Classpath-exception-2.0` | https://adoptium.net/ | Container JDK build stage (base image) |
| `eclipse-temurin:21-jre-alpine` | `21` | Docker | `Classpath-exception-2.0` | https://adoptium.net/ | Container JRE runtime (base image) |
| `node:22-alpine` | `22` | Docker | `MIT` | https://nodejs.org/ | Frontend build stage image |
| `nginx:1.27-alpine` | `1.27` | Docker | `BSD-2-Clause` | https://nginx.org/ | Frontend static SPA container |
| `postgres:16-alpine` | `16` | Docker | `PostgreSQL` | https://www.postgresql.org/ | Database container |
| `python:3.12-slim-bookworm` | `3.12` | Docker | `PSF-2.0` | https://www.python.org/ | Verifier container base image |

No third-party binaries, Maven `.m2` caches, `node_modules/`, Python wheels, or Playwright browser archives are committed to this repository; Docker build stages assemble offline caches cleanly during `docker compose build`.

## Verification Artifacts

- `audit/repro_hashes.txt`: Two clean `docker compose build --no-cache && up -d --wait` runs confirming 3 healthy containers and identical `seed=419072` PostgreSQL SHA-256 checksums.
- `audit/nop_result.txt`: Unpatched baseline verifier output (exit != 0).
- `audit/oracle_result.txt`: Reference solution (`solution/solve.sh`, aligned DTO envelope + BigDecimal cents + WebMvcConfigurer CORS + optimistic CAS idempotency + FormData/422) verifier output (exit 0).
- `audit/alt_impl_result.txt`: Second valid implementation (`solution/alt_impl/apply_alt_impl.sh`, Vue Axios normalizer + numeric BigDecimal + CorsFilter bean + pessimistic `FOR UPDATE` locking) verifier output (exit 0).
- `audit/partial_fail_result.txt`: Three negative controls (`neg_ui_mock`, `neg_skip_idempotency`, `neg_validation_bypass`), all rejected (exit != 0).
- `audit/compliance_scan.txt`: Automated license policy, sensitive token, and PII scan summary (zero findings).
- `audit/spdx_inventory.json`: Structured SPDX dependency inventory.
- `audit/SHA256SUMS`: Deterministic SHA-256 integrity manifest covering repository files.

## MIT License

Copyright (c) 2026 CairnBuild

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

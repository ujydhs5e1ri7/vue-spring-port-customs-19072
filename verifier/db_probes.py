"""Pure-Python PostgreSQL verification probes backed by pg8000 (BSD-3-Clause)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
import json
import os
from typing import Any

import pg8000.dbapi
from seed_hash import SEED_SNAPSHOT_SQL, UTC_FMT, hash_snapshot_payload


class DbProbes:
    """Runs parameterized read/setup/cleanup probes directly against PostgreSQL 16."""

    def __init__(self) -> None:
        self.host = os.environ.get("POSTGRES_HOST", "postgres")
        self.port = int(os.environ.get("POSTGRES_PORT", "5432"))
        self.db = os.environ.get("POSTGRES_DB", "portcustoms")
        self.user = os.environ.get("POSTGRES_USER", "portcustoms")
        self.password = os.environ.get("POSTGRES_PASSWORD", "portcustoms")

    @contextmanager
    def _connect(self) -> Iterator[pg8000.dbapi.Connection]:
        conn = pg8000.dbapi.connect(
            host=self.host,
            port=self.port,
            database=self.db,
            user=self.user,
            password=self.password,
            timeout=15,
        )
        conn.autocommit = True
        try:
            yield conn
        finally:
            conn.close()

    def _query_one_json(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            row = cur.fetchone()
            if not row or row[0] is None:
                return None
            return json.loads(row[0]) if isinstance(row[0], str) else row[0]

    def table_counts(self) -> dict[str, int]:
        data = self._query_one_json(
            "SELECT json_build_object("
            "'vessels', (SELECT COUNT(*) FROM vessels), "
            "'containers', (SELECT COUNT(*) FROM containers), "
            "'customs_holds', (SELECT COUNT(*) FROM customs_holds), "
            "'customs_releases', (SELECT COUNT(*) FROM customs_releases), "
            "'manifest_uploads', (SELECT COUNT(*) FROM manifest_uploads)"
            ")::text"
        )
        return {k: int(v) for k, v in data.items()}

    def vessels_snapshot(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT COALESCE(json_agg(t ORDER BY t.id), '[]'::json)::text FROM ("
            "  SELECT v.id, v.vessel_code, v.berth_code, "
            f"  to_char(v.berth_window_start AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_window_start, "
            f"  to_char(v.berth_window_end AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_window_end, "
            "  (SELECT COALESCE(SUM(c.duty_amount_usd), 0.00)::text "
            "   FROM containers c WHERE c.vessel_id = v.id) AS duty_total "
            "  FROM vessels v"
            ") t"
        )
        return list(self._query_one_json(sql))

    def page_duty_sum(self, limit: int = 20, offset: int = 0) -> Decimal:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT COALESCE(SUM(duty_amount_usd), 0.00)::text FROM ("
                "  SELECT duty_amount_usd FROM containers ORDER BY id ASC LIMIT %s OFFSET %s"
                ") sub",
                (limit, offset),
            )
            val = cur.fetchone()[0]
            return Decimal(str(val)).quantize(Decimal("0.01"))

    def count_containers_filtered(
        self,
        *,
        vessel_id: int | None = None,
        status: str | None = None,
    ) -> int:
        clauses: list[str] = []
        params: list[Any] = []
        if vessel_id is not None:
            clauses.append("vessel_id = %s")
            params.append(vessel_id)
        if status is not None:
            clauses.append("clearance_status = %s")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM containers {where}", tuple(params))
            return int(cur.fetchone()[0])

    def container_by_id(self, container_id: int) -> dict[str, Any] | None:
        return self._query_one_json(
            "SELECT row_to_json(t)::text FROM ("
            "  SELECT id, container_no, vessel_id, declared_value_usd::text, "
            "  duty_amount_usd::text, clearance_status, version, "
            f"  to_char(berth_pickup_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_pickup_at "
            "  FROM containers WHERE id = %s"
            ") t",
            (container_id,),
        )

    def first_container_id_with_status(self, status: str) -> int:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id FROM containers WHERE clearance_status = %s ORDER BY id ASC LIMIT 1",
                (status,),
            )
            return int(cur.fetchone()[0])

    def releases_for_container(self, container_id: int) -> list[dict[str, Any]]:
        return list(
            self._query_one_json(
                "SELECT COALESCE(json_agg(t ORDER BY t.id), '[]'::json)::text FROM ("
                "  SELECT id, container_id, idempotency_key, release_code, broker_code, "
                "  duty_paid_usd::text "
                "  FROM customs_releases WHERE container_id = %s"
                ") t",
                (container_id,),
            )
        )

    def manifest_by_ref(self, manifest_ref: str) -> dict[str, Any] | None:
        return self._query_one_json(
            "SELECT row_to_json(t)::text FROM ("
            "  SELECT id, vessel_id, manifest_ref, filename, content_type, file_size_bytes, "
            "  sha256_hex, declarant_code, total_declared_duty_usd::text "
            "  FROM manifest_uploads WHERE manifest_ref = %s"
            ") t",
            (manifest_ref,),
        )

    def insert_test_container(
        self,
        container_no: str,
        *,
        vessel_id: int = 1,
        status: str = "CLEARED",
        duty_amount: str = "1425.73",
        pickup_iso: str = "2026-10-12T10:00:00Z",
    ) -> int:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO containers "
                "(container_no, bill_of_lading, vessel_id, hs_code, declared_value_usd, "
                "duty_rate_pct, duty_amount_usd, clearance_status, berth_pickup_at, "
                "consignee_code, version, updated_at) "
                "VALUES (%s, %s, %s, '8471.30', 33546.59, 4.2500, %s, %s, %s, "
                "'CSG-HARBOR-01', 1, '2026-10-12T04:00:00Z') RETURNING id",
                (container_no, f"BOL-{container_no}", vessel_id, duty_amount, status, pickup_iso),
            )
            return int(cur.fetchone()[0])

    def delete_container_by_no(self, container_no: str) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM containers WHERE container_no = %s", (container_no,))

    def delete_manifest_by_ref(self, manifest_ref: str) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM manifest_uploads WHERE manifest_ref = %s", (manifest_ref,))

    def seed_snapshot_sha256(self) -> str:
        """Compute deterministic SHA-256 over all seeded seed=419072 rows."""
        return hash_snapshot_payload(self._query_one_json(SEED_SNAPSHOT_SQL))

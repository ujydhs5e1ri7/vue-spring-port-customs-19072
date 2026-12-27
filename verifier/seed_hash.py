"""Deterministic SHA-256 snapshot calculator for seeded port customs records (seed=419072)."""

from __future__ import annotations

import hashlib
import json
from typing import Any


UTC_FMT = 'YYYY-MM-DD"T"HH24:MI:SS"Z"'

SEED_SNAPSHOT_SQL = (
    "SELECT json_build_object("
    "'vessels', (SELECT json_agg(v ORDER BY v.id) FROM ("
    "  SELECT id, vessel_code, vessel_name, imo_number, berth_code, "
    f"  to_char(berth_window_start AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_window_start, "
    f"  to_char(berth_window_end AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_window_end, "
    "  port_status FROM vessels WHERE id <= 4) v), "
    "'containers', (SELECT json_agg(c ORDER BY c.id) FROM ("
    "  SELECT id, container_no, bill_of_lading, vessel_id, hs_code, "
    "  declared_value_usd::text, duty_rate_pct::text, duty_amount_usd::text, "
    "  clearance_status, "
    f"  to_char(berth_pickup_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_pickup_at, "
    "  consignee_code, version, "
    f"  to_char(updated_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS updated_at "
    "  FROM containers WHERE id <= 96) c), "
    "'holds', (SELECT json_agg(h ORDER BY h.id) FROM ("
    "  SELECT id, container_id, hold_code, severity, hold_status, reason, "
    f"  to_char(created_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS created_at "
    "  FROM customs_holds WHERE id <= 36) h), "
    "'releases', (SELECT json_agg(r ORDER BY r.id) FROM ("
    "  SELECT id, container_id, idempotency_key, release_code, broker_code, "
    f"  to_char(pickup_slot_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS pickup_slot_at, "
    "  duty_paid_usd::text, "
    f"  to_char(released_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS released_at "
    "  FROM customs_releases WHERE id <= 8) r), "
    "'manifests', (SELECT json_agg(m ORDER BY m.id) FROM ("
    "  SELECT id, vessel_id, manifest_ref, filename, content_type, file_size_bytes, "
    "  sha256_hex, declarant_code, "
    f"  to_char(berth_window_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS berth_window_at, "
    "  total_declared_duty_usd::text, "
    f"  to_char(uploaded_at AT TIME ZONE 'UTC', '{UTC_FMT}') AS uploaded_at "
    "  FROM manifest_uploads WHERE id <= 4) m)"
    ")::text"
)


def hash_snapshot_payload(payload: Any) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

"""Idempotency-Key, If-Match ETag precondition, and 16-thread release concurrency tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import threading

from db_probes import DbProbes
from http_client import ApiClient, HttpResponse


def test_release_preconditions_validation_and_hold_guard(
    api: ApiClient,
    db: DbProbes,
) -> None:
    cno = "CONT-REL-GUARD-001"
    db.delete_container_by_no(cno)
    cid = db.insert_test_container(cno, vessel_id=1, status="CLEARED", duty_amount="2150.35")
    try:
        payload = {
            "containerId": cid,
            "brokerCode": "BRK-PORT-11",
            "pickupSlotAt": "2026-10-13T12:00:00Z",
        }
        # Missing If-Match -> 428 Precondition Required.
        no_etag = api.post(
            "/api/v1/releases",
            json_data=payload,
            headers={"Idempotency-Key": "IDEMP-GUARD-NO-ETAG-001"},
        )
        assert no_etag.status == 428
        assert "application/problem+json" in (no_etag.header("Content-Type") or "")
        assert db.releases_for_container(cid) == []

        # Missing Idempotency-Key -> 400 Bad Request.
        no_key = api.post(
            "/api/v1/releases",
            json_data=payload,
            headers={"If-Match": '"1"'},
        )
        assert no_key.status == 400
        assert db.releases_for_container(cid) == []

        # Invalid body fields (blank broker, out-of-window slot) -> 422 ProblemDetail.
        bad_body = api.post(
            "/api/v1/releases",
            json_data={
                "containerId": cid,
                "brokerCode": "",
                "pickupSlotAt": "2026-12-30T10:00:00Z",
            },
            headers={
                "Idempotency-Key": "IDEMP-GUARD-BAD-BODY-001",
                "If-Match": '"1"',
            },
        )
        assert bad_body.status == 422
        assert "application/problem+json" in (bad_body.header("Content-Type") or "")
        err_fields = {fe["field"] for fe in bad_body.json_body.get("fieldErrors", [])}
        assert "brokerCode" in err_fields
        assert "pickupSlotAt" in err_fields
        assert db.releases_for_container(cid) == []

        # Stale If-Match -> 409 Conflict with current ETag.
        stale = api.post(
            "/api/v1/releases",
            json_data=payload,
            headers={
                "Idempotency-Key": "IDEMP-GUARD-STALE-001",
                "If-Match": '"99"',
            },
        )
        assert stale.status == 409
        assert stale.header("ETag") == '"1"'
        assert db.releases_for_container(cid) == []
    finally:
        db.delete_container_by_no(cno)

    # Seeded CUSTOMS_HOLD container must reject release with HTTP 409 and 0 release rows.
    held_id = db.first_container_id_with_status("CUSTOMS_HOLD")
    held_before = len(db.releases_for_container(held_id))
    held_resp = api.post(
        "/api/v1/releases",
        json_data={
            "containerId": held_id,
            "brokerCode": "BRK-PORT-11",
            "pickupSlotAt": "2026-10-14T10:00:00Z",
        },
        headers={
            "Idempotency-Key": "IDEMP-GUARD-HELD-001",
            "If-Match": '"1"',
        },
    )
    assert held_resp.status == 409
    assert len(db.releases_for_container(held_id)) == held_before


def test_release_16_concurrent_same_key_idempotent_replay(
    api: ApiClient,
    db: DbProbes,
) -> None:
    cno1 = "CONT-REL-IDEMP-001"
    cno2 = "CONT-REL-IDEMP-002"
    db.delete_container_by_no(cno1)
    db.delete_container_by_no(cno2)
    cid1 = db.insert_test_container(cno1, vessel_id=1, status="CLEARED", duty_amount="1875.44")
    cid2 = db.insert_test_container(cno2, vessel_id=1, status="CLEARED", duty_amount="940.12")
    shared_key = "IDEMP-CONCURRENT-REPLAY-419072"

    try:
        barrier = threading.Barrier(16)

        def worker() -> HttpResponse:
            barrier.wait(timeout=10)
            return api.post(
                "/api/v1/releases",
                json_data={
                    "containerId": cid1,
                    "brokerCode": "BRK-PORT-22",
                    "pickupSlotAt": "2026-10-13T15:00:00Z",
                },
                headers={
                    "Idempotency-Key": shared_key,
                    "If-Match": '"1"',
                },
            )

        with ThreadPoolExecutor(max_workers=16) as pool:
            responses = list(pool.map(lambda _: worker(), range(16)))

        statuses = [r.status for r in responses]
        assert all(s in (200, 201) for s in statuses), f"Unexpected statuses: {statuses}"
        release_codes = {r.json_body["releaseCode"] for r in responses}
        assert len(release_codes) == 1, f"Duplicate release codes created: {release_codes}"
        assert all(r.header("ETag") == '"2"' for r in responses)

        db_releases = db.releases_for_container(cid1)
        assert len(db_releases) == 1, f"Expected strictly 1 DB release row, got {len(db_releases)}"
        assert Decimal(db_releases[0]["duty_paid_usd"]) == Decimal("1875.44")
        row1 = db.container_by_id(cid1)
        assert row1 is not None
        assert row1["clearance_status"] == "RELEASED"
        assert int(row1["version"]) == 2

        # Reusing same Idempotency-Key on a different container must return 409 Conflict.
        cross = api.post(
            "/api/v1/releases",
            json_data={
                "containerId": cid2,
                "brokerCode": "BRK-PORT-22",
                "pickupSlotAt": "2026-10-13T15:00:00Z",
            },
            headers={
                "Idempotency-Key": shared_key,
                "If-Match": '"1"',
            },
        )
        assert cross.status == 409
        assert db.releases_for_container(cid2) == []
    finally:
        db.delete_container_by_no(cno1)
        db.delete_container_by_no(cno2)


def test_release_16_concurrent_distinct_keys_etag_race(
    api: ApiClient,
    db: DbProbes,
) -> None:
    cno = "CONT-REL-RACE-001"
    db.delete_container_by_no(cno)
    cid = db.insert_test_container(cno, vessel_id=2, status="CLEARED", duty_amount="3120.91")

    try:
        barrier = threading.Barrier(16)

        def worker(idx: int) -> HttpResponse:
            barrier.wait(timeout=10)
            return api.post(
                "/api/v1/releases",
                json_data={
                    "containerId": cid,
                    "brokerCode": f"BRK-RACE-{idx:02d}",
                    "pickupSlotAt": "2026-10-14T12:00:00Z",
                },
                headers={
                    "Idempotency-Key": f"IDEMP-RACE-419072-{idx:02d}",
                    "If-Match": '"1"',
                },
            )

        with ThreadPoolExecutor(max_workers=16) as pool:
            responses = list(pool.map(worker, range(16)))

        created = [r for r in responses if r.status == 201]
        conflicts = [r for r in responses if r.status == 409]
        assert len(created) == 1, f"Expected 1x201, got {[r.status for r in responses]}"
        assert len(conflicts) == 15, f"Expected 15x409, got {[r.status for r in responses]}"
        assert created[0].header("ETag") == '"2"'
        assert all(c.header("ETag") == '"2"' for c in conflicts)

        db_releases = db.releases_for_container(cid)
        assert len(db_releases) == 1
        assert Decimal(db_releases[0]["duty_paid_usd"]) == Decimal("3120.91")
        row = db.container_by_id(cid)
        assert row is not None
        assert row["clearance_status"] == "RELEASED"
        assert int(row["version"]) == 2
    finally:
        db.delete_container_by_no(cno)

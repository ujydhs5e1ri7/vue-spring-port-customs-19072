"""Behavior-only API contract, BigDecimal, CORS, multipart 422, and latency tests."""

from __future__ import annotations

import hashlib
import time
from decimal import Decimal

from db_probes import DbProbes
from http_client import ApiClient, extract_container_page


def test_health_and_berth_records_intact(api: ApiClient, db: DbProbes) -> None:
    health = api.get("/api/v1/health")
    assert health.status == 200
    assert health.json_body["status"] == "UP"
    assert health.json_body["seed"] == 419072
    assert health.header("X-Request-Id")

    counts = db.table_counts()
    assert counts["vessels"] == 4
    assert counts["containers"] >= 96
    assert counts["customs_holds"] >= 36

    vessels_resp = api.get("/api/v1/vessels")
    assert vessels_resp.status == 200
    vessels = vessels_resp.json_body
    db_vessels = db.vessels_snapshot()
    assert len(vessels) == 4
    for api_v, db_v in zip(vessels, db_vessels, strict=True):
        assert api_v["vesselCode"] == db_v["vessel_code"]
        assert api_v["berthCode"] == db_v["berth_code"]
        assert api_v["berthWindowStart"] == db_v["berth_window_start"]
        assert api_v["berthWindowEnd"] == db_v["berth_window_end"]
        assert Decimal(str(api_v["vesselDutyTotalUsd"])) == Decimal(db_v["duty_total"])


def test_pagination_casing_and_filters(api: ApiClient, db: DbProbes) -> None:
    p0 = api.get("/api/v1/containers", params={"page": 0, "size": 20})
    assert p0.status == 200
    rows0, total0, pages0 = extract_container_page(p0.json_body)
    assert total0 == db.count_containers_filtered()
    assert total0 >= 96
    assert pages0 >= 5
    assert len(rows0) == 20
    assert rows0[0]["containerNo"] == "CONT-419072-001"
    assert rows0[19]["containerNo"] == "CONT-419072-020"

    p1 = api.get("/api/v1/containers", params={"page": 1, "size": 20})
    assert p1.status == 200
    rows1, _, _ = extract_container_page(p1.json_body)
    assert len(rows1) == 20
    assert rows1[0]["containerNo"] == "CONT-419072-021"
    assert {r["id"] for r in rows0}.isdisjoint({r["id"] for r in rows1})

    p4 = api.get("/api/v1/containers", params={"page": 4, "size": 20})
    assert p4.status == 200
    rows4, _, _ = extract_container_page(p4.json_body)
    assert len(rows4) >= 16
    assert rows4[0]["containerNo"] == "CONT-419072-081"

    holds = api.get("/api/v1/containers", params={"page": 0, "size": 50, "status": "CUSTOMS_HOLD"})
    assert holds.status == 200
    hold_rows, hold_total, _ = extract_container_page(holds.json_body)
    assert hold_total == db.count_containers_filtered(status="CUSTOMS_HOLD")
    assert all(r["clearanceStatus"] == "CUSTOMS_HOLD" for r in hold_rows)


def test_bigdecimal_precision_and_utc_berth_window(api: ApiClient, db: DbProbes) -> None:
    p0 = api.get("/api/v1/containers", params={"page": 0, "size": 20})
    assert p0.status == 200
    rows0, _, _ = extract_container_page(p0.json_body)
    api_sum = sum((Decimal(str(r["dutyAmountUsd"])) for r in rows0), Decimal("0.00"))
    assert api_sum == db.page_duty_sum(limit=20, offset=0)

    cno = "CONT-API-BERTH-001"
    db.delete_container_by_no(cno)
    cid = db.insert_test_container(cno, vessel_id=1, status="CLEARED", duty_amount="1999.87")
    try:
        detail = api.get(f"/api/v1/containers/{cid}")
        assert detail.status == 200
        assert detail.header("ETag") == '"1"'
        assert Decimal(str(detail.json_body["dutyAmountUsd"])) == Decimal("1999.87")

        # Naive local timestamp without UTC offset must be rejected (HTTP 400).
        naive = api.put(
            f"/api/v1/containers/{cid}/berth-window",
            json_data={"berthPickupAt": "2026-10-12T11:30"},
        )
        assert naive.status == 400

        # Out-of-window UTC timestamp must return RFC-7807 HTTP 422 with fieldErrors[].
        oob = api.put(
            f"/api/v1/containers/{cid}/berth-window",
            json_data={"berthPickupAt": "2026-12-20T12:00:00Z"},
        )
        assert oob.status == 422
        assert "application/problem+json" in (oob.header("Content-Type") or "")
        err_fields = {fe["field"] for fe in oob.json_body.get("fieldErrors", [])}
        assert "berthPickupAt" in err_fields
        assert db.container_by_id(cid)["berth_pickup_at"] == "2026-10-12T10:00:00Z"

        # Valid UTC ISO-8601 inside Vessel 1 berth window succeeds and bumps ETag.
        ok = api.put(
            f"/api/v1/containers/{cid}/berth-window",
            json_data={"berthPickupAt": "2026-10-13T14:30:00Z"},
        )
        assert ok.status == 200
        assert ok.header("ETag") == '"2"'
        assert ok.json_body["berthPickupAt"] == "2026-10-13T14:30:00Z"
        assert db.container_by_id(cid)["berth_pickup_at"] == "2026-10-13T14:30:00Z"
    finally:
        db.delete_container_by_no(cno)


def test_cors_preflight_and_etag_header_exposure(api: ApiClient) -> None:
    origins = ("http://frontend", "http://localhost:5173", "http://port-customs.local:5173")
    for origin in origins:
        preflight = api.options(
            "/api/v1/releases",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": (
                    "Content-Type, Idempotency-Key, If-Match, X-Request-Id"
                ),
            },
        )
        assert preflight.status in (200, 204), f"Preflight failed for {origin}: {preflight.status}"
        assert preflight.header("Access-Control-Allow-Origin") == origin
        allow_methods = (preflight.header("Access-Control-Allow-Methods") or "").upper()
        for method in ("GET", "POST", "PUT", "OPTIONS"):
            assert method in allow_methods, f"Missing method {method} in {allow_methods}"
        allow_headers = (preflight.header("Access-Control-Allow-Headers") or "").lower()
        for hdr in ("content-type", "idempotency-key", "if-match", "x-request-id"):
            assert hdr in allow_headers, f"Missing header {hdr} in {allow_headers}"

        actual = api.get("/api/v1/containers/1", headers={"Origin": origin})
        assert actual.status == 200
        assert actual.header("Access-Control-Allow-Origin") == origin
        assert actual.header("ETag") is not None
        exposed = (actual.header("Access-Control-Expose-Headers") or "").lower()
        for hdr in ("etag", "x-request-id", "idempotency-key"):
            assert hdr in exposed, f"Header {hdr} not exposed in {exposed}"


def test_multipart_pdf_upload_and_422_problem_detail(api: ApiClient, db: DbProbes) -> None:
    bad_ref = "x"
    db.delete_manifest_by_ref(bad_ref)
    bad = api.post_multipart(
        "/api/v1/manifests",
        fields={
            "vesselId": "1",
            "manifestRef": bad_ref,
            "declarantCode": "",
            "berthWindowAt": "2026-12-25T10:00:00Z",
            "totalDeclaredDutyUsd": "-12.50",
        },
        file_field="file",
        filename="notes.txt",
        file_bytes=b"plain text not a pdf",
        content_type="text/plain",
    )
    assert bad.status == 422, f"Expected 422 ProblemDetail, got {bad.status}: {bad.text}"
    assert "application/problem+json" in (bad.header("Content-Type") or "")
    fields = {fe["field"] for fe in bad.json_body.get("fieldErrors", [])}
    expected_fields = (
        "file",
        "manifestRef",
        "declarantCode",
        "berthWindowAt",
        "totalDeclaredDutyUsd",
    )
    for expected in expected_fields:
        assert expected in fields, f"Missing {expected} in {fields}"
    assert db.manifest_by_ref(bad_ref) is None

    good_ref = "MAN-API-419072-77"
    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF\n"
    expected_sha = hashlib.sha256(pdf_bytes).hexdigest()
    db.delete_manifest_by_ref(good_ref)
    try:
        good = api.post_multipart(
            "/api/v1/manifests",
            fields={
                "vesselId": "1",
                "manifestRef": good_ref,
                "declarantCode": "DEC-PORT-77",
                "berthWindowAt": "2026-10-13T10:00:00Z",
                "totalDeclaredDutyUsd": "14820.45",
            },
            file_field="file",
            filename="manifest_77.pdf",
            file_bytes=pdf_bytes,
            content_type="application/pdf",
        )
        assert good.status == 201, f"Expected 201, got {good.status}: {good.text}"
        assert good.json_body["manifestRef"] == good_ref
        assert good.json_body["sha256Hex"] == expected_sha
        assert Decimal(str(good.json_body["totalDeclaredDutyUsd"])) == Decimal("14820.45")

        row = db.manifest_by_ref(good_ref)
        assert row is not None
        assert row["sha256_hex"] == expected_sha
        assert Decimal(row["total_declared_duty_usd"]) == Decimal("14820.45")
    finally:
        db.delete_manifest_by_ref(good_ref)


def test_containers_endpoint_p95_latency(api: ApiClient) -> None:
    # Warm up connection pool, then sample 40 requests and assert p95 < 250ms.
    for _ in range(3):
        assert api.get("/api/v1/containers", params={"page": 0, "size": 20}).status == 200
    latencies_ms: list[float] = []
    for i in range(40):
        t0 = time.perf_counter()
        resp = api.get("/api/v1/containers", params={"page": i % 5, "size": 20})
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert resp.status == 200
        latencies_ms.append(elapsed_ms)
    latencies_ms.sort()
    p95 = latencies_ms[int(len(latencies_ms) * 0.95) - 1]
    assert p95 < 250.0, f"Container list p95 {p95:.2f}ms exceeded 250ms SLA"

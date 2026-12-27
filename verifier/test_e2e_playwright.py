"""Headless Chromium Playwright E2E tests with real cross-origin CORS and PostgreSQL checks."""

from __future__ import annotations

from decimal import Decimal
import hashlib

from db_probes import DbProbes
from pw_helpers import open_browser_context, open_console, parse_usd_text


def test_e2e_pagination_bigdecimal_totals_and_berth_window(
    frontend_url: str,
    db: DbProbes,
) -> None:
    cno = "CONT-PW-BERTH-001"
    db.delete_container_by_no(cno)

    try:
        with open_browser_context() as ctx:
            page = open_console(ctx, frontend_url)

            total_el = page.get_by_test_id("container-total")
            total_el.wait_for(state="visible")
            assert int(total_el.inner_text().strip()) == db.count_containers_filtered()

            rows_p1 = page.locator('[data-testid^="container-row-"]')
            rows_p1.first.wait_for(state="visible")
            assert rows_p1.count() == 20
            p1_nos = [rows_p1.nth(i).locator("td").nth(1).inner_text().strip() for i in range(20)]
            assert p1_nos[0] == "CONT-419072-001"

            p1_duty_dom = parse_usd_text(page.get_by_test_id("page-duty-total").inner_text())
            assert p1_duty_dom == db.page_duty_sum(limit=20, offset=0)

            page.get_by_test_id("page-next").click()
            page.get_by_text("CONT-419072-021").wait_for(state="visible")
            rows_p2 = page.locator('[data-testid^="container-row-"]')
            assert rows_p2.count() == 20
            p2_nos = [rows_p2.nth(i).locator("td").nth(1).inner_text().strip() for i in range(20)]
            assert set(p1_nos).isdisjoint(set(p2_nos))
            assert p2_nos[0] == "CONT-419072-021"
            p2_duty_dom = parse_usd_text(page.get_by_test_id("page-duty-total").inner_text())
            assert p2_duty_dom == db.page_duty_sum(limit=20, offset=20)

        cid = db.insert_test_container(cno, vessel_id=1, status="CLEARED", duty_amount="1500.25")
        with open_browser_context() as ctx:
            page = open_console(ctx, frontend_url)
            page.get_by_test_id("container-search").fill(cno)
            page.get_by_test_id("container-search-btn").click()
            page.get_by_test_id(f"edit-berth-btn-{cid}").wait_for(state="visible")
            page.get_by_test_id(f"edit-berth-btn-{cid}").click()
            page.get_by_test_id("berth-modal").wait_for(state="visible")

            page.get_by_test_id("berth-pickup-input").fill("2026-12-20T09:15")
            page.get_by_test_id("berth-save-btn").click()
            err_el = page.get_by_test_id("berth-error-berthPickupAt")
            err_el.wait_for(state="visible")
            assert err_el.inner_text().strip() != ""
            assert db.container_by_id(cid)["berth_pickup_at"] == "2026-10-12T10:00:00Z"

            page.get_by_test_id("berth-pickup-input").fill("2026-10-13T16:45")
            page.get_by_test_id("berth-save-btn").click()
            page.get_by_test_id("berth-modal").wait_for(state="hidden")

            db_row = db.container_by_id(cid)
            assert db_row is not None
            assert db_row["berth_pickup_at"] == "2026-10-13T16:45:00Z"
    finally:
        db.delete_container_by_no(cno)


def test_e2e_cors_idempotent_release_and_two_tab_409_recovery(
    frontend_url: str,
    db: DbProbes,
) -> None:
    cno = "CONT-PW-REL-001"
    db.delete_container_by_no(cno)
    cid = db.insert_test_container(cno, vessel_id=1, status="CLEARED", duty_amount="2410.60")

    try:
        with open_browser_context() as ctx:
            tab_a = open_console(ctx, frontend_url)
            tab_b = open_console(ctx, frontend_url)

            for tab in (tab_a, tab_b):
                tab.get_by_test_id("container-search").fill(cno)
                tab.get_by_test_id("container-search-btn").click()
                tab.get_by_test_id(f"release-btn-{cid}").wait_for(state="visible")
                tab.get_by_test_id(f"release-btn-{cid}").click()
                tab.get_by_test_id("release-modal").wait_for(state="visible")
                etag_text = tab.get_by_test_id("release-current-etag").inner_text()
                assert "1" in etag_text, f"Expected exposed ETag '1', got {etag_text!r}"

            tab_a.get_by_test_id("release-broker-input").fill("BRK-PW-ALPHA")
            tab_a.get_by_test_id("release-pickup-input").fill("2026-10-13T13:30")
            tab_a.get_by_test_id("release-submit-btn").dblclick()
            tab_a.get_by_test_id("release-modal").wait_for(state="hidden")
            banner = tab_a.get_by_test_id("release-success-banner")
            banner.wait_for(state="visible")
            assert "REL-" in banner.inner_text()

            db_releases = db.releases_for_container(cid)
            assert len(db_releases) == 1, f"Expected 1 persisted release, got {db_releases}"
            assert db_releases[0]["broker_code"] == "BRK-PW-ALPHA"
            assert db.container_by_id(cid)["clearance_status"] == "RELEASED"

            tab_b.get_by_test_id("release-broker-input").fill("BRK-PW-BETA")
            tab_b.get_by_test_id("release-pickup-input").fill("2026-10-13T14:00")
            tab_b.get_by_test_id("release-submit-btn").click()
            conflict = tab_b.get_by_test_id("release-conflict-banner")
            conflict.wait_for(state="visible")
            assert len(db.releases_for_container(cid)) == 1

            tab_b.get_by_test_id("release-reload-btn").click()
            conflict.wait_for(state="hidden")
            assert "2" in tab_b.get_by_test_id("release-current-etag").inner_text()
            assert "RELEASED" in tab_b.get_by_test_id("release-current-status").inner_text()

            tab_a.reload(wait_until="networkidle")
            tab_a.get_by_test_id("container-search").fill(cno)
            tab_a.get_by_test_id("container-search-btn").click()
            status_cell = tab_a.get_by_test_id(f"container-status-{cid}")
            status_cell.wait_for(state="visible")
            assert "RELEASED" in status_cell.inner_text()
    finally:
        db.delete_container_by_no(cno)


def test_e2e_multipart_pdf_upload_and_422_inline_errors(
    frontend_url: str,
    db: DbProbes,
) -> None:
    good_ref = "MAN-PW-419072-91"
    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n%%EOF\n"
    expected_sha = hashlib.sha256(pdf_bytes).hexdigest()
    db.delete_manifest_by_ref(good_ref)
    db.delete_manifest_by_ref("x")

    try:
        with open_browser_context() as ctx:
            page = open_console(ctx, frontend_url)
            page.get_by_test_id("tab-manifests").click()

            page.get_by_test_id("manifest-ref-input").fill("x")
            page.get_by_test_id("manifest-declarant-input").fill("")
            page.get_by_test_id("manifest-berth-input").fill("2026-12-28T10:00")
            page.get_by_test_id("manifest-duty-input").fill("-25.00")
            page.get_by_test_id("manifest-file-input").set_input_files(
                {
                    "name": "bad.txt",
                    "mimeType": "text/plain",
                    "buffer": b"not a valid pdf document",
                }
            )
            page.get_by_test_id("manifest-upload-btn").click()

            for field in (
                "file",
                "manifestRef",
                "declarantCode",
                "berthWindowAt",
                "totalDeclaredDutyUsd",
            ):
                err_el = page.get_by_test_id(f"manifest-error-{field}")
                err_el.wait_for(state="visible")
                assert err_el.inner_text().strip() != ""
            assert db.manifest_by_ref("x") is None

            page.get_by_test_id("manifest-vessel-select").select_option("1")
            page.get_by_test_id("manifest-ref-input").fill(good_ref)
            page.get_by_test_id("manifest-declarant-input").fill("DEC-PW-91")
            page.get_by_test_id("manifest-berth-input").fill("2026-10-13T11:30")
            page.get_by_test_id("manifest-duty-input").fill("8432.19")
            page.get_by_test_id("manifest-file-input").set_input_files(
                {
                    "name": "customs_manifest_91.pdf",
                    "mimeType": "application/pdf",
                    "buffer": pdf_bytes,
                }
            )
            page.get_by_test_id("manifest-upload-btn").click()

            res_el = page.get_by_test_id("manifest-upload-result")
            res_el.wait_for(state="visible")
            assert good_ref in res_el.inner_text()
            assert expected_sha[:12] in res_el.inner_text()
            page.get_by_test_id(f"manifest-row-{good_ref}").wait_for(state="visible")

            db_row = db.manifest_by_ref(good_ref)
            assert db_row is not None, "Uploaded manifest not persisted in PostgreSQL"
            assert db_row["sha256_hex"] == expected_sha
            assert Decimal(db_row["total_declared_duty_usd"]) == Decimal("8432.19")

            page.reload(wait_until="networkidle")
            page.get_by_test_id("tab-manifests").click()
            page.get_by_test_id(f"manifest-row-{good_ref}").wait_for(state="visible")
    finally:
        db.delete_manifest_by_ref(good_ref)
        db.delete_manifest_by_ref("x")

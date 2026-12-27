"""Stdlib HTTP/1.1 client for API contract, CORS, multipart, and concurrency probes."""

from __future__ import annotations

import http.client
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode, urlparse


@dataclass(frozen=True)
class HttpResponse:
    status: int
    headers: dict[str, str]
    text: str
    json_body: Any

    def header(self, name: str) -> str | None:
        return self.headers.get(name.lower())


class ApiClient:
    """Thread-safe HTTP client backed by Python stdlib http.client."""

    def __init__(self, base_url: str, timeout: float = 15.0) -> None:
        parsed = urlparse(base_url)
        self.scheme = parsed.scheme or "http"
        self.host = parsed.hostname or "backend"
        self.port = parsed.port or (443 if self.scheme == "https" else 80)
        self.base_path = parsed.path.rstrip("/")
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        json_data: Any | None = None,
        raw_body: bytes | None = None,
    ) -> HttpResponse:
        full_path = f"{self.base_path}{path}"
        if params:
            filtered = {k: v for k, v in params.items() if v is not None}
            if filtered:
                full_path = f"{full_path}?{urlencode(filtered)}"

        req_headers: dict[str, str] = {"Accept": "application/json"}
        if headers:
            req_headers.update(headers)

        body_bytes: bytes | None = raw_body
        if json_data is not None:
            body_bytes = json.dumps(json_data).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")

        conn_cls = (
            http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        )
        conn = conn_cls(self.host, self.port, timeout=self.timeout)
        try:
            conn.request(method.upper(), full_path, body=body_bytes, headers=req_headers)
            resp = conn.getresponse()
            raw = resp.read()
            resp_headers: dict[str, str] = {}
            for k, v in resp.getheaders():
                lk = k.lower()
                resp_headers[lk] = f"{resp_headers[lk]}, {v}" if lk in resp_headers else v
            text = raw.decode("utf-8", errors="replace")
            parsed_json: Any = None
            if text.strip():
                try:
                    parsed_json = json.loads(text)
                except json.JSONDecodeError:
                    parsed_json = None
            return HttpResponse(
                status=resp.status,
                headers=resp_headers,
                text=text,
                json_body=parsed_json,
            )
        finally:
            conn.close()

    def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> HttpResponse:
        return self.request("GET", path, params=params, headers=headers)

    def post(
        self,
        path: str,
        *,
        json_data: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> HttpResponse:
        return self.request("POST", path, json_data=json_data, headers=headers)

    def put(
        self,
        path: str,
        *,
        json_data: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> HttpResponse:
        return self.request("PUT", path, json_data=json_data, headers=headers)

    def options(
        self,
        path: str,
        *,
        headers: dict[str, str] | None = None,
    ) -> HttpResponse:
        return self.request("OPTIONS", path, headers=headers)

    def post_multipart(
        self,
        path: str,
        *,
        fields: dict[str, str],
        file_field: str,
        filename: str,
        file_bytes: bytes,
        content_type: str = "application/pdf",
        headers: dict[str, str] | None = None,
    ) -> HttpResponse:
        boundary = "----PortCustomsVerifier419072"
        chunks: list[bytes] = []
        for name, val in fields.items():
            chunks.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                    f"{val}\r\n"
                ).encode()
            )
        chunks.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode()
        )
        chunks.append(file_bytes)
        chunks.append(f"\r\n--{boundary}--\r\n".encode())
        body = b"".join(chunks)

        req_headers = dict(headers or {})
        req_headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        return self.request("POST", path, headers=req_headers, raw_body=body)


def extract_container_page(payload: Any) -> tuple[list[dict[str, Any]], int, int]:
    """Accept either {items, totalElements, totalPages} or {content, totalElements, totalPages}."""
    assert isinstance(payload, dict), f"Expected JSON object, got {type(payload)}"
    rows = payload.get("items") if "items" in payload else payload.get("content")
    assert isinstance(rows, list), f"Missing items/content array in {list(payload.keys())}"
    total = payload.get("totalElements")
    if total is None:
        total = payload.get("total_elements")
    assert total is not None, f"Missing totalElements in {list(payload.keys())}"
    pages = payload.get("totalPages")
    if pages is None:
        pages = payload.get("total_pages")
    assert pages is not None, f"Missing totalPages in {list(payload.keys())}"
    return list(rows), int(total), int(pages)

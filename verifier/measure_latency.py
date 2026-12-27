"""Emit measured p50/p95 latency for GET /api/v1/containers into verifier logs."""

from __future__ import annotations

import os
import time

from http_client import ApiClient


def main() -> None:
    base_url = os.environ.get("BACKEND_BASE_URL", "http://backend:8080").rstrip("/")
    api = ApiClient(base_url)
    for _ in range(3):
        resp = api.get("/api/v1/containers", params={"page": 0, "size": 20})
        if resp.status != 200:
            raise SystemExit(f"Warmup failed: {resp.status}")
    samples: list[float] = []
    for i in range(40):
        t0 = time.perf_counter()
        resp = api.get("/api/v1/containers", params={"page": i % 5, "size": 20})
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status != 200:
            raise SystemExit(f"Probe failed: {resp.status}")
        samples.append(elapsed_ms)
    samples.sort()
    p50 = samples[len(samples) // 2]
    p95 = samples[int(len(samples) * 0.95) - 1]
    print(f"CONTAINERS_P50_MS={p50:.2f}")
    print(f"CONTAINERS_P95_MS={p95:.2f}")


if __name__ == "__main__":
    main()

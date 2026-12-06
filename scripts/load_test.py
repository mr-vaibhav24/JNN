"""Files many test complaints at the same moment on a running test server (JNN-037).

Run from apps/api, with the server running:  python ../../scripts/load_test.py [how many]
Fails if one complaint is lost, has the same number as another, or the server is too slow.
"""

import asyncio
import json
import os
import sys
import time
import uuid
from urllib.parse import urlsplit

import httpx

ADDRESS = os.environ.get("JNN_LOAD_URL", "http://127.0.0.1:8000")
COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 500
P95_SECONDS = float(os.environ.get("JNN_LOAD_P95", "20"))


async def main() -> None:
    if os.environ.get("JNN_ENVIRONMENT") == "production" or urlsplit(ADDRESS).hostname not in (
        "127.0.0.1",
        "localhost",
    ):
        raise SystemExit("only for a test server on this computer")
    limits = httpx.Limits(max_connections=COUNT)
    async with httpx.AsyncClient(base_url=ADDRESS, timeout=90, limits=limits) as client:
        catalog = (await client.get("/api/v1/public/catalog")).json()
        ward = next(w["id"] for w in catalog["wards"] if w["ward_no"] == 72)
        category = next(c["id"] for c in catalog["categories"] if c["name_en"] == "Street light (JMC)")

        async def one(n: int) -> tuple[int, str, float]:
            data = {
                "key": str(uuid.uuid4()),
                "name": "TEST Load",
                "mobile": f"6{n:09d}",
                "ward_id": ward,
                "category_id": category,
                "description": f"TEST load {n}",
                "address": "TEST street",
                "consent": True,
                "language": "en",
            }
            # Every person comes from a different address, as in real life.
            headers = {"X-Forwarded-For": f"10.{n >> 16 & 255}.{n >> 8 & 255}.{n & 255}"}
            start = time.perf_counter()
            try:
                answer = await client.post(
                    "/api/v1/public/complaints", data={"data": json.dumps(data)}, headers=headers
                )
            except httpx.HTTPError as error:
                return 0, type(error).__name__, time.perf_counter() - start
            good = answer.status_code == 201
            code = answer.json()["ticket_code"] if good else answer.text[:200]
            return answer.status_code, code, time.perf_counter() - start

        start = time.perf_counter()
        # A number range that changes on every run, so a second run is not refused.
        first = int(time.time()) % 1_000_000 * 100
        done = await asyncio.gather(*(one(first + n) for n in range(COUNT)))
        total = time.perf_counter() - start
    good = [d for d in done if d[0] == 201]
    times = sorted(d[2] for d in done)
    middle, p95 = times[len(times) // 2], times[int(len(times) * 0.95)]
    print(
        f"{len(good)} of {COUNT} saved in {total:.1f}s; half within {middle:.1f}s,"
        f" 95% within {p95:.1f}s, {COUNT / total:.0f} each second"
    )
    for status, words, _ in [d for d in done if d[0] != 201][:5]:
        print("failed:", status, words)
    if len(good) != COUNT:
        raise SystemExit("complaints were lost")
    if len({d[1] for d in good}) != COUNT:
        raise SystemExit("two complaints have the same number")
    if p95 > P95_SECONDS:
        raise SystemExit("too slow")


asyncio.run(main())

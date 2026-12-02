"""Many calls with Neha at the same moment on a test server: measures how long callers wait (JNN-028, 037).

Run from apps/voice-ai, with the core server and Neha running:
    python ../../scripts/neha_load.py [how many]
Fails if a call breaks, a complaint is lost, or Neha is slower than one second (95 of 100 answers).
Run it again after real speech and a language model are added: those decide the true limit.
"""

import asyncio
import json
import os
import sys
import time
from urllib.parse import urlsplit

from websockets.asyncio.client import connect

ADDRESS = os.environ.get("JNN_NEHA_LOAD_URL", "ws://127.0.0.1:8001/voice/call")
COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 50
P95_SECONDS = float(os.environ.get("JNN_NEHA_LOAD_P95", "1"))
WORDS = ["gali ki light band hai", "ward bahetar", "TEST street 1", "TEST Caller"]


async def one(n: int, waits: list[float]) -> str | None:
    """Files one complaint and returns its number."""
    headers = {"X-Forwarded-For": f"10.{n >> 16 & 255}.{n >> 8 & 255}.{n & 255}"}
    async with connect(
        ADDRESS, origin="http://localhost:3000", additional_headers=headers, open_timeout=30, proxy=None
    ) as line:
        code = None

        async def card() -> str | None:
            while True:
                got = json.loads(await asyncio.wait_for(line.recv(), 30))
                if got["type"] == "card":
                    return got["code"]
                if got["type"] == "end":
                    raise RuntimeError("the call ended early")

        start = {"consent": True, "recording": False, "training": False, "language": "en"}
        await line.send(json.dumps({"type": "start", **start}))
        await card()
        for words in [*WORDS, f"6{n:09d}", "haan"]:
            began = time.perf_counter()
            await line.send(json.dumps({"type": "text", "words": words}))
            code = await card()
            waits.append(time.perf_counter() - began)
        await line.send(json.dumps({"type": "stop"}))
        return code


async def main() -> None:
    if os.environ.get("JNN_ENVIRONMENT") == "production" or urlsplit(ADDRESS).hostname not in (
        "127.0.0.1",
        "localhost",
    ):
        raise SystemExit("only for a test server on this computer")
    waits: list[float] = []
    first = int(time.time()) % 1_000_000 * 100
    calls = (one(first + n, waits) for n in range(COUNT))
    done = await asyncio.gather(*calls, return_exceptions=True)
    codes = {d for d in done if isinstance(d, str)}
    waits.sort()
    if waits:
        middle, p95 = waits[len(waits) // 2], waits[int(len(waits) * 0.95)]
        print(
            f"{len(codes)} of {COUNT} calls filed a complaint; half of the answers within"
            f" {middle:.2f}s, 95% within {p95:.2f}s, slowest {waits[-1]:.2f}s"
        )
    for bad in [d for d in done if not isinstance(d, str)][:5]:
        print("failed:", type(bad).__name__, str(bad)[:200])
    if len(codes) != COUNT:
        raise SystemExit("calls were lost")
    if p95 > P95_SECONDS:
        raise SystemExit("too slow")


asyncio.run(main())

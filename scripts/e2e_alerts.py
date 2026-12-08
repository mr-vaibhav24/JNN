"""Real time, real worker, real deadlines. Takes about 5 minutes. Test database only.

1. Deadlines are set to 1, 2 and 3 minutes, then a complaint is sent.
2. The worker is killed (as in a power cut) before reminder 2, and stays off past that deadline.
3. After it starts again, every alert must still go out, exactly once.
"""

import os
import signal
import subprocess
import sys
import time
import uuid

import psycopg
from sqlalchemy.engine import make_url

if os.environ.get("JNN_ENVIRONMENT") != "development":
    raise SystemExit("only for development")
url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
db = psycopg.connect(url.render_as_string(hide_password=False), autocommit=True)
WORKER = [sys.executable, "-m", "procrastinate", "--app=app.jobs.app", "worker"]
output = open("worker.txt", "ab")


def start() -> subprocess.Popen[bytes]:
    return subprocess.Popen(WORKER, stdout=output, stderr=output)


def fail(message: str) -> None:
    print(f"::error::{message}")
    print(open("worker.txt", encoding="utf-8", errors="replace").read()[-3000:])
    raise SystemExit(1)


def state() -> tuple[int, int]:
    row = db.execute("SELECT reminder_count, escalation_level FROM jnn.tickets WHERE id = %s", (ticket,)).fetchone()
    assert row
    return row


def wait_for(goal: tuple[int, int], seconds: int) -> None:
    end = time.time() + seconds
    while state() < goal:
        if time.time() > end:
            fail(f"waited for {goal}, got {state()}")
        time.sleep(2)
    print(f"{time.time() - begin:5.0f}s reached {goal}", flush=True)


db.execute(
    "UPDATE jnn.sla_policies SET reminder1_min=1, reminder2_min=2, escalate_min=3,"
    " nigam_after_escalation_min=1, round_the_clock=true"
    " WHERE category_id=(SELECT id FROM jnn.categories WHERE code='N105') AND priority='MEDIUM'"
)
worker = start()
try:
    begin = time.time()
    code = db.execute(
        "SELECT jnn.submit_complaint(%s,'TEST',%s,'real-time',w.id,c.id,NULL,NULL,'TEST','TEST','TEST',NULL,NULL,"
        "'WEB_GUEST','MEDIUM',false,'v1','en') FROM jnn.wards w, jnn.categories c WHERE w.ward_no=72 AND c.code='N105'",
        (uuid.uuid4(), b"not a real number"),
    ).fetchone()[0]
    ticket = db.execute("SELECT id FROM jnn.tickets WHERE ticket_code=%s", (code,)).fetchone()[0]
    wait_for((1, 0), 140)
    worker.send_signal(signal.SIGKILL)  # power cut
    worker.wait()
    # Worst case: jobs were running at that moment and look "busy" forever. The job table's own
    # trigger names its types without the schema, so it needs the jobs schema in the search path
    # (only when a job is waiting at this moment, so it failed now and then).
    db.execute("SET search_path = jobs, jnn, public")
    db.execute("UPDATE jobs.procrastinate_jobs SET status='doing' WHERE status='todo'")
    while time.time() - begin < 150:  # past the reminder 2 deadline
        time.sleep(2)
    if state() != (1, 0):
        fail("something ran while the worker was off")
    worker = start()
    wait_for((2, 0), 80)
    wait_for((2, 1), 90)
    wait_for((2, 2), 140)
    templates = ["REMINDER_1", "REMINDER_2", "ESCALATED", "SLA_BREACHED"]
    end = time.time() + 80
    while True:
        rows = db.execute(
            "SELECT template, count(*), count(sent_at) FROM jnn.notifications"
            " WHERE ticket_id=%s AND template=ANY(%s) GROUP BY template",
            (ticket, templates),
        ).fetchall()
        # Reminder 1 may be skipped or sent; it must exist once. The seed has one Nagar Nigam admin.
        if sorted(rows) == sorted((t, 1, 1) for t in templates):
            break
        if time.time() > end:
            fail(f"alerts: {rows}")
        time.sleep(2)
    print("OK: every alert was sent once:", sorted(rows))
finally:
    worker.terminate()
    worker.wait(30)

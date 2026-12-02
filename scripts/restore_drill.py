"""Backup and restore practice. It DESTROYS the local database and photos: CI only.

1. Makes backup A, deletes one person, makes backup B.
2. Bad restores must be refused: full database, wrong key, damaged file.
3. Destroys everything and restores B: every row, rule and photo must be the same.
4. Destroys everything and restores the older A: the deleted person must not come back.
"""

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

import boto3
import psycopg
from sqlalchemy.engine import make_url

from app.backup import DOCKER, MARKERS, ROOT, connect, postgres
from app.config import Settings
from app.database import make_engine
from app.photos import S3Storage
from app.privacy import clear_private_data
from app.security import Vault

if os.environ.get("CI") != "true" or os.environ.get("JNN_ENVIRONMENT") != "development":
    raise SystemExit("only for CI: this deletes all local data")
WORK = Path(os.environ["RUNNER_TEMP"]) / "drill"
WORK.mkdir()
os.environ["JNN_BACKUP_DIR"] = str(WORK / "backups")


def fail(message: str) -> None:
    raise SystemExit(f"::error::{message}")


def tool(*command: str, ok: bool = True, says: str = "") -> str:
    done = subprocess.run(
        [sys.executable, "-m", "app.backup", *command], capture_output=True, text=True
    )
    text = (done.stdout + done.stderr)[-1500:].strip()
    print(text, flush=True)
    if (done.returncode == 0) is not ok or says not in text:
        fail(f"backup {command[0]}: unexpected result: {text}".replace("\n", "%0A"))
    return done.stdout


def state() -> dict[str, str]:
    """A fingerprint of every table, counter and rule."""
    result = {}
    with connect() as db:
        tables = db.execute(
            "SELECT schemaname, tablename FROM pg_tables WHERE schemaname IN ('jnn','jobs','public')"
        ).fetchall()
        for schema, table in tables:
            row = db.execute(
                f'SELECT md5(coalesce(string_agg(t::text, chr(10) ORDER BY t::text), \'\')) FROM "{schema}"."{table}" t'
            ).fetchone()
            result[f"{schema}.{table}"] = row[0]
        for name, last in db.execute("SELECT schemaname||'.'||sequencename, last_value::text FROM pg_sequences"):
            result[name] = last
        for name, power in db.execute(
            "SELECT rolname, concat(rolsuper, rolbypassrls, rolcanlogin) FROM pg_roles WHERE rolname LIKE 'jnn%'"
        ):
            result[name] = power
    rules = subprocess.run(
        postgres("pg_dump", "-U", "postgres", "--schema-only", "jnn"), cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    result["rules"] = "\n".join(x for x in rules.split("\n") if not x.startswith(("\\restrict", "\\unrestrict")))
    store = S3Storage(Settings())
    for key in store.keys():
        result[f"file {key}"] = str(hash(store.load(key)))
    return result


def compare(before: dict[str, str], after: dict[str, str]) -> None:
    different = [k for k in before.keys() | after.keys() if before.get(k) != after.get(k)]
    if different:
        if "rules" in different:
            old, new = before["rules"].split("\n"), after["rules"].split("\n")
            different += [x for x in old if x not in new][:10] + [x for x in new if x not in old][:10]
        fail(f"the restored data is different: {different[:30]}")
    print(f"OK {len(before)} tables, counters, rules and files are the same", flush=True)


def destroy() -> None:
    subprocess.run([*DOCKER, "down", "-v"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run([*DOCKER, "up", "-d", "--wait", "--wait-timeout", "180"], cwd=ROOT, check=True, capture_output=True)
    with connect() as db:
        if db.execute("SELECT to_regnamespace('jnn')").fetchone()[0] is not None:
            fail("the old data was not destroyed")
    buckets = boto3.client(
        "s3", endpoint_url=os.environ["JNN_S3_ENDPOINT"], region_name="us-east-1",
        aws_access_key_id=os.environ["JNN_S3_ACCESS_KEY"], aws_secret_access_key=os.environ["JNN_S3_SECRET_KEY"],
    ).list_buckets()["Buckets"]
    if buckets:
        fail("the old photos were not destroyed")


async def clear() -> int:
    url = make_url(os.environ["JNN_JOBS_DATABASE_URL"])
    engine = make_engine(url.render_as_string(hide_password=False))
    try:
        return await clear_private_data(engine, S3Storage(Settings()))
    finally:
        await engine.dispose()


key, other = WORK / "key.txt", WORK / "other.txt"
os.environ["JNN_BACKUP_PUBLIC_KEY"] = tool("keygen", str(key)).strip().split("=", 1)[1]
tool("keygen", str(other))
tool("status", ok=False, says="there is no backup")

with connect() as db:
    people = db.execute(
        "SELECT c.id, c.full_name, a.object_key FROM jnn.citizens c JOIN jnn.tickets t ON t.citizen_id = c.id"
        " JOIN jnn.attachments a ON a.ticket_id = t.id WHERE c.erased_at IS NULL"
    ).fetchall()
    if not people:
        fail("no test person with a photo")
    person, name, photo = people[0]
tool("run", says="OK backup")
time.sleep(1.1)  # names have whole seconds
with connect() as db:
    db.execute("INSERT INTO jnn.erasure_requests(citizen_id, cancel_open) VALUES (%s, true)", (person,))
if asyncio.run(clear()) != 1:
    fail("the person was not deleted")
# Something new after the deletion, so backup B also has a photo.
subprocess.run(["bash", str(ROOT / "scripts/with-server.sh")], cwd=ROOT / "apps/api", check=True)
with connect() as db:
    fresh, secret = db.execute("SELECT full_name, mobile_enc FROM jnn.citizens WHERE erased_at IS NULL").fetchone()
before = state()
tool("run", says="OK backup")
tool("status", says="2 in total")

# Nothing private may be readable in the backup files.
for file in (WORK / "backups").rglob("*"):
    if file.is_file() and (fresh.encode() in file.read_bytes() or b"jnn_definer" in file.read_bytes()):
        fail("a backup file is not encrypted")

tool("restore", "newest", str(key), ok=False, says="not empty")
compare(before, state())
names = sorted(p.name for p in (WORK / "backups").iterdir() if p.name[0].isdigit())
destroy()
empty = state()
tool("restore", "newest", str(other), ok=False, says="does not open")
dump = WORK / "backups" / names[1] / "database.age"
good = dump.read_bytes()
dump.write_bytes(good[:-100])
tool("restore", "newest", str(key), ok=False, says="damaged")
dump.write_bytes(good)
compare(empty, state())

began = time.time()
tool("restore", "newest", str(key), says="0 people deleted again")
print(f"restore took {time.time() - began:.0f}s", flush=True)
compare(before, state())
if not Vault(Settings()).decrypt(bytes(secret)).startswith("+91"):
    fail("the phone number cannot be read")

destroy()
tool("restore", names[0], str(key), says="1 people deleted again")
with connect() as db:
    if db.execute("SELECT erased_at FROM jnn.citizens WHERE id = %s", (person,)).fetchone()[0] is None:
        fail("the deleted person came back")
    if db.execute("SELECT count(*) FROM jnn.citizens WHERE full_name = %s", (name,)).fetchone()[0]:
        fail("the deleted name came back")
files = S3Storage(Settings()).keys()
if photo in files or f"{MARKERS}{person}" not in files:
    fail("the deleted photo came back")
print("OK backup and restore practice passed")

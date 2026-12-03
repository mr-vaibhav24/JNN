"""Encrypted backups of the database and the photos, and restoring them.

python -m app.backup keygen FILE        makes the two keys; keep FILE away from the server
python -m app.backup run                makes a backup (run it on a timer)
python -m app.backup status             fails if the newest backup is too old
python -m app.backup restore NAME FILE  restores into an EMPTY database; NAME may be "newest"

The server holds only the public key. It can make backups, but it cannot read them.
The secret keys in .env are NOT in the backup. Without JNN_PII_KEY the saved phone numbers
cannot be read, so keep a copy of .env in a safe place.
"""

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import IO, Any
from uuid import UUID

import psycopg
import pyrage
from psycopg import sql
from sqlalchemy.engine import URL, make_url

from app.config import Settings
from app.database import make_engine
from app.photos import S3Storage
from app.privacy import clear_private_data

ROOT = Path(__file__).resolve().parents[3]
STAMP = "%Y%m%d-%H%M%S"
DOCKER = ["docker", "compose", "--env-file", ".env", "-f", "infra/docker-compose.yml"]
MARKERS = "erasures/"


def stop(message: str) -> SystemExit:
    return SystemExit(f"STOPPED: {message}")


def setting(name: str, default: str | None = None) -> str:
    value = os.environ.get(name) or default
    if not value:
        raise stop(f"{name} is not set")
    return value


def folder() -> Path:
    # A relative path starts at the project folder
    path = ROOT / setting("JNN_BACKUP_DIR", "backups")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def admin_url() -> URL:
    return make_url(setting("JNN_MIGRATION_DATABASE_URL")).set(drivername="postgresql")


def connect(database: str | None = None) -> psycopg.Connection[Any]:
    url = admin_url()
    url = url.set(database=database or url.database)
    return psycopg.connect(url.render_as_string(hide_password=False), autocommit=True)


def postgres(*command: str) -> list[str]:
    """Runs PostgreSQL's own tools inside its container, so the versions always match."""
    return [*DOCKER, "exec", "-T", "postgres", *command]


def checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


# ---------- making a backup ----------
def save_output(command: list[str], target: Path, key: pyrage.x25519.Recipient) -> None:
    """Encrypts while reading, so the plain data never touches the disk."""
    with (
        subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE) as process,  # noqa: S603
        target.open("xb") as out,
    ):
        assert process.stdout is not None  # noqa: S101
        pyrage.encrypt_io(process.stdout, out, [key])
        out.flush()
        os.fsync(out.fileno())
    if process.returncode != 0:
        raise stop(f"{command[-1]}: the backup command failed")


def safe_path(root: Path, key: str) -> Path:
    parts = PurePosixPath(key).parts
    if not parts or any(not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", p) for p in parts):
        raise stop("a stored file has an unexpected name")
    return root.joinpath(*parts[:-1], parts[-1] + ".age")


def save_photos(
    storage: S3Storage, root: Path, key: pyrage.x25519.Recipient, keep: timedelta
) -> tuple[int, int]:
    """Copies new files. A file deleted from storage leaves the backup after the keep-time."""
    stored = set(storage.keys())
    made = 0
    for name in sorted(stored):
        target = safe_path(root, name)
        if target.exists():
            continue
        data = storage.load(name)
        if data is None:  # deleted a moment ago
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_suffix(".part")
        part.write_bytes(pyrage.encrypt(data, [key]))
        part.replace(target)
        made += 1

    notes = root / "deleted.json"
    seen: dict[str, str] = json.loads(notes.read_text("utf-8")) if notes.exists() else {}
    now = datetime.now(UTC)
    left: dict[str, str] = {}
    removed = 0
    for file in root.rglob("*.age"):
        name = file.relative_to(root).as_posix().removesuffix(".age")
        # Markers of deleted people are always kept: they protect those people after a restore.
        if name in stored or name.startswith(MARKERS):
            continue
        since = seen.get(name, now.isoformat())
        if now - datetime.fromisoformat(since) > keep:
            file.unlink()
            removed += 1
        else:
            left[name] = since
    part = notes.with_suffix(".part")
    part.write_text(json.dumps(left), "utf-8")
    part.replace(notes)
    return made, removed


def backups(root: Path) -> list[Path]:
    """Finished backups only, oldest first."""
    return sorted(
        p
        for p in root.iterdir()
        if re.fullmatch(r"\d{8}-\d{6}", p.name) and (p / "done.json").exists()
    )


def age_of(path: Path) -> timedelta:
    return datetime.now(UTC) - datetime.strptime(path.name, STAMP).replace(tzinfo=UTC)


def run_backup() -> None:
    root = folder()
    key = pyrage.x25519.Recipient.from_str(setting("JNN_BACKUP_PUBLIC_KEY"))
    keep = timedelta(days=int(setting("JNN_BACKUP_KEEP_DAYS", "14")))
    if keep < timedelta(days=1):
        raise stop("JNN_BACKUP_KEEP_DAYS must be 1 or more")
    storage = S3Storage(Settings())
    name = datetime.now(UTC).strftime(STAMP)
    part = root / f"{name}.part"
    part.mkdir(mode=0o700)
    try:
        # The database goes first: a photo is always saved before its database row.
        database = str(admin_url().database)
        save_output(
            postgres("pg_dump", "-U", "postgres", "-Fc", database), part / "database.age", key
        )
        save_output(
            postgres("pg_dumpall", "-U", "postgres", "--roles-only", "--no-role-passwords"),
            part / "roles.age",
            key,
        )
        made, removed = save_photos(storage, root / "photos", key, keep)
        files = {f.name: checksum(f) for f in part.glob("*.age")}
        (part / "done.json").write_text(json.dumps(files), "utf-8")
        part.rename(root / name)
    except BaseException:
        shutil.rmtree(part, ignore_errors=True)
        raise
    # Old ones go only after a new one is safe, and the newest is never removed.
    for old in backups(root)[:-1]:
        if age_of(old) > keep:
            shutil.rmtree(old)
    print(f"OK backup {name}: {made} new files, {removed} old files removed")


def status(hours: float) -> None:
    done = backups(folder())
    if not done:
        raise stop("there is no backup")
    if age_of(done[-1]) > timedelta(hours=hours):
        raise stop(f"the newest backup {done[-1].name} is too old")
    print(f"OK newest backup {done[-1].name}, {len(done)} in total")


def keygen(target: Path) -> None:
    key = pyrage.x25519.Identity.generate()
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write(f"{key}\n")
    print(f"JNN_BACKUP_PUBLIC_KEY={key.to_public()}")


# ---------- restoring ----------
def feed(
    source: Path, command: list[str], identity: pyrage.x25519.Identity, skip: set[str] | None = None
) -> None:
    """Decrypts straight into a command. `skip` removes lines (used for the accounts file)."""
    with tempfile.TemporaryFile() as small:
        process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE)  # noqa: S603
        assert process.stdin is not None  # noqa: S101
        target: IO[bytes] = process.stdin
        try:
            with source.open("rb") as file:
                if skip is None:
                    pyrage.decrypt_io(file, target, [identity])
                else:
                    pyrage.decrypt_io(file, small, [identity])
                    small.seek(0)
                    target.writelines(x for x in small if x.decode().strip() not in skip)
        except BrokenPipeError:
            pass  # the command stopped early; its exit code is checked below
        except BaseException:
            process.kill()
            raise
        finally:
            try:
                target.close()
            except BrokenPipeError:
                pass
            code = process.wait()
    if code != 0:
        raise stop(f"restoring {source.name} failed")


def user_tables(db: psycopg.Connection[Any]) -> int:
    """Tables that do not belong to an extension such as PostGIS."""
    row = db.execute(
        "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
        " WHERE c.relkind IN ('r','p') AND n.nspname NOT IN ('pg_catalog','information_schema')"
        " AND NOT EXISTS (SELECT FROM pg_depend d WHERE d.classid = 'pg_class'::regclass"
        " AND d.objid = c.oid AND d.deptype = 'e')"
    ).fetchone()
    return int(row[0]) if row else 0


def read_identity(path: Path) -> pyrage.x25519.Identity:
    return pyrage.x25519.Identity.from_str(path.read_text("utf-8").strip())


def wanted_files(db: psycopg.Connection[Any]) -> set[str]:
    rows = db.execute(
        "SELECT object_key FROM jnn.attachments"
        " UNION SELECT audio_key FROM jnn.ai_calls WHERE audio_key IS NOT NULL"
        " UNION SELECT voice_object_key FROM jnn.messages WHERE voice_object_key IS NOT NULL"
        " UNION SELECT unnest(photo_keys) FROM jnn.ward_events"
        " UNION SELECT profile->>'photo' FROM jnn.parshad_terms WHERE profile ? 'photo'"
    ).fetchall()
    # A backup made before daily files existed has no such table.
    daily = db.execute("SELECT to_regclass('jnn.export_files') IS NOT NULL").fetchone()
    if daily and daily[0]:
        rows += db.execute("SELECT object_key FROM jnn.export_files").fetchall()
    return {str(r[0]) for r in rows}


async def delete_again(people: list[UUID], storage: S3Storage) -> int:
    """People deleted after this backup was made must not come back."""
    url = admin_url().set(drivername="postgresql+asyncpg")
    with connect() as db:
        for person in people:
            db.execute("SELECT jnn.erase_again(%s)", (person,))
    engine = make_engine(url.render_as_string(hide_password=False))
    try:
        return await clear_private_data(engine, storage)
    finally:
        await engine.dispose()


def restore(name: str, key_file: Path) -> None:
    root = folder()
    done = backups(root)
    found = [p for p in done if p.name == name] if name != "newest" else done[-1:]
    if not found:
        raise stop("this backup does not exist or was not finished")
    source = found[0]
    identity = read_identity(key_file)
    sums: dict[str, str] = json.loads((source / "done.json").read_text("utf-8"))
    if set(sums) != {"database.age", "roles.age"} or any(
        checksum(source / f) != s for f, s in sums.items()
    ):
        raise stop("the backup is damaged")
    # Try the key before anything is changed.
    try:
        with (source / "roles.age").open("rb") as file, tempfile.TemporaryFile() as out:
            pyrage.decrypt_io(file, out, [identity])
    except pyrage.DecryptError:
        raise stop("this key does not open the backup") from None

    storage = S3Storage(Settings())
    database = str(admin_url().database)
    with connect() as db:
        if user_tables(db):
            raise stop("the database is not empty. Nothing was changed.")
    with connect("postgres") as db:
        existing = [r[0] for r in db.execute("SELECT rolname FROM pg_roles").fetchall()]
        db.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(database)))
        db.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(database))
        )
    psql = postgres("psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "postgres")
    skip = {f"CREATE ROLE {r};" for r in existing}
    feed(source / "roles.age", psql, identity, skip)
    # All or nothing: an error leaves the database empty.
    feed(
        source / "database.age",
        postgres(
            "pg_restore", "-U", "postgres", "-d", database, "--exit-on-error",
            "--single-transaction",
        ),
        identity,
    )  # fmt: skip

    photos = root / "photos"
    with connect() as db:
        wanted = wanted_files(db)
    markers = {
        p.relative_to(photos).as_posix().removesuffix(".age")
        for p in photos.glob(f"{MARKERS}*.age")
    }
    stored = set(storage.keys())
    missing = 0
    for key in sorted((wanted | markers) - stored):
        saved = safe_path(photos, key)
        if not saved.exists():
            missing += 1
            continue
        storage.save(key, pyrage.decrypt(saved.read_bytes(), [identity]))
    markers |= {k for k in stored if k.startswith(MARKERS)}
    people = [UUID(m.removeprefix(MARKERS)) for m in sorted(markers)]
    removed = asyncio.run(delete_again(people, storage))
    print(f"OK restored {source.name}: {len(wanted)} files, {removed} people deleted again")
    if missing:
        raise stop(f"{missing} files are missing from the backup")


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.backup")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("keygen").add_argument("file", type=Path)
    commands.add_parser("run")
    commands.add_parser("status").add_argument("--hours", type=float, default=26)
    again = commands.add_parser("restore")
    again.add_argument("name")
    again.add_argument("key_file", type=Path)
    args = parser.parse_args()
    if args.command == "keygen":
        keygen(args.file)
    elif args.command == "run":
        run_backup()
    elif args.command == "status":
        status(args.hours)
    else:
        restore(args.name, args.key_file)


if __name__ == "__main__":
    main()

"""Backup rules that need no database. The full restore practice is scripts/restore_drill.py."""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyrage
import pytest

from app import backup


class Files:
    def __init__(self, **files: bytes) -> None:
        self.files = {k.replace("__", "/"): v for k, v in files.items()}

    def keys(self) -> list[str]:
        return list(self.files)

    def load(self, key: str) -> bytes | None:
        return self.files.get(key)


def test_photos_are_encrypted_and_old_ones_leave(tmp_path: Path) -> None:
    key = pyrage.x25519.Identity.generate()
    storage = Files(work__a=b"PHOTO", erasures__x=b"1")
    keep = timedelta(days=14)

    def save(time: timedelta = keep) -> tuple[int, int]:
        return backup.save_photos(storage, tmp_path, key.to_public(), time)  # type: ignore[arg-type]

    assert save() == (2, 0)
    assert save() == (0, 0)
    saved = tmp_path / "work" / "a.age"
    assert b"PHOTO" not in saved.read_bytes()
    assert pyrage.decrypt(saved.read_bytes(), [key]) == b"PHOTO"
    storage.files.clear()  # deleted, or the storage broke: either way it is kept for now
    assert save() == (0, 0)
    assert saved.exists()
    assert save(timedelta(0)) == (0, 1)
    assert not saved.exists()
    assert (tmp_path / "erasures" / "x.age").exists()  # always kept


@pytest.mark.parametrize("name", ["../a", "a/../../b", "/etc/a", "a\b", "C:/a", "", ".x"])
def test_strange_names_are_refused(tmp_path: Path, name: str) -> None:
    with pytest.raises(SystemExit):
        backup.safe_path(tmp_path, name)


def test_status_counts_only_finished_backups(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("JNN_BACKUP_DIR", str(tmp_path))
    now = datetime.now(UTC)
    (tmp_path / now.strftime(backup.STAMP)).mkdir()  # no done.json
    (tmp_path / f"{now.strftime(backup.STAMP)}.part").mkdir()
    with pytest.raises(SystemExit, match="no backup"):
        backup.status(26)
    old = tmp_path / (now - timedelta(hours=30)).strftime(backup.STAMP)
    old.mkdir()
    (old / "done.json").write_text("{}")
    with pytest.raises(SystemExit, match="too old"):
        backup.status(26)
    backup.status(40)


def test_private_key_is_never_overwritten(tmp_path: Path) -> None:
    target = tmp_path / "key.txt"
    backup.keygen(target)
    first = target.read_text()
    assert first.startswith("AGE-SECRET-KEY-")
    with pytest.raises(FileExistsError):
        backup.keygen(target)
    assert target.read_text() == first
    if os.name == "posix":
        assert target.stat().st_mode & 0o077 == 0

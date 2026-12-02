"""Download files that need no database."""

import io
import zipfile

from app.routes.workspace import as_csv, as_xlsx, safe_cell


def test_dangerous_text_is_not_run_by_excel() -> None:
    for bad in ("=1+1", "+1", "-1", "@x", "\t=1", "  =1"):
        assert str(safe_cell(bad)).startswith("'")
    assert [safe_cell(v) for v in (5, None, "ok")] == [5, None, "ok"]


def test_files_open() -> None:
    assert as_csv(["a"], [["b,c"]]).decode("utf-8-sig") == 'a\r\n"b,c"\r\n'
    book = zipfile.ZipFile(io.BytesIO(as_xlsx(["a"], [["=1+1"], [3]])))
    assert "<f>" not in book.read("xl/worksheets/sheet1.xml").decode()

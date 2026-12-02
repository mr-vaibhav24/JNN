import io
from uuid import uuid4

import pytest
from conftest import make_settings
from PIL import Image

from app.photos import BadPhotoError, clean_photo
from app.security import Vault, check_password, clean_mobile, hash_password

URLS = {name: "postgresql+asyncpg://x/x" for name in ("jnn_app", "jnn_public", "jnn_jobs")}
vault = Vault(make_settings({**URLS, "jnn_auth": "postgresql+asyncpg://x/x"}))


def photo(kind: str = "JPEG", gps: bool = False) -> bytes:
    image = Image.new("RGB", (60, 40), "red")
    exif = Image.Exif()
    exif[0x010F] = "SECRET-CAMERA"
    if gps:
        exif.get_ifd(0x8825).update({1: "N", 2: (26.0, 54.0, 0.0), 3: "E", 4: (75.0, 48.0, 0.0)})
    out = io.BytesIO()
    image.save(out, kind, exif=exif)
    return out.getvalue()


@pytest.mark.parametrize(
    ("text", "clean"),
    [
        ("98765 43210", "+919876543210"),
        ("+919876543210", "+919876543210"),
        ("09876543210", "+919876543210"),
        ("12345", None),
        ("5876543210", None),
        ("98765432101", None),
        ("٩٨٧٦٥٤٣٢١٠", None),
    ],
)
def test_mobile_numbers(text: str, clean: str | None) -> None:
    assert clean_mobile(text) == clean


def test_passwords() -> None:
    saved = hash_password("correct horse")
    assert saved.startswith("$argon2id$")
    assert check_password(saved, "correct horse")
    assert not check_password(saved, "wrong")
    assert not check_password(None, "anything")


def test_phone_numbers_are_encrypted() -> None:
    one, two = vault.encrypt("+919876543210"), vault.encrypt("+919876543210")
    assert one != two
    assert b"9876543210" not in one
    assert vault.decrypt(one) == "+919876543210"
    with pytest.raises(Exception):  # noqa: B017 any change must be noticed
        vault.decrypt(one[:-1] + bytes([one[-1] ^ 1]))


def test_login_tokens() -> None:
    user = uuid4()
    token = vault.access_token(user)
    assert vault.read_access_token(token) == user
    assert vault.read_access_token(token[:-2] + "xx") is None
    none_token = "eyJhbGciOiJub25lIn0." + token.split(".")[1] + "."
    assert vault.read_access_token(none_token) is None


def test_photos_lose_hidden_data_but_keep_the_place() -> None:
    data, point = clean_photo(photo(gps=True))
    assert b"SECRET-CAMERA" not in data
    assert point == pytest.approx((26.9, 75.8))
    with Image.open(io.BytesIO(data)) as image:
        assert image.format == "JPEG"
        assert len(image.getexif()) == 0


def test_png_and_webp_are_allowed() -> None:
    for kind in ("PNG", "WEBP"):
        assert clean_photo(photo(kind))[1] is None


def test_bad_photos_are_refused() -> None:
    for data in (b"", b"<svg></svg>", b"MZ not a photo", photo("GIF"), b"\xff\xd8\xff" + b"x" * 99):
        with pytest.raises(BadPhotoError):
            clean_photo(data)
    with pytest.raises(BadPhotoError):
        clean_photo(photo() + b"0" * 6_000_000)

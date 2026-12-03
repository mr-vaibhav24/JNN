"""Checks photos, removes hidden data, and saves them in private storage."""

import hashlib
import io
from typing import Any, Protocol

import boto3
from botocore.config import Config
from PIL import Image, ImageOps

from app.config import Settings

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
Point = tuple[float, float]  # latitude, longitude


class BadPhotoError(ValueError):
    pass


def _degrees(parts: Any, ref: Any, negative: str) -> float:
    value = float(parts[0]) + float(parts[1]) / 60 + float(parts[2]) / 3600
    return -value if ref == negative else value


def _gps(image: Image.Image) -> Point | None:
    try:
        gps = image.getexif().get_ifd(0x8825)
        lat = _degrees(gps[2], gps.get(1), "S")
        lon = _degrees(gps[4], gps.get(3), "W")
    except Exception:  # bad or missing photo data is normal
        return None
    return (lat, lon) if abs(lat) <= 90 and abs(lon) <= 180 else None


def clean_photo(data: bytes) -> tuple[bytes, Point | None]:
    """Draws the photo again as JPEG. The new file has no hidden data."""
    if not data or len(data) > MAX_BYTES:
        raise BadPhotoError
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > MAX_PIXELS:
                raise BadPhotoError
            point = _gps(image)
            # exif_transpose keeps the picture the right way up
            picture = ImageOps.exif_transpose(image).convert("RGB")
            picture.thumbnail((2000, 2000))
            fresh = Image.new("RGB", picture.size)
            fresh.paste(picture)
            out = io.BytesIO()
            fresh.save(out, "JPEG", quality=82)
            return out.getvalue(), point
    except BadPhotoError:
        raise
    except Exception as error:
        raise BadPhotoError from error


def object_key(folder: str, owner: bytes, data: bytes) -> str:
    """Made from the content, so sending the same photo twice saves it once."""
    return f"{folder}/{hashlib.sha256(owner + hashlib.sha256(data).digest()).hexdigest()}.jpg"


class Storage(Protocol):
    def save(self, key: str, data: bytes) -> None: ...

    def load(self, key: str) -> bytes | None: ...

    def delete(self, key: str) -> None: ...


class S3Storage:
    def __init__(self, settings: Settings) -> None:
        if not (settings.s3_endpoint and settings.s3_access_key and settings.s3_secret_key):
            raise ValueError("photo storage is not set up")
        self._bucket = settings.s3_bucket
        self._ready = False
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key.get_secret_value(),
            aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
            region_name="us-east-1",
            config=Config(
                connect_timeout=5,
                read_timeout=20,
                retries={"max_attempts": 2},
                s3={"addressing_style": "path"},
                request_checksum_calculation="when_required",
            ),
        )

    def keys(self) -> list[str]:
        try:
            pages = self._client.get_paginator("list_objects_v2").paginate(Bucket=self._bucket)
            return [item["Key"] for page in pages for item in page.get("Contents", [])]
        except self._client.exceptions.NoSuchBucket:
            return []

    def load(self, key: str) -> bytes | None:
        try:
            data: bytes = self._client.get_object(Bucket=self._bucket, Key=key)["Body"].read()
        except (self._client.exceptions.NoSuchKey, self._client.exceptions.NoSuchBucket):
            return None
        return data

    def delete(self, key: str) -> None:
        """A file that is already gone is fine."""
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
        except self._client.exceptions.NoSuchBucket:
            return

    def save(self, key: str, data: bytes) -> None:
        if not self._ready:
            buckets = [b["Name"] for b in self._client.list_buckets()["Buckets"]]
            if self._bucket not in buckets:
                self._client.create_bucket(Bucket=self._bucket)
            self._ready = True
        kind = "audio/ogg" if key.endswith(".ogg") else "image/jpeg"
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data, ContentType=kind)

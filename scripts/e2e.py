"""Sends one test complaint with a photo to a running server, and checks the photo was saved."""

import io
import json
import os
import time
import uuid

import boto3
import httpx
from PIL import Image

api = httpx.Client(base_url="http://127.0.0.1:8000", timeout=20)
for _ in range(60):
    try:
        if api.get("/ready").status_code == 200:
            break
    except httpx.HTTPError:
        pass
    time.sleep(0.5)
else:
    raise SystemExit("::error::the server is not ready")

catalog = api.get("/api/v1/public/catalog").json()
ward = next(w for w in catalog["wards"] if w["ward_no"] == 72)
category = next(c for c in catalog["categories"] if c["parent_id"] is None)
picture = io.BytesIO()
Image.new("RGB", (50, 50), "blue").save(picture, "PNG")
data = {
    "key": str(uuid.uuid4()), "name": "TEST Citizen", "mobile": "6999999999", "ward_id": ward["id"],
    "category_id": category["id"], "description": "TEST problem", "address": "TEST street",
    "consent": True, "language": "en",
}
answer = api.post(
    "/api/v1/public/complaints",
    data={"data": json.dumps(data)},
    files={"photos": ("a.png", picture.getvalue(), "image/png")},
)
if answer.status_code != 201:
    raise SystemExit(f"::error::complaint failed: {answer.status_code} {answer.text}")
code = answer.json()["ticket_code"]
events = api.post("/api/v1/public/track", json={"ticket_code": code}).json()["events"]
assert [e["kind"] for e in events] == ["CREATED", "ASSIGNED"], events
store = boto3.client(
    "s3", endpoint_url=os.environ["JNN_S3_ENDPOINT"], region_name="us-east-1",
    aws_access_key_id=os.environ["JNN_S3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["JNN_S3_SECRET_KEY"],
)
key = store.list_objects_v2(Bucket="jnn-private")["Contents"][0]["Key"]
assert store.get_object(Bucket="jnn-private", Key=key)["Body"].read(3).hex() == "ffd8ff"
if httpx.get(f"{os.environ['JNN_S3_ENDPOINT']}/jnn-private/{key}").status_code != 403:
    raise SystemExit("::error::the photo can be opened without a password")
print("OK", code)

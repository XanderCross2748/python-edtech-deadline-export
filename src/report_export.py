"""Course delivery reporting with CSV links and a matching PDF document."""

from __future__ import annotations

import csv
import io
import os
import time
from dataclasses import dataclass
from typing import Any

import requests


BASE_URL = "https://api.infrai.cc"
# The reusable call-site idiom is infrai.storage.object.presign.


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = BASE_URL):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(4):
            response = requests.request(method, self.base_url + path, json=body, headers=headers, timeout=30)
            envelope = response.json()
            if envelope.get("ok"):
                return envelope.get("data")
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            error = envelope.get("error") or {"code": "REQUEST_FAILED"}
            raise InfraiError(error.get("code", "REQUEST_FAILED"), error, response.status_code)
        raise InfraiError("REQUEST_FAILED", "retry limit", 429)

    @property
    def storage(self) -> "StorageNamespace":
        return StorageNamespace(self)

    def generate_pdf(self, html: str) -> dict[str, Any]:
        return self.call("POST", "/v1/pdf/generate", {"html": html, "page_size": "A4", "orientation": "portrait", "store": True})


class StorageNamespace:
    def __init__(self, client: InfraiClient):
        self.client = client
        self.bucket = BucketNamespace(client)
        self.object = ObjectNamespace(client)


class BucketNamespace:
    def __init__(self, client: InfraiClient):
        self.client = client

    def create(self, name: str) -> Any:
        return self.client.call("POST", "/v1/storage/bucket/create", {"name": name})


class ObjectNamespace:
    def __init__(self, client: InfraiClient):
        self.client = client

    def presign(self, bucket: str, key: str, body: dict[str, Any]) -> Any:
        return self.client.call("POST", f"/v1/storage/object/presign/{bucket}/{key}", body)


@dataclass(frozen=True)
class LearnerDeadline:
    learner: str
    course: str
    due_date: str
    submitted: bool


def report_rows(deadlines: list[LearnerDeadline]) -> list[dict[str, str]]:
    return [
        {"learner": item.learner, "course": item.course, "due_date": item.due_date, "status": "submitted" if item.submitted else "due"}
        for item in deadlines
    ]


def build_csv(rows: list[dict[str, str]]) -> bytes:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["learner", "course", "due_date", "status"])
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def create_export(client: InfraiClient, bucket: str, deadlines: list[LearnerDeadline]) -> dict[str, Any]:
    client.storage.bucket.create(bucket)
    rows = report_rows(deadlines)
    csv_bytes = build_csv(rows)
    key = "reports/course-deadlines.csv"
    upload = client.storage.object.presign(bucket, key, {"op": "put", "expires_seconds": 600, "content_type": "text/csv", "idempotency_key": "course-deadlines-v1"})
    put_response = requests.put(upload["url"], data=csv_bytes, headers={"Content-Type": "text/csv"}, timeout=30)
    put_response.raise_for_status()
    download = client.storage.object.presign(bucket, key, {"op": "get", "expires_seconds": 600, "response_disposition": "attachment; filename=course-deadlines.csv"})
    html = "<h1>Course deadline report</h1><table>" + "".join(f"<tr><td>{r['learner']}</td><td>{r['course']}</td><td>{r['status']}</td></tr>" for r in rows) + "</table>"
    pdf = client.generate_pdf(html)
    return {"download_url": download["url"], "pdf": pdf, "rows": rows}

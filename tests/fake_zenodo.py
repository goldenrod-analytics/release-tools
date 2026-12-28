"""A stand-in for Zenodo's deposit API, for tests that must never reach the real one.

It keeps depositions in memory, records every request it receives, and answers the way Zenodo's
API documentation says Zenodo answers. Where the documentation is silent, the behaviour it assumes
is listed in tests/reference/README.md and checked by hand on the sandbox.

The script under test talks to it through the same `transport` callable it would use for the real
service: transport(method, url, headers, body) -> (status, response body).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote

BASE = "https://sandbox.zenodo.org"
TOKEN = "test-token-not-real"
DOI_PREFIX = "10.5072"  # the sandbox prefix in Zenodo's own examples


@dataclass
class Request:
    method: str
    path: str
    headers: dict[str, str]
    body: bytes | None

    def json(self) -> Any:
        return json.loads(self.body or b"null")


@dataclass
class Deposition:
    id: int
    conceptrecid: int
    metadata: dict[str, Any]
    files: dict[int, tuple[str, bytes]] = field(default_factory=dict)
    published: bool = False

    def as_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "conceptrecid": str(self.conceptrecid),
            "submitted": self.published,
            "state": "done" if self.published else "unsubmitted",
            "metadata": self.metadata,
            "links": {
                "self": f"{BASE}/api/deposit/depositions/{self.id}",
                "html": f"{BASE}/deposit/{self.id}",
                "bucket": f"{BASE}/api/files/bucket-{self.id}",
            },
        }


class FakeZenodo:
    def __init__(self) -> None:
        self.requests: list[Request] = []
        self.depositions: dict[int, Deposition] = {}
        self._next_id = 1000
        self._next_file = 1

    # --- setting up what already exists --------------------------------------------------------

    def existing_release(self, version: str, files: dict[str, bytes] | None = None) -> Deposition:
        """A concept with one published version, as the first release would leave it."""
        concept = self._new_id()
        dep = Deposition(self._new_id(), concept, {"title": "Example", "version": version})
        for name, data in (files or {"example-v" + version + ".zip": b"old"}).items():
            dep.files[self._new_file()] = (name, data)
        dep.published = True
        self.depositions[dep.id] = dep
        return dep

    def drafts(self) -> list[Deposition]:
        return [d for d in self.depositions.values() if not d.published]

    def calls(self, method: str, contains: str = "") -> list[Request]:
        return [r for r in self.requests if r.method == method and contains in r.path]

    def creates(self) -> list[Request]:
        """Requests that create a brand-new record: the exact path, not one that merely starts
        with it, as a new version's does."""
        return [
            r for r in self.requests if r.method == "POST" and r.path == "/api/deposit/depositions"
        ]

    # --- the transport ------------------------------------------------------------------------

    def __call__(
        self, method: str, url: str, headers: dict[str, str], body: bytes | None
    ) -> tuple[int, bytes]:
        assert url.startswith(BASE), f"request left the fake Zenodo: {url}"
        path = url[len(BASE) :]
        self.requests.append(Request(method, path, dict(headers), body))
        if headers.get("Authorization") != f"Bearer {TOKEN}":
            return 401, _j({"message": "The server could not verify that you are authorized."})
        parts = [unquote(p) for p in path.split("?")[0].strip("/").split("/")]
        try:
            return self._route(method, parts, body)
        except KeyError:
            return 404, _j({"message": "Not found"})

    def _route(self, method: str, p: list[str], body: bytes | None) -> tuple[int, bytes]:
        if p[:3] == ["api", "deposit", "depositions"]:
            if method == "POST" and len(p) == 3:
                return self._create(json.loads(body or b"{}"))
            dep = self.depositions[int(p[3])]
            if method == "GET" and len(p) == 4:
                return 200, _j(dep.as_json())
            if method == "PUT" and len(p) == 4:
                return self._update(dep, json.loads(body or b"{}"))
            if method == "GET" and p[4:] == ["files"]:
                return 200, _j(
                    [{"id": str(fid), "filename": n} for fid, (n, _) in dep.files.items()]
                )
            if method == "DELETE" and p[4] == "files":
                if dep.published:
                    return 403, _j(
                        {"message": "only unpublished depositions' files may be deleted"}
                    )
                del dep.files[int(p[5])]
                return 204, b""
            if method == "POST" and p[4:] == ["actions", "newversion"]:
                return self._new_version(dep)
            if method == "POST" and p[4:] == ["actions", "publish"]:
                return self._publish(dep)
        if p[:2] == ["api", "files"] and method == "PUT":
            dep = self.depositions[int(p[2].removeprefix("bucket-"))]
            dep.files[self._new_file()] = ("/".join(p[3:]), body or b"")
            return 201, _j({"key": "/".join(p[3:]), "size": len(body or b"")})
        if p[:2] == ["api", "records"] and method == "GET":
            return self._record(int(p[2]))
        return 404, _j({"message": "Not found"})

    def _create(self, payload: dict[str, Any]) -> tuple[int, bytes]:
        concept = self._new_id()
        dep = Deposition(self._new_id(), concept, {})
        self.depositions[dep.id] = dep
        self._apply(dep, payload.get("metadata", {}))
        return 201, _j(dep.as_json())

    def _update(self, dep: Deposition, payload: dict[str, Any]) -> tuple[int, bytes]:
        if dep.published:
            return 400, _j({"message": "Deposition is published"})
        dep.metadata = {}
        self._apply(dep, payload.get("metadata", {}))
        return 200, _j(dep.as_json())

    def _apply(self, dep: Deposition, metadata: dict[str, Any]) -> None:
        dep.metadata = dict(metadata)
        if metadata.get("prereserve_doi") is True:
            dep.metadata["prereserve_doi"] = {
                "doi": f"{DOI_PREFIX}/zenodo.{dep.id}",
                "recid": dep.id,
            }

    def _new_version(self, dep: Deposition) -> tuple[int, bytes]:
        existing = [d for d in self.drafts() if d.conceptrecid == dep.conceptrecid]
        if existing:  # "will have no effect": the existing draft stays the latest draft
            draft = existing[0]
        else:  # a snapshot: inherits the metadata and the files
            draft = Deposition(self._new_id(), dep.conceptrecid, dict(dep.metadata))
            draft.metadata.pop("prereserve_doi", None)
            for name, data in dep.files.values():
                draft.files[self._new_file()] = (name, data)
            self.depositions[draft.id] = draft
        body = dep.as_json()
        body["links"]["latest_draft"] = f"{BASE}/api/deposit/depositions/{draft.id}"
        return 201, _j(body)

    def _publish(self, dep: Deposition) -> tuple[int, bytes]:
        if dep.published:
            return 400, _j({"message": "Deposition is already published"})
        dep.published = True
        body = dep.as_json()
        body["doi"] = f"{DOI_PREFIX}/zenodo.{dep.id}"
        body["conceptdoi"] = f"{DOI_PREFIX}/zenodo.{dep.conceptrecid}"
        return 202, _j(body)

    def _record(self, recid: int) -> tuple[int, bytes]:
        published = [d for d in self.depositions.values() if d.published]
        version = next((d for d in published if d.id == recid), None)
        if version is None:  # a concept's record number: its latest published version
            versions = [d for d in published if d.conceptrecid == recid]
            if not versions:
                raise KeyError(recid)
            version = max(versions, key=lambda d: d.id)
        return 200, _j(
            {
                "id": version.id,
                "conceptrecid": str(version.conceptrecid),
                "doi": f"{DOI_PREFIX}/zenodo.{version.id}",
                "conceptdoi": f"{DOI_PREFIX}/zenodo.{version.conceptrecid}",
                "metadata": version.metadata,
            }
        )

    def _new_id(self) -> int:
        self._next_id += 1
        return self._next_id

    def _new_file(self) -> int:
        self._next_file += 1
        return self._next_file


def _j(value: Any) -> bytes:
    return json.dumps(value).encode("utf-8")

"""Archive a GitHub release on Zenodo, in two steps.

1. **prepare**: reads the project's CITATION.cff, creates an unpublished Zenodo draft (or a new
   version of the project's existing record), uploads the release's source archive, and reserves
   the version's DOI. It never publishes.
2. **publish**: publishes that one draft, once a person has approved, and only if the draft still
   matches the release.

A Zenodo record can't be deleted once published, and its DOI is permanent, so every check here runs
before the request that would change something.

Where each Zenodo and CITATION.cff value comes from is recorded in tests/reference/README.md.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import yaml

Transport = Callable[[str, str, dict[str, str], bytes | None], tuple[int, bytes]]

TARGETS = {
    "sandbox": "https://sandbox.zenodo.org",
    "production": "https://zenodo.org",
}

# CITATION.cff's SPDX identifier -> Zenodo's id for the same license. Each entry is read from
# Zenodo's license list (tests/reference/README.md); add one only with its source. A license that
# isn't here is refused, because Zenodo silently uses its own default (cc-by) when given none it
# recognizes.
LICENSES = {
    "Apache-2.0": "apache-2.0",  # https://zenodo.org/api/vocabularies/licenses/apache-2.0
}

ORCID_URL = "https://orcid.org/"
ZENODO_DOI = re.compile(r"^(10\.(?:5281|5072))/zenodo\.(\d+)$")  # production, sandbox


class CitationError(Exception):
    """CITATION.cff is missing something the record needs, or holds something it can't use."""


class ReleaseError(Exception):
    """The release can't be archived as asked; nothing was changed on Zenodo."""


class SkipRelease(Exception):
    """The release isn't one to archive (a pre-release); nothing to do."""


@dataclass(frozen=True)
class Author:
    given: str
    family: str
    affiliation: str | None
    orcid: str | None


@dataclass(frozen=True)
class Citation:
    title: str
    version: str
    license: str
    abstract: str
    authors: tuple[Author, ...]
    doi: str | None


@dataclass(frozen=True)
class Prepared:
    draft_id: int
    reserved_doi: str
    draft_url: str


@dataclass(frozen=True)
class Published:
    version_doi: str
    concept_doi: str


# --- CITATION.cff -------------------------------------------------------------------------------


def read_citation(text: str) -> Citation:
    """Read the fields the Zenodo record needs from a CITATION.cff, refusing any that are missing."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise CitationError("CITATION.cff is not a mapping of keys to values")

    def required(key: str) -> Any:
        value = data.get(key)
        if value in (None, "", []):
            raise CitationError(f"CITATION.cff has no {key}, which the Zenodo record needs")
        return value

    license = required("license")
    if not isinstance(license, str):
        raise CitationError(
            f"CITATION.cff lists several licenses ({license}); the Zenodo record takes one license"
        )
    title = str(required("title"))
    version = str(required("version"))
    abstract = str(required("abstract"))

    authors = []
    for person in required("authors"):
        given, family = person.get("given-names"), person.get("family-names")
        if not given or not family:
            raise CitationError(
                f"an author in CITATION.cff has no given-names or no family-names: {person}"
            )
        orcid = person.get("orcid")
        authors.append(
            Author(
                given=str(given),
                family=str(family),
                affiliation=person.get("affiliation") or None,
                orcid=str(orcid) if orcid else None,
            )
        )
    doi = data.get("doi")
    return Citation(title, version, license, abstract, tuple(authors), str(doi) if doi else None)


def zenodo_metadata(c: Citation, *, acknowledgement: str, release_url: str) -> dict[str, Any]:
    """The Zenodo deposit metadata for this release."""
    zenodo_license = LICENSES.get(c.license)
    if zenodo_license is None:
        raise CitationError(
            f"the license {c.license!r} has no entry in this script's table of Zenodo license ids. "
            "Add it, with its source, rather than let Zenodo apply its own default"
        )
    creators = []
    for a in c.authors:
        creator = {"name": f"{a.family}, {a.given}"}
        if a.affiliation:
            creator["affiliation"] = a.affiliation
        if a.orcid:
            creator["orcid"] = a.orcid.removeprefix(ORCID_URL)
        creators.append(creator)
    metadata: dict[str, Any] = {
        "upload_type": "software",
        "title": c.title,
        "version": c.version,
        "creators": creators,
        # Zenodo's description and notes accept HTML, so text is escaped, not read as markup.
        "description": html.escape(c.abstract, quote=False),
        "license": zenodo_license,
        "related_identifiers": [{"identifier": release_url, "relation": "isSupplementTo"}],
    }
    if acknowledgement.strip():
        metadata["notes"] = html.escape(acknowledgement, quote=False)
    return metadata


# --- checks before anything is uploaded ---------------------------------------------------------


def check_release(tag: str, c: Citation, *, prerelease: bool) -> None:
    """Refuse a release whose tag and CITATION.cff version disagree; skip a pre-release."""
    if prerelease:
        raise SkipRelease(f"{tag} is a pre-release; pre-releases are not archived")
    if tag != f"v{c.version}":
        raise ReleaseError(
            f"the release tag {tag!r} does not match CITATION.cff's version {c.version!r}; "
            f"the tag should be 'v{c.version}'"
        )


def zenodo_url(target: str) -> str:
    """The Zenodo to use, which the caller must name: 'sandbox' or 'production'."""
    if target not in TARGETS:
        raise ReleaseError(
            f"the target must be 'sandbox' or 'production', not {target!r}; "
            "naming it is required, so nothing is published for real by accident"
        )
    return TARGETS[target]


def archive_name(owner: str, repo: str, tag: str) -> str:
    """The archive's name on Zenodo: "repository-tag.zip".

    Zenodo's own GitHub integration also puts the owner in front ("owner/repository-tag.zip"), but
    the sandbox answered 404 to an upload whose name held a "/", so the owner is left out. It is
    still part of the record, in the link back to the release.
    """
    return f"{repo}-{tag}.zip"


# --- talking to Zenodo --------------------------------------------------------------------------


def urllib_transport(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, bytes]:
    """The real transport, for real Zenodo. Tests use a fake one instead."""
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


class Zenodo:
    def __init__(self, base_url: str, token: str, *, transport: Transport) -> None:
        if not token.strip():
            raise ReleaseError(
                "the Zenodo token is empty. GitHub passes an empty string, with no error, when a "
                "secret doesn't reach a shared workflow: check that the calling workflow passes "
                "the Zenodo secret, and that the secret is available to this repository"
            )
        self._base = base_url.rstrip("/")
        self._token = token
        self._transport = transport

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        data: bytes | None = None,
        expect: tuple[int, ...] = (200,),
    ) -> Any:
        url = path if path.startswith("http") else self._base + path
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}
        body = data
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(json_body).encode("utf-8")
        elif data is not None:
            headers["Content-Type"] = "application/octet-stream"
        status, raw = self._transport(method, url, headers, body)
        if status not in expect:
            raise ReleaseError(f"Zenodo answered {method} {path} with {status}: {_message(raw)}")
        return json.loads(raw) if raw else None


def _message(raw: bytes) -> str:
    try:
        return str(json.loads(raw).get("message", raw[:300]))
    except (ValueError, AttributeError):
        return raw[:300].decode("utf-8", "replace")


# --- the two steps ------------------------------------------------------------------------------


def prepare(
    z: Zenodo,
    c: Citation,
    *,
    tag: str,
    archive: bytes,
    archive_name: str,
    acknowledgement: str,
    release_url: str,
    earlier_release_exists: bool,
) -> Prepared:
    """Create an unpublished draft holding this release, with its DOI reserved. Never publishes."""
    metadata = zenodo_metadata(c, acknowledgement=acknowledgement, release_url=release_url)
    metadata["prereserve_doi"] = True

    if c.doi is None:
        if earlier_release_exists:
            raise ReleaseError(
                "CITATION.cff has no concept DOI, but this repository has an earlier release. "
                "Creating a record now would start a second, unrelated record on Zenodo. Add the "
                "concept DOI from the first release to CITATION.cff's doi field first"
            )
        draft = z.request(
            "POST", "/api/deposit/depositions", json_body={"metadata": metadata}, expect=(201,)
        )
    else:
        draft = _new_version_draft(z, c)
        for f in z.request("GET", f"/api/deposit/depositions/{draft['id']}/files"):
            z.request(
                "DELETE", f"/api/deposit/depositions/{draft['id']}/files/{f['id']}", expect=(204,)
            )
        draft = z.request(
            "PUT", f"/api/deposit/depositions/{draft['id']}", json_body={"metadata": metadata}
        )

    z.request(
        "PUT",
        draft["links"]["bucket"] + "/" + quote(archive_name, safe=""),
        data=archive,
        expect=(200, 201),
    )
    return Prepared(
        draft_id=int(draft["id"]),
        reserved_doi=str(draft["metadata"]["prereserve_doi"]["doi"]),
        draft_url=str(draft["links"]["html"]),
    )


def _new_version_draft(z: Zenodo, c: Citation) -> dict[str, Any]:
    """A fresh new-version draft of the record CITATION.cff's concept DOI names."""
    assert c.doi is not None
    match = ZENODO_DOI.match(c.doi)
    if match is None:
        raise ReleaseError(f"CITATION.cff's doi {c.doi!r} is not a Zenodo DOI")
    prefix, recid = match.group(1), match.group(2)
    record = z.request("GET", f"/api/records/{recid}")
    concept = str(record["conceptrecid"])
    if concept != recid:
        raise ReleaseError(
            f"CITATION.cff's doi {c.doi} is a version DOI, the DOI of one release. It should be the "
            f"concept DOI, which covers all versions: {prefix}/zenodo.{concept}"
        )
    latest_version = record["metadata"].get("version")
    if latest_version == c.version:
        raise ReleaseError(
            f"version {c.version} is already archived on Zenodo as {record['doi']}; "
            "nothing to prepare"
        )
    answer = z.request(
        "POST", f"/api/deposit/depositions/{record['id']}/actions/newversion", expect=(201,)
    )
    draft: dict[str, Any] = z.request("GET", answer["links"]["latest_draft"])
    # A fresh new version copies the latest published version's metadata. Zenodo returns an
    # existing unpublished draft instead of an error, so a different version here means one has
    # already been prepared.
    if draft["metadata"].get("version") != latest_version:
        raise ReleaseError(
            f"this record already has an unpublished draft, for version "
            f"{draft['metadata'].get('version')}: {draft['links']['html']}. Publish or discard it "
            "before preparing another"
        )
    return draft


def publish(z: Zenodo, draft_id: int, c: Citation, *, tag: str) -> Published:
    """Publish one prepared draft, if it still matches the release."""
    check_release(tag, c, prerelease=False)
    draft = z.request("GET", f"/api/deposit/depositions/{draft_id}")
    if draft.get("submitted") or draft.get("state") == "done":
        raise ReleaseError(f"record {draft_id} is already published; there is nothing to publish")
    if draft["metadata"].get("version") != c.version:
        raise ReleaseError(
            f"draft {draft_id} is for version {draft['metadata'].get('version')}, "
            f"but the release is version {c.version}"
        )
    files = z.request("GET", f"/api/deposit/depositions/{draft_id}/files")
    if len(files) != 1:
        raise ReleaseError(
            f"draft {draft_id} should hold exactly one archive, the release's, but holds "
            f"{len(files)} files: {draft['links']['html']}"
        )
    done = z.request("POST", f"/api/deposit/depositions/{draft_id}/actions/publish", expect=(202,))
    return Published(version_doi=str(done["doi"]), concept_doi=str(done["conceptdoi"]))


# --- the command line the action runs -----------------------------------------------------------

STEPS = ("prepare", "publish")


def main(
    argv: list[str] | None = None,
    env: Mapping[str, str] | None = None,
    *,
    transport: Transport = urllib_transport,
) -> int:
    """Run one step, as the action does: settings come from environment variables, and results go
    where GitHub shows them (the step summary and the step outputs). Returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--citation", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args(argv)
    env = os.environ if env is None else env
    token = env.get("ZENODO_TOKEN", "")
    try:
        _run(args.citation, args.archive, env, token, transport)
    except SkipRelease as skip:
        _summary(env, f"**Skipped.** {skip}")
        return 0
    except (ReleaseError, CitationError) as error:
        message = _redact(str(error), token)
        print(f"::error::{message}", file=sys.stderr)
        _summary(env, f"**Failed.** {message}")
        return 1
    return 0


def _run(
    citation_path: Path,
    archive_path: Path,
    env: Mapping[str, str],
    token: str,
    transport: Transport,
) -> None:
    step = env.get("ZR_STEP", "")
    if step not in STEPS:
        raise ReleaseError(f"the step must be 'prepare' or 'publish', not {step!r}")
    base = zenodo_url(env.get("ZR_TARGET", ""))
    if step == "publish" and not env.get("ZR_DRAFT_ID", "").strip().isdigit():
        raise ReleaseError("publishing needs the draft's number, which the prepare step reported")
    c = read_citation(citation_path.read_text(encoding="utf-8"))
    tag = env.get("ZR_TAG", "")
    check_release(tag, c, prerelease=env.get("ZR_PRERELEASE", "false").lower() == "true")
    z = Zenodo(base, token, transport=transport)

    if step == "prepare":
        owner, repo = env.get("ZR_REPOSITORY", "").split("/", 1)
        server = env.get("ZR_SERVER", "https://github.com")
        prepared = prepare(
            z,
            c,
            tag=tag,
            archive=archive_path.read_bytes(),
            archive_name=archive_name(owner, repo, tag),
            acknowledgement=env.get("ZR_ACKNOWLEDGEMENT", ""),
            release_url=f"{server}/{owner}/{repo}/tree/{tag}",
            earlier_release_exists=int(env.get("EARLIER_RELEASES", "0") or 0) > 0,
        )
        _outputs(env, {"draft-id": str(prepared.draft_id), "doi": prepared.reserved_doi})
        _summary(
            env,
            f"**Prepared {c.title} {c.version} on Zenodo, unpublished.**\n\n"
            f"- Reserved DOI: `{prepared.reserved_doi}`. It works only once the draft is published.\n"
            f"- Draft: {prepared.draft_url}\n"
            f"- Draft number, for the publish step: `{prepared.draft_id}`\n",
        )
    else:
        published = publish(z, int(env["ZR_DRAFT_ID"]), c, tag=tag)
        _outputs(env, {"draft-id": env["ZR_DRAFT_ID"], "doi": published.version_doi})
        _summary(
            env,
            f"**Published {c.title} {c.version} on Zenodo.**\n\n"
            f"- This version's DOI: `{published.version_doi}`\n"
            f"- Concept DOI, for all versions: `{published.concept_doi}`\n",
        )


def _redact(text: str, token: str) -> str:
    return text.replace(token, "***") if token.strip() else text


def _summary(env: Mapping[str, str], markdown: str) -> None:
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(markdown + "\n")
    print(markdown)


def _outputs(env: Mapping[str, str], values: dict[str, str]) -> None:
    path = env.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.writelines(f"{key}={value}\n" for key, value in values.items())


if __name__ == "__main__":
    sys.exit(main())

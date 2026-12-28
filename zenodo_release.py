"""Archive a GitHub release on Zenodo, in two steps: prepare a draft with a reserved DOI, then
publish it once a person has approved.

Outline only: the names and signatures the tests in tests/ are written against. Nothing is
implemented yet; every function raises NotImplementedError.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Transport = Callable[[str, str, dict[str, str], bytes | None], tuple[int, bytes]]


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


def read_citation(text: str) -> Citation:
    raise NotImplementedError


def zenodo_metadata(c: Citation, *, acknowledgement: str, release_url: str) -> dict[str, Any]:
    raise NotImplementedError


def check_release(tag: str, c: Citation, *, prerelease: bool) -> None:
    raise NotImplementedError


def zenodo_url(target: str) -> str:
    raise NotImplementedError


def archive_name(owner: str, repo: str, tag: str) -> str:
    raise NotImplementedError


class Zenodo:
    def __init__(self, base_url: str, token: str, *, transport: Transport) -> None:
        raise NotImplementedError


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
    raise NotImplementedError


def publish(z: Zenodo, draft_id: int, c: Citation, *, tag: str) -> Published:
    raise NotImplementedError

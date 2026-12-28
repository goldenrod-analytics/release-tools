"""Shared helpers for the Zenodo release tests.

Every person, institution and award line here is made up. Real ones never appear in this
repository (CLAUDE.md, "Nothing here names a project's people, client or funder").
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fake_zenodo import BASE, TOKEN, FakeZenodo

import zenodo_release as zr

# Three made-up authors, deliberately NOT in alphabetical order, so a test can tell
# "kept the file's order" from "sorted them".
AUTHORS: list[dict[str, str]] = [
    {
        "given-names": "Cora",
        "family-names": "Example",
        "affiliation": "Example University",
        "orcid": "https://orcid.org/0000-0002-1825-0097",
    },
    {"given-names": "Ada", "family-names": "Sample", "affiliation": "Example University"},
    {"given-names": "Ben", "family-names": "Placeholder"},
]

ACKNOWLEDGEMENT = "Funded by the EXAMPLE FUND XY Award 2099-12345-67890"


def citation_text(**changes: Any) -> str:
    """A valid CITATION.cff; pass a key with value None to leave it out."""
    data: dict[str, Any] = {
        "cff-version": "1.2.0",
        "message": "If you use this software, please cite it using the metadata from this file.",
        "title": "example-package",
        "version": "0.1.0",
        "license": "Apache-2.0",
        "abstract": "Computes example things from example data.",
        "authors": AUTHORS,
    }
    for key, value in changes.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def citation(**changes: Any) -> zr.Citation:
    return zr.read_citation(citation_text(**changes))


@pytest.fixture
def fake() -> FakeZenodo:
    return FakeZenodo()


@pytest.fixture
def zenodo(fake: FakeZenodo) -> zr.Zenodo:
    return zr.Zenodo(BASE, TOKEN, transport=fake)


RELEASE_URL = "https://github.com/example-org/example-package/tree/v0.1.0"
ARCHIVE = b"PK\x03\x04 a made-up zip archive"

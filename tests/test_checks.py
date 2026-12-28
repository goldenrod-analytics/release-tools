"""Checks before anything is uploaded: tests 9 to 11, and skipping pre-releases.

Each of these must stop the run before a single request reaches Zenodo.
"""

from __future__ import annotations

import pytest
from conftest import citation
from fake_zenodo import BASE, FakeZenodo

import zenodo_release as zr


# 9. The tag and the version must agree.
def test_9_a_tag_matching_the_version_passes() -> None:
    zr.check_release("v0.1.0", citation(), prerelease=False)


@pytest.mark.parametrize("tag", ["v0.1.1", "0.1.0", "v0.1.0-rc1"])
def test_9_a_tag_not_matching_the_version_is_refused(tag: str) -> None:
    with pytest.raises(zr.ReleaseError, match="0.1.0"):
        zr.check_release(tag, citation(), prerelease=False)


# Decided 2026-12-28: a GitHub pre-release is skipped, not archived.
def test_a_pre_release_is_skipped() -> None:
    with pytest.raises(zr.SkipRelease):
        zr.check_release("v0.1.0", citation(), prerelease=True)


# 10. An empty token is refused with a plain message, before any request is made. GitHub turns a
#     secret that fails to reach a shared workflow into an empty string, with no error.
@pytest.mark.parametrize("token", ["", "   "])
def test_10_an_empty_token_is_refused_before_any_request(token: str, fake: FakeZenodo) -> None:
    with pytest.raises(zr.ReleaseError, match="secret"):
        zr.Zenodo(BASE, token, transport=fake)
    assert fake.requests == []


# 11. Sandbox or production must be stated; leaving it out is an error.
def test_11_the_target_must_be_named() -> None:
    assert zr.zenodo_url("sandbox") == "https://sandbox.zenodo.org"
    assert zr.zenodo_url("production") == "https://zenodo.org"
    for missing in ("", "zenodo", "Sandbox "):
        with pytest.raises(zr.ReleaseError, match="sandbox"):
            zr.zenodo_url(missing)

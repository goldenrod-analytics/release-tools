"""The "publish" step: tests 20 to 22 of the approved list.

Publish runs only when a person starts it, after approval. It publishes the one draft it is given,
and only if that draft still matches the release.
"""

from __future__ import annotations

import pytest
from conftest import ACKNOWLEDGEMENT, ARCHIVE, RELEASE_URL, citation
from fake_zenodo import FakeZenodo

import zenodo_release as zr


def prepared(z: zr.Zenodo) -> zr.Prepared:
    return zr.prepare(
        z,
        citation(),
        tag="v0.1.0",
        archive=ARCHIVE,
        archive_name=zr.archive_name("example-org", "example-package", "v0.1.0"),
        acknowledgement=ACKNOWLEDGEMENT,
        release_url=RELEASE_URL,
        earlier_release_exists=False,
    )


# 20. Publish publishes the named draft and nothing else, and reports both DOIs.
def test_20_publish_publishes_exactly_the_named_draft(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    draft = prepared(zenodo)
    result = zr.publish(zenodo, draft.draft_id, citation(), tag="v0.1.0")
    assert [r.path for r in fake.calls("POST", "publish")] == [
        f"/api/deposit/depositions/{draft.draft_id}/actions/publish"
    ]
    assert result.version_doi == draft.reserved_doi
    concept = fake.depositions[draft.draft_id].conceptrecid
    assert result.concept_doi == f"10.5072/zenodo.{concept}"


# 21. A draft that no longer matches the release is refused, not published broken.
def test_21_a_draft_whose_archive_was_removed_is_refused(
    zenodo: zr.Zenodo, fake: FakeZenodo
) -> None:
    draft = prepared(zenodo)
    fake.depositions[draft.draft_id].files.clear()
    with pytest.raises(zr.ReleaseError, match="archive"):
        zr.publish(zenodo, draft.draft_id, citation(), tag="v0.1.0")
    assert fake.calls("POST", "publish") == []


def test_21_a_draft_for_a_different_version_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    draft = prepared(zenodo)
    with pytest.raises(zr.ReleaseError, match="0.2.0"):
        zr.publish(zenodo, draft.draft_id, citation(version="0.2.0"), tag="v0.2.0")
    assert fake.calls("POST", "publish") == []


# 22. A record that is already published is refused with a plain message.
def test_22_an_already_published_record_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    draft = prepared(zenodo)
    zr.publish(zenodo, draft.draft_id, citation(), tag="v0.1.0")
    with pytest.raises(zr.ReleaseError, match="already published"):
        zr.publish(zenodo, draft.draft_id, citation(), tag="v0.1.0")
    assert len(fake.calls("POST", "publish")) == 1

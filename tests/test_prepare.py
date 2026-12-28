"""The "prepare" step: tests 12 to 18, 19 and 23 of the approved list.

Prepare creates or extends an unpublished Zenodo draft, uploads the release's archive, and
reserves the DOI. It never publishes.
"""

from __future__ import annotations

import pytest
from conftest import ACKNOWLEDGEMENT, ARCHIVE, RELEASE_URL, citation
from fake_zenodo import FakeZenodo

import zenodo_release as zr

NAME = "example-package-v0.1.0.zip"


def run_prepare(
    z: zr.Zenodo, c: zr.Citation, *, earlier: bool = False, tag: str = "v0.1.0"
) -> zr.Prepared:
    return zr.prepare(
        z,
        c,
        tag=tag,
        archive=ARCHIVE,
        archive_name=zr.archive_name("example-org", "example-package", tag),
        acknowledgement=ACKNOWLEDGEMENT,
        release_url=RELEASE_URL,
        earlier_release_exists=earlier,
    )


# 12. No DOI in CITATION.cff and no earlier release: a new record is created.
def test_12_a_first_release_creates_a_new_record(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    run_prepare(zenodo, citation())
    assert len(fake.creates()) == 1
    assert fake.calls("POST", "newversion") == []
    (draft,) = fake.drafts()
    assert draft.metadata["title"] == "example-package"


# 13. No DOI but an earlier release: refused, since it would start a second, unrelated record.
def test_13_no_doi_after_an_earlier_release_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    with pytest.raises(zr.ReleaseError, match="concept DOI"):
        run_prepare(zenodo, citation(version="0.2.0"), earlier=True, tag="v0.2.0")
    assert fake.requests == []


# 14. A concept DOI in CITATION.cff: a new version of that record, never a new record.
def test_14_a_concept_doi_adds_a_new_version(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0")
    c = citation(version="0.2.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    run_prepare(zenodo, c, earlier=True, tag="v0.2.0")
    assert len(fake.calls("POST", f"/{first.id}/actions/newversion")) == 1
    assert fake.creates() == []  # no brand-new record
    (draft,) = fake.drafts()
    assert draft.conceptrecid == first.conceptrecid
    assert draft.metadata["version"] == "0.2.0"


# 15. A version DOI where a concept DOI belongs is refused, saying which is which.
def test_15_a_version_doi_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0")
    c = citation(version="0.2.0", doi=f"10.5072/zenodo.{first.id}")
    with pytest.raises(zr.ReleaseError, match="version DOI") as e:
        run_prepare(zenodo, c, earlier=True, tag="v0.2.0")
    assert f"zenodo.{first.conceptrecid}" in str(e.value)
    assert fake.drafts() == []


# 16. A version that is already archived is refused, so re-running a release makes no duplicate.
def test_16_an_already_archived_version_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0")
    c = citation(version="0.1.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    with pytest.raises(zr.ReleaseError, match="already archived"):
        run_prepare(zenodo, c, earlier=True)
    assert fake.drafts() == []


# 17. A new version holds only the new archive: the files Zenodo copies from the previous
#     version are removed.
def test_17_a_new_version_holds_only_the_new_archive(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0", {"example-package-v0.1.0.zip": b"old"})
    c = citation(version="0.2.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    run_prepare(zenodo, c, earlier=True, tag="v0.2.0")
    (draft,) = fake.drafts()
    assert list(draft.files.values()) == [("example-package-v0.2.0.zip", ARCHIVE)]
    assert len(first.files) == 1  # the published version is untouched


# 18. The archive is named "repository-tag.zip". Zenodo's own GitHub integration puts the owner
#     in front ("owner/repository-tag.zip"), but the sandbox answered 404 to an upload whose name
#     held a "/" (2026-12-28, the v0.1.0 run of release-tools), so the name has no "/" at all.
def test_18_the_archive_is_named_repository_and_tag_with_no_slash(
    zenodo: zr.Zenodo, fake: FakeZenodo
) -> None:
    assert zr.archive_name("example-org", "example-package", "v0.1.0") == NAME
    assert "/" not in NAME
    run_prepare(zenodo, citation())
    (draft,) = fake.drafts()
    assert list(draft.files.values()) == [(NAME, ARCHIVE)]


# 19. Prepare reserves a DOI and never publishes; it reports the reserved DOI and the draft's link.
def test_19_prepare_reserves_a_doi_and_never_publishes(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    result = run_prepare(zenodo, citation())
    (draft,) = fake.drafts()
    assert fake.calls("POST", "publish") == []
    assert result.draft_id == draft.id
    assert result.reserved_doi == f"10.5072/zenodo.{draft.id}"
    assert result.draft_url.endswith(f"/deposit/{draft.id}")


def test_19_a_new_version_also_reserves_its_doi(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0")
    c = citation(version="0.2.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    result = run_prepare(zenodo, c, earlier=True, tag="v0.2.0")
    (draft,) = fake.drafts()
    assert result.reserved_doi == f"10.5072/zenodo.{draft.id}"
    assert fake.calls("POST", "publish") == []


# 23. An unpublished draft already prepared for this record is refused, with its link, rather
#     than mixed into. Zenodo returns the existing draft instead of an error.
def test_23_an_existing_prepared_draft_is_refused(zenodo: zr.Zenodo, fake: FakeZenodo) -> None:
    first = fake.existing_release("0.1.0")
    c = citation(version="0.2.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    run_prepare(zenodo, c, earlier=True, tag="v0.2.0")
    (draft,) = fake.drafts()
    c3 = citation(version="0.3.0", doi=f"10.5072/zenodo.{first.conceptrecid}")
    with pytest.raises(zr.ReleaseError, match="unpublished draft") as e:
        run_prepare(zenodo, c3, earlier=True, tag="v0.3.0")
    assert f"/deposit/{draft.id}" in str(e.value)
    assert draft.metadata["version"] == "0.2.0"  # left as it was

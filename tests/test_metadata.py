"""Reading CITATION.cff into a Zenodo record: tests 1 to 8 of the approved list.

Nothing here talks to Zenodo, fake or real: these are the pure steps that turn the project's file
into the metadata Zenodo receives. Expected Zenodo values come from tests/reference/README.md.
"""

from __future__ import annotations

import pytest
from conftest import ACKNOWLEDGEMENT, RELEASE_URL, citation, citation_text

import zenodo_release as zr


def metadata(**changes: object) -> dict[str, object]:
    return zr.zenodo_metadata(
        citation(**changes), acknowledgement=ACKNOWLEDGEMENT, release_url=RELEASE_URL
    )


# 1. Author order is kept, each written "Family, Given".
def test_1_authors_keep_the_files_order_written_family_comma_given() -> None:
    names = [c["name"] for c in metadata()["creators"]]  # type: ignore[index]
    assert names == ["Example, Cora", "Sample, Ada", "Placeholder, Ben"]


# 2. Affiliation and ORCID appear when present and are left out when absent; the ORCID becomes
#    the bare number Zenodo's examples use, not CITATION.cff's full web address.
def test_2_affiliation_and_orcid_appear_only_when_the_author_has_them() -> None:
    cora, ada, ben = metadata()["creators"]  # type: ignore[misc]
    assert cora == {
        "name": "Example, Cora",
        "affiliation": "Example University",
        "orcid": "0000-0002-1825-0097",
    }
    assert ada == {"name": "Sample, Ada", "affiliation": "Example University"}
    assert ben == {"name": "Placeholder, Ben"}


# 3. Title, version and the record type come straight from the file.
def test_3_title_version_and_record_type() -> None:
    m = metadata()
    assert m["title"] == "example-package"
    assert m["version"] == "0.1.0"
    assert m["upload_type"] == "software"


# 4. A license reaches the record as Zenodo's own id for it.
def test_4_an_spdx_license_becomes_zenodos_id_for_it() -> None:
    assert metadata()["license"] == "apache-2.0"


# 5. An unrecognized license is refused, never left to Zenodo's default (cc-by).
@pytest.mark.parametrize("license", ["Made-Up-License-1.0", ["Apache-2.0", "MIT"]])
def test_5_an_unrecognized_license_is_refused(license: object) -> None:
    with pytest.raises(zr.CitationError, match="license"):
        metadata(license=license)


# 6. The acknowledgement arrives byte for byte: no change of case, spacing or number format.
def test_6_the_acknowledgement_arrives_unchanged() -> None:
    assert metadata()["notes"] == ACKNOWLEDGEMENT


def test_6_with_no_acknowledgement_there_are_no_notes() -> None:
    m = zr.zenodo_metadata(citation(), acknowledgement="", release_url=RELEASE_URL)
    assert "notes" not in m


# Added from Zenodo's documentation: description and notes "allow HTML", so text is escaped
# rather than read as markup.
def test_6_text_is_escaped_for_zenodos_html_fields() -> None:
    m = zr.zenodo_metadata(
        citation(abstract="Degree days & phenology <fast>"),
        acknowledgement="Award A&B",
        release_url=RELEASE_URL,
    )
    assert m["description"] == "Degree days &amp; phenology &lt;fast&gt;"
    assert m["notes"] == "Award A&amp;B"


# 7. The record links back to the GitHub release at its exact tag.
def test_7_the_record_links_back_to_the_release() -> None:
    assert metadata()["related_identifiers"] == [
        {"identifier": RELEASE_URL, "relation": "isSupplementTo"}
    ]


# 8. A file missing a required field is refused, naming the field.
@pytest.mark.parametrize("missing", ["title", "version", "license", "authors", "abstract"])
def test_8_a_missing_required_field_is_refused_and_named(missing: str) -> None:
    with pytest.raises(zr.CitationError, match=missing):
        zr.read_citation(citation_text(**{missing: None}))


def test_8_an_author_without_both_names_is_refused() -> None:
    with pytest.raises(zr.CitationError, match="author"):
        zr.read_citation(citation_text(authors=[{"family-names": "Example"}]))


def test_8_the_doi_is_read_when_present() -> None:
    assert citation().doi is None
    assert citation(doi="10.5072/zenodo.1001").doi == "10.5072/zenodo.1001"

"""The command-line entry point the action runs: tests C1 to C6 of the approved list.

The action passes everything through environment variables and two files (CITATION.cff and the
source archive). These tests give main() the same, plus the fake Zenodo as its transport, and read
what it writes where GitHub would show it: the step summary, the step outputs, and the error stream.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import ACKNOWLEDGEMENT, ARCHIVE, citation_text
from fake_zenodo import TOKEN, FakeZenodo

import zenodo_release as zr


@pytest.fixture
def files(tmp_path: Path) -> dict[str, Path]:
    paths = {
        "citation": tmp_path / "CITATION.cff",
        "archive": tmp_path / "archive.zip",
        "summary": tmp_path / "summary.md",
        "output": tmp_path / "output.txt",
    }
    paths["citation"].write_text(citation_text(), encoding="utf-8")
    paths["archive"].write_bytes(ARCHIVE)
    return paths


def environment(files: dict[str, Path], **changes: str | None) -> dict[str, str]:
    env = {
        "ZR_STEP": "prepare",
        "ZR_TARGET": "sandbox",
        "ZENODO_TOKEN": TOKEN,
        "ZR_TAG": "v0.1.0",
        "ZR_PRERELEASE": "false",
        "ZR_ACKNOWLEDGEMENT": ACKNOWLEDGEMENT,
        "ZR_DRAFT_ID": "",
        "ZR_REPOSITORY": "example-org/example-package",
        "ZR_SERVER": "https://github.com",
        "EARLIER_RELEASES": "0",
        "GITHUB_STEP_SUMMARY": str(files["summary"]),
        "GITHUB_OUTPUT": str(files["output"]),
    }
    for key, value in changes.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    return env


def run(files: dict[str, Path], fake: FakeZenodo, **changes: str | None) -> int:
    argv = ["--citation", str(files["citation"]), "--archive", str(files["archive"])]
    return zr.main(argv, environment(files, **changes), transport=fake)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


# C1. Prepare, end to end: the summary shows the reserved DOI and the draft's link, and the step's
#     outputs carry the draft number and the DOI.
def test_c1_prepare_reports_the_reserved_doi_and_the_drafts_link(
    files: dict[str, Path], fake: FakeZenodo
) -> None:
    assert run(files, fake) == 0
    (draft,) = fake.drafts()
    doi = f"10.5072/zenodo.{draft.id}"
    summary = read(files["summary"])
    assert doi in summary
    assert f"/deposit/{draft.id}" in summary
    assert f"draft-id={draft.id}\n" in read(files["output"])
    assert f"doi={doi}\n" in read(files["output"])
    assert list(draft.files.values()) == [("example-org/example-package-v0.1.0.zip", ARCHIVE)]
    assert draft.metadata["related_identifiers"] == [
        {
            "identifier": "https://github.com/example-org/example-package/tree/v0.1.0",
            "relation": "isSupplementTo",
        }
    ]


# C2. Publish, end to end: the summary shows the version DOI and the concept DOI.
def test_c2_publish_reports_both_dois(files: dict[str, Path], fake: FakeZenodo) -> None:
    assert run(files, fake) == 0
    (draft,) = fake.drafts()
    files["summary"].unlink()
    assert run(files, fake, ZR_STEP="publish", ZR_DRAFT_ID=str(draft.id)) == 0
    summary = read(files["summary"])
    assert f"10.5072/zenodo.{draft.id}" in summary
    assert f"10.5072/zenodo.{draft.conceptrecid}" in summary
    assert len(fake.calls("POST", "publish")) == 1


# C3. A pre-release: exits successfully, says it was skipped, and makes no request.
def test_c3_a_pre_release_is_skipped_without_any_request(
    files: dict[str, Path], fake: FakeZenodo
) -> None:
    assert run(files, fake, ZR_PRERELEASE="true") == 0
    assert "skipped" in read(files["summary"]).lower()
    assert fake.requests == []


# C4. Any refusal fails the run, with the script's plain message as the error.
def test_c4_a_refusal_fails_the_run_with_its_message(
    files: dict[str, Path], fake: FakeZenodo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(files, fake, ZR_TAG="v0.1.1") == 1
    err = capsys.readouterr().err
    assert "::error::" in err
    assert "does not match CITATION.cff's version" in err
    assert fake.requests == []


def test_c4_no_concept_doi_after_an_earlier_release_fails_the_run(
    files: dict[str, Path], fake: FakeZenodo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(files, fake, EARLIER_RELEASES="2") == 1
    assert "concept DOI" in capsys.readouterr().err
    assert fake.requests == []


# C5. The token never appears in anything written, even when Zenodo's error echoes it back.
class EchoingZenodo(FakeZenodo):
    def __call__(
        self, method: str, url: str, headers: dict[str, str], body: bytes | None
    ) -> tuple[int, bytes]:
        super().__call__(method, url, headers, body)
        echoed = f'{{"message": "rejected request with {headers["Authorization"]}"}}'
        return 400, echoed.encode("utf-8")


def test_c5_the_token_never_appears_in_anything_written(
    files: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(files, EchoingZenodo()) == 1
    captured = capsys.readouterr()
    for written in (captured.out, captured.err, read(files["summary"]), read(files["output"])):
        assert TOKEN not in written
    assert "rejected request" in captured.err  # the rest of Zenodo's message still shows


# C6. Missing settings fail before any request, naming what is missing.
@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"ZR_STEP": None}, "step"),
        ({"ZR_STEP": "release"}, "step"),
        ({"ZR_TARGET": ""}, "sandbox"),
        ({"ZR_STEP": "publish", "ZR_DRAFT_ID": ""}, "draft"),
    ],
)
def test_c6_missing_settings_fail_before_any_request(
    files: dict[str, Path],
    fake: FakeZenodo,
    capsys: pytest.CaptureFixture[str],
    changes: dict[str, str | None],
    named: str,
) -> None:
    assert run(files, fake, **changes) == 1
    assert named in capsys.readouterr().err
    assert fake.requests == []

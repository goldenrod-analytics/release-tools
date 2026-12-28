# CLAUDE.md

Guidance for Claude Code sessions working in this repository.

The working agreements and writing style shared by every Goldenrod repository come first. Both are
copies from `goldenrod-analytics/house-style`; change them there, not here.

@working_agreements.md
@writing_style.md

---

## What This Project Is

`release-tools` holds GitHub Actions workflows that other Goldenrod repositories call, so each one is
kept in a single copy. The first is the Zenodo archiving workflow: it reads a project's
`CITATION.cff`, prepares an unpublished Zenodo draft with a reserved DOI when a release is
published, and publishes that draft only when a person starts the second step.

It is public because the projects that call it are public, and GitHub shares a workflow stored in a
private repository only with other private repositories.

**Status: under construction.**

### The documents, and what each owns

| Document | Owns | Update when |
| --- | --- | --- |
| `README.md` | what the repository offers and how a project calls it | a workflow is added, or how it is called changes |
| `CLAUDE.md` | how code gets written here | a boundary or a convention changes |

---

## Hard Boundaries

These add to the shared boundaries in `working_agreements.md`.

### Nothing here names a project's people, client or funder

Workflows read everything project-specific (authors, affiliations, award text) from the calling
project's own files at run time. Nothing in this repository names a real author, client,
institution or award: not code, not tests, not examples. Tests use made-up people and made-up award
lines.

### Tests never contact a real Zenodo

Tests run against a fake Zenodo that records each request and answers the way Zenodo's API
documentation says it answers. Where a test expects a value Zenodo defines, such as a license code,
the value comes from Zenodo's documentation, with a note beside it recording where. The sandbox,
`sandbox.zenodo.org`, is for checks run by hand, never for the automated tests, and production
Zenodo is never contacted by anything but a real release.

### No publish without a person

The workflow never publishes a Zenodo record on its own. Preparing a draft and publishing it are
separate runs, and publishing needs approval from a person. A Zenodo record cannot be deleted once
published, and its DOI is permanent.

### The Zenodo token comes from the caller, and is never written down

The token lives in GitHub's encrypted settings and reaches the shared workflow as a secret passed
by the calling project. It is never printed, logged, or written to a file. An empty token is refused
with a plain message, because GitHub turns a secret that fails to arrive into an empty string with
no error.

---

## Conventions

- **Python 3.12 or later, standard library first.** `PyYAML` is the one runtime dependency, because
  the standard library cannot read `CITATION.cff`. Talking to Zenodo uses `urllib`.
- **Type hints throughout.**

---

## Releasing this repository

Projects pin an exact version tag, such as `@v1.0.0`, and Dependabot proposes updates. So:

- **Tag every release with a full version** (`v1.0.0`, `v1.1.0`), and never move or delete a tag
  once pushed. A moved tag changes what a project runs without any change in that project.
- **A change that alters what a workflow does to a Zenodo record is at least a minor version.**

---

## Git

The shared Git practice is in `working_agreements.md`.

### Repository settings, for reference

- **`main` is protected by a ruleset named `protect main`**: no direct pushes and no force pushes
  or deletion of `main`, for everyone, admins included; a pull request is required; approvals are
  not.
- **No required status checks yet**, because there is no CI. Add them to the ruleset when it exists.

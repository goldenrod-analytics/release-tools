# Where the tests' reference values come from

The tests run against a fake Zenodo (`tests/fake_zenodo.py`). Every value it answers with, and
every value a test expects that Zenodo or the Citation File Format defines, comes from the sources
below, not from running this repository's code. Read on 2026-12-28.

## Citation File Format 1.2.0

Source: the schema guide,
<https://raw.githubusercontent.com/citation-file-format/citation-file-format/main/schema-guide.md>.

- **No key for funding.** The guide's index of valid keys lists 21: `abstract`, `authors`,
  `cff-version`, `commit`, `contact`, `date-released`, `doi`, `identifiers`, `keywords`, `license`,
  `license-url`, `message`, `preferred-citation`, `references`, `repository`, `repository-artifact`,
  `repository-code`, `title`, `type`, `url`, `version`. None is for funding, grants or
  acknowledgements, so the award line comes from the calling workflow, not from `CITATION.cff`.
- **Required keys:** `authors`, `cff-version`, `message`, `title`.
- **A person** has `given-names`, `family-names`, `affiliation` and `orcid`, all optional in the
  schema.
- **`orcid` is the full URL**, matching `https://orcid\.org/[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]{1}`,
  for example `https://orcid.org/1234-5678-9101-1121`.
- **`doi` is the bare DOI**, "i.e., `10.5281/zenodo.1003150`, not the resolver URL". The guide's
  example puts the concept DOI at the top level and version DOIs under `identifiers`.
- **`license` is an SPDX identifier**, such as `Apache-2.0`; a list is allowed.
- **`abstract`** is "A description of the software or dataset."

## Zenodo's REST API

Source: <https://developers.zenodo.org/>, the legacy deposit API.

- **Creators:** "Name of creator in the format _Family name, Given names_", with optional
  `affiliation` and `orcid`. Every ORCID in the examples is bare, for example `0000-0002-1694-233X`.
- **`description` and `notes`** are each a "string (allows HTML)". `description` is required.
- **`upload_type`** for software is `software`. **`version`** is "Version of the resource".
- **`related_identifiers`** take `identifier` and `relation`; `isSupplementTo` is a listed relation.
  Records made by Zenodo's own GitHub integration link back with `isSupplementTo` and the GitHub tree
  URL at the release tag, for example `https://github.com/xarray-contrib/cf-xarray/tree/v0.11.3`
  (seen in Zenodo's public record API on 2026-12-17).
- **`prereserve_doi`:** "Set to `true`, to reserve a Digital Object Identifier (DOI)." The quickstart
  response shows `"prereserve_doi": {"doi": "10.5072/zenodo.542201", "recid": 542201}`, a sandbox
  DOI (prefix `10.5072`), alongside `"conceptrecid": "542200"` and `"id": 542201`.
- **Requests and their statuses:**
  - create a deposition: `POST /api/deposit/depositions`, 201
  - upload a file: `PUT` to the deposition's `links.bucket` followed by `/` and the file name (status
    not stated)
  - list a draft's files: `GET /api/deposit/depositions/:id/files`, 200
  - delete a draft's file: `DELETE /api/deposit/depositions/:id/files/:file_id`, 204
  - new version: `POST /api/deposit/depositions/:id/actions/newversion`, 201; the new draft is at
    `links.latest_draft`
  - publish: `POST /api/deposit/depositions/:id/actions/publish`, 202
- **One draft at a time:** "Only one unpublished new version deposit can be available at any
  moment", and calling new version again while it exists "will have no effect". No error is
  documented, so the script checks the draft it gets back.

## Zenodo's license list

Source: <https://zenodo.org/api/vocabularies/licenses/apache-2.0>.

- **Apache 2.0's id is `apache-2.0`** (title "Apache License 2.0", scheme `spdx`). Zenodo's
  documentation shows `"license": "Apache-2.0"` in one example; the list's own id is lower case, and
  that is what the script sends. Which case the deposit API accepts is on the sandbox checklist.

## Not documented: assumed by the fake, checked on the sandbox

Checked on the sandbox on 2026-12-28, through the `v0.1.1` release of `release-tools`: creating
a draft with a reserved DOI, uploading an archive, publishing, and the two below marked
**confirmed**. **Not yet checked: adding a new version to an existing record,** including
reserving its DOI and removing the files Zenodo copies from the previous version. Deliberately
left until a project's `0.2.0` needs it.

- **Looking up a DOI's record: confirmed.** The sandbox redirects a concept's record number to its
  latest version (`/api/records/671063` to `/api/records/671064`). The fake answers `GET /api/records/:recid` for a concept's record
  number with that concept's latest published version, and for a version's record number with that
  version. Real Zenodo's behaviour here is not in the documentation above.
- **The DOIs a publish returns: confirmed.** The publish response carries `doi` and `conceptdoi`.
- **A file name containing `/`: settled, it doesn't work.** Zenodo's own integration names archives
  `owner/repo-v0.1.0.zip`. On 2026-12-28 the sandbox answered 404 to an upload named that way, with
  the `/` percent-encoded (the `v0.1.0` run of `release-tools`). Archives are now named
  `repo-v0.1.0.zip`, with no `/`.
- **On the sandbox, a draft's reserved DOI shows the wrong prefix.** For the `v0.1.1` run of
  `release-tools` on 2026-12-28, the draft's `prereserve_doi` said `10.5281/zenodo.671064`, but
  the DOI registered on publishing was `10.5072/zenodo.671064`: the sandbox's test prefix, the
  one Zenodo's documentation shows. The number was right; only the prefix differed. On
  production both should be `10.5281`, not yet confirmed. So before giving anyone a reserved
  DOI, check it starts `10.5281/zenodo.` and its number matches the draft. The script accepts
  either prefix in `CITATION.cff`.
- **The status of a bucket upload:** the fake answers 201, and the script accepts 200 or 201.

# release-tools

Shared GitHub Actions for Goldenrod Analytics projects. Each project calls an action here instead
of keeping its own copy, so a fix is made once and reaches every project as a pull request of its
own.

**Status: ready to use, from `v1.0.0`.** The Zenodo action has archived a release on the Zenodo
sandbox from start to finish. Adding a new version to an existing record is not yet tested on
the sandbox; that happens before a project's first `0.2.0` (`tests/reference/README.md`).

## What it offers

**Archiving releases on Zenodo** (`zenodo/`). When a project publishes a GitHub release, the action reads the
project's `CITATION.cff` and archives the release on [Zenodo](https://zenodo.org), so each version
gets a citable DOI and all versions share one concept DOI. It works in two steps, so nothing becomes
public until a person chooses:

1. **Prepare**, started by publishing a release: creates an unpublished Zenodo draft, uploads the
   release's source archive, and reserves the version's DOI.
2. **Publish**, started by hand from the project's Actions page, after approval: publishes the draft.

## How a project uses it

A project adds one workflow file with two jobs. Each uses a pinned version of the action; the
publish job also names the project's `zenodo` environment, whose required reviewers must approve
before anything is published:

```yaml
on:
  release: {types: [published]}
  workflow_dispatch:
    inputs: {draft_id: {required: true}, tag: {required: true}}
jobs:
  prepare:
    if: github.event_name == 'release'
    runs-on: ubuntu-latest
    steps:
      - uses: goldenrod-analytics/release-tools/zenodo@v1.0.0
        with:
          step: prepare
          target: sandbox            # or production
          token: ${{ secrets.ZENODO_SANDBOX_TOKEN }}
          tag: ${{ github.event.release.tag_name }}
          prerelease: ${{ github.event.release.prerelease }}
          acknowledgement: "Funded by ..."
  publish:
    if: github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    environment: zenodo              # the approval gate: keep this line
    steps:
      - uses: goldenrod-analytics/release-tools/zenodo@v1.0.0
        with:
          step: publish
          target: sandbox
          token: ${{ secrets.ZENODO_SANDBOX_TOKEN }}
          tag: ${{ inputs.tag }}
          draft-id: ${{ inputs.draft_id }}
```

Pinning an exact version means nothing changes in a project until it chooses to. Dependabot, set
up in each project, opens a pull request there when a new version of this repository is tagged.

## License

Apache-2.0. See `LICENSE`.

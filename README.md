# release-tools

Shared GitHub Actions workflows for Goldenrod Analytics projects. Each project calls a workflow
here instead of keeping its own copy, so a fix is made once and reaches every project as a pull
request of its own.

**Status: under construction.** Nothing here is ready to use yet.

## What is planned

**Archiving releases on Zenodo.** When a project publishes a GitHub release, the workflow reads the
project's `CITATION.cff` and archives the release on [Zenodo](https://zenodo.org), so each version
gets a citable DOI and all versions share one concept DOI. It works in two steps, so nothing becomes
public until a person chooses:

1. **Prepare**, started by publishing a release: creates an unpublished Zenodo draft, uploads the
   release's source archive, and reserves the version's DOI.
2. **Publish**, started by hand from the project's Actions page, after approval: publishes the draft.

## How a project will use it

A project adds one short workflow file that names a pinned version of the shared workflow, for
example:

```yaml
jobs:
  zenodo:
    uses: goldenrod-analytics/release-tools/.github/workflows/zenodo.yml@v1.0.0
```

Pinning an exact version means nothing changes in a project until it chooses to. Dependabot, set
up in each project, opens a pull request there when a new version of this repository is tagged.

## License

Apache-2.0. See `LICENSE`.

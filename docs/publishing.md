# Craft family package publishing preparation

This draft contains a manual-only `.github/workflows/release.yml`, adapted from
the existing FilmCraft release admission and distribution checks. It does not
register a project, create a publisher or GitHub environment, grant credentials,
make this private repository public, or upload a package. No push, tag or release
event triggers it. `publish` defaults to `false`.

## Exact prospective identity

| Field | Value |
|---|---|
| Target | Official PyPI; no TestPyPI override |
| Project | `dcc-mcp-craft` |
| GitHub owner | `dcc-mcp` |
| Repository | `dcc-mcp-craft` |
| Workflow filename | `release.yml` |
| GitHub environment | `pypi` |

One real distribution contains the DeckCraft and EffectCraft adapter entry
points and both packaged Skills. It does not allocate separate empty PyPI names
for these products or the remaining portfolio. These source fields do not prove
name availability, account ownership, a matching publisher or an active project.
The current account's project and pending-publisher lists must be checked for
duplicates through the authorized DCC-CUA route before any Add. A public404
lookup alone cannot establish availability or ownership.

The current package version is **`0.1.0.dev0`**. This preparation does not choose
a stable version or create a tag. The gate intentionally accepts only an already
reviewed stable `vMAJOR.MINOR.PATCH` tag whose version matches the tagged
`pyproject.toml`; this development snapshot cannot be uploaded through that gate.
The earlier exact native qualification of DeckCraft0.11.1 and EffectCraft0.16.0
is separate from publication approval and must not be misattributed to another
source commit or distribution.

## Source, CI and artifact gates

The manual operator supplies the existing tag, full lowercase approved commit
SHA and successful main-push CI run for that exact commit. Admission checks the
canonical repository, workflow path, main branch, completed successful run
attempt and all seven reviewed jobs: four Python/platform/minimum-Core unit
lanes, package checks and both genuine native workflows. Missing, skipped,
duplicated, truncated or unsuccessful jobs fail admission. The tag must resolve
to the approved SHA, be an ancestor of `origin/main`, and match project metadata.

The build job has read-only permissions and no OIDC access. Its existing
ephemeral GitHub token is provided only to the read-only admission step, not to
the candidate build backend. Checkouts do not persist credentials. Candidate
wheel and sdist are built and checked independently of the automation checkout.
The inspector verifies name/version/Python/license, both product Skills, the two
adapter entry points and the family CLI, and rejects local evidence, runtimes,
vendor payloads, native binaries, links and nonportable paths.

A new isolated base-wheel environment runs installed metadata, entry-point,
Skill and CLI smoke checks without a host or listener. This is package testing;
it does not install an editor, change a shared Runtime, or rerun a GUI workflow.
Distributions plus their SHA-256 manifest become one immutable current-run
artifact. The publish job receives only that same run's artifact, verifies exact
names, sizes, digests, version and source again, and executes no source checkout
or build backend. Only that job requests `id-token: write`, and the pinned
official PyPA action uploads those verified files without silently skipping
existing distributions.

## Remaining approval and setup

Public PyPI uploads expose distribution source even if GitHub remains private.
**No public-source distribution or continuing publisher authorization has been
approved by this draft.** The exact publication/visibility scope and the new
publisher action require separate user review. Existing authentication or a
general request to integrate the family does not authorize new credentials or
all future namespaces.

Before any `publish=true` dispatch, the canonical `pypi` GitHub environment must
already exist with a nonempty required-reviewer rule. Admission only reads that
policy and fails before scheduling the publish job when it is absent or
unprotected. It does not create an environment or alter policy. The human
environment reviewer must review the specific public upload and its source
visibility; administrators can change policy later, so these checks are not an
atomic lock against trusted administrators.

`publish=false` builds reviewable artifacts only. Real publication additionally
requires a stable reviewed source/version/tag, matching main CI, the authorized
exact publisher, existing protected environment, and approval for that upload.
The workflow creates no tag, GitHub release or release PR. No password/API token
is generated or used, and nothing here authorizes a PyPI Add or upload now.

Adapter code is MIT and ships no vendor runtime or fonts. Each audited product
release's own code licenses, NOTICE, fonts, marks, media and codecs retain their
separate terms; application source licensing is not a whole-bundle
redistribution guarantee.

References: [PyPI trusted publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
and the [official packaging workflow guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/).

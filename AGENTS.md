# Craft native adapter family

This unpublished private candidate contains real DeckCraft and EffectCraft
adapters, not a product-name reservation or a new Python runtime framework.
Reuse released DCC-MCP Core for standalone identity, HTTP/MCP, readiness,
Skills, resources and asset revision storage. Reuse the official Python MCP
SDK for the owned native stdio session. Shared transport lives in `common/`;
product-specific identities, launch flags and reviewed operations live in
their product modules.

No native desktop attachment, browser control, external account, publisher,
credentials, tag, release or merge is part of this candidate. Never use an
upstream auto-attach fallback or copy one product's CLI flags to another.
Launcher manifests are bounded read-only location hints; upstream retains
installation and update ownership. Runtime profiles reuse the existing shared
DCC-MCP Runtime; do not install interpreters or change a running runtime here.

Discover schemas from the actual installed MCP server. The reviewed operation
subsets are policy, not frozen copies of entire upstream catalogs. Use live
schemas for argument validation without external reference retrieval. Keep
native errors, EOF, timeouts and unknown write outcomes explicit; never replay
an edit or automatically create a replacement session.

Only task-owned fresh private directories may hold native files. Input staging
and create-new output publication retain POSIX descriptor-relative no-follow
support and bounded regular-file checks. Windows native mutations fail closed.
Do not weaken these guards for a platform test. Official automation roots do
not provide an OS security sandbox against other processes changing files.

Cross-tool examples use Core `FileAssetSyncStore` and path-free revision
manifests. Source roots and consumer destinations are operator configuration;
agent-facing inputs remain relative logical names. Do not create a second
asset transport, runtime manager or gateway lifecycle implementation.

Tests use real stdio fake children and the installed Core without vendor or GUI.
Native qualification is a separate opt-in Linux CI job with independently
audited release licenses, exact source and binary provenance, saved/reopened
projects and independently checked exported artifacts. Source inspection and
unit tests never imply native, GUI, color-managed or all-format coverage.

Adapter code is MIT. Each upstream release's root code licenses and NOTICE
remain separate; do not infer current-main licensing applies to older releases,
or that all assets, fonts, brands, codecs and services are freely redistributable.
Do not commit vendor runtimes, credentials or machine-private evidence.

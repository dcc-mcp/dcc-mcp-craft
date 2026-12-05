# DCC-MCP Craft native adapter candidates

This unpublished Python package contains DeckCraft and EffectCraft adapters.
It reuses DCC-MCP Core for standalone service identity, MCP/HTTP, readiness,
Skills and cross-tool asset revisions. One small shared official MCP SDK
client owns each product's native stdio session. The official engines retain
rendering, editing and native format ownership; no application features or
Python runtime manager are rewritten here.

PhotoCraft, FilmCraft, PdfCraft and VectorCraft already have separate adapters.
This package adds the next product profiles without creating empty packages
for the rest of the portfolio. It is not a claim of complete ArtCraft family,
desktop GUI, every native tool/format or production color-management support.

## Install and enable the official CLI

`dccmcp` is the standard installation and enablement path for shell-capable
agents. The installer also provides `dcc-mcp-cli` as a compatibility alias.
Review the installer before running it. On Linux or macOS:

```bash
curl -fL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.sh -o install-cli.sh
cat install-cli.sh
sh ./install-cli.sh
```

On Windows PowerShell:

```powershell
Invoke-WebRequest https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.ps1 -OutFile .\install-cli.ps1
Get-Content -Raw .\install-cli.ps1
& .\install-cli.ps1
```

Keep the CLI current with `dccmcp update check` and `dccmcp update apply`.
Use the CLI to discover hosts and tools, review the returned JSON plan, then
execute an approved installation:

```bash
dccmcp dcc-types
dccmcp list
dccmcp search --query "deckcraft native presentation" --dcc-type deckcraft
dccmcp describe <tool-slug>
dccmcp install --dcc-type deckcraft --json
dccmcp install --dcc-type deckcraft --execute --json
```

This adapter needs `dcc-mcp-core` 0.22.2 or newer and the approved shared
DCC-MCP Runtime for Python dependencies. Core keeps its existing Python 3.7
compatibility declaration; this bounded candidate itself uses Python 3.10 or
newer because the audited native qualification code needs that language level.
See the
[adapter install runbook](https://dcc-mcp.github.io/dcc-mcp-core/guide/adapter-install-sop)
for verification, upgrade and removal steps.

## Runtime and installation

Python 3.10+ is required by the official MCP SDK. Reuse an already approved
shared DCC-MCP Runtime profile. Add the reviewed wheel to that profile through
its existing owner; do not install an interpreter per product or update a
running shared runtime. Development uses a task-private environment:

```sh
python -m pip install -e '.[dev]'
dcc-mcp-craft info
dcc-mcp-craft --product deckcraft doctor --cli /absolute/path/deckcraft-cli
dcc-mcp-craft --product effectcraft doctor --cli /absolute/path/effectcraft-cli
```

Doctor is a filesystem-only lookup. An executable or Launcher location hint
does not establish provenance, a native connection or a desktop binding.
An invalid explicit configuration must fail rather than fall back. Upstream
Launcher retains installation/update ownership.

Create an existing dedicated task-owned output directory, then start one
product service:

```sh
dcc-mcp-craft --product deckcraft serve --cli /absolute/path/deckcraft-cli --workspace /work/deck-output
dcc-mcp-craft --product effectcraft serve --cli /absolute/path/effectcraft-cli --workspace /work/effect-output
```

Each is a separate Core instance with `instance_type=standalone` and no GUI
PID. Native initialization and live schema discovery must complete before
ready is advertised. Tool discovery is broader than each product's reviewed
execution subset. Calls, constraints and native qualification evidence are
documented in the product guides under `docs/`.

## Boundaries and qualification

Only explicit headless product launch contracts are used. There is no desktop
attach/fallback, generic script execution, remote endpoint or plugin loader.
Each session owns a new private native directory. Staged inputs and create-new
published outputs are bounded regular files; publication uses POSIX
descriptor-relative no-follow operations and never overwrites existing files.
Native writes fail closed on Windows. Official automation roots remain file
access restrictions, not an OS sandbox against another process changing files.

Native errors are completed errors; timeouts, EOF or uncertain publication
revoke session reuse. Edits are not replayed. Core `FileAssetSyncStore`
provides path-free revision manifests for the examples' asset handoffs;
consumer imports and color/unit choices remain product-owned operations.

Unit tests use real stdio fake children and actual Core HTTP/Skill routing.
They require no vendor installation, GUI, credential or paid service. Actual
native qualification is a separately named Linux CI job with audited release
licenses, pinned official archives/CLIs, save/reopen/export and independent
container, geometry, pixel and asset-revision readback. A passing unit test is
not evidence that a native or GUI workflow ran.

The package is a development candidate (`0.1.0.dev0`). This task does not
register a PyPI name/publisher, configure credentials, upload a package, create
a release tag or merge this implementation. Public release of a private draft
and any continuing publisher authorization retain their review boundaries.

## Licensing

Adapter code and the original test geometry are MIT. Each qualified upstream
release has its own separately audited license and NOTICE. Fonts, codecs,
third-party assets, marks and service terms retain their own conditions.
Current-main licenses must not be inferred for older releases. Vendor
executables, Python runtimes, fonts and third-party media are not bundled in
this wheel.

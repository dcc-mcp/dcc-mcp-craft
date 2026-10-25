# DeckCraft presentation adapter

The `dcc-mcp-craft` distribution contains the DeckCraft service alongside the
other qualified Craft product profiles. DeckCraft keeps its official Rust
engine and stdio MCP implementation. The adapter uses the family's shared
official Python MCP SDK session, filesystem workspace and CLI discovery code,
then adds DeckCraft's reviewed tools and DCC-MCP Core lifecycle/Skills.

## Audited upstream contract

The candidate targets the actual published `v0.11.1` source at
[`9ec39267931c0163dd5648c879043edcb9603cb8`](https://github.com/storytold/deckcraft/tree/9ec39267931c0163dd5648c879043edcb9603cb8).
Runtime compatibility uses the installed peer's real MCP identity and live
schemas. There is no exact-version runtime rejection.

The launch recipe is:

```sh
deckcraft-cli mcp --automation-read-root <private-session-dir> --automation-write-root <private-session-dir>
```

DeckCraft uses its own headless engine by default. These flags are each supplied
once and reject `--connect`; this adapter never supplies a desktop port, sample
deck, remote endpoint or GUI fallback. This is a separate launch contract from
VectorCraft's `--headless` flag. The official roots restrict command file paths
and have a documented check/open race; they are not an OS security sandbox.

An invalid explicit CLI or `DECKCRAFT_CLI` fails before another executable is
selected. Filesystem discovery can also read PATH and a bounded official
Launcher `apps.deckcraft.path` hint. A location hint never proves a native
handshake, executable provenance, installation or GUI attachment. The official
Launcher retains install/update ownership.

## Runtime and Core service

DeckCraft has no embedded Python. Install the actual family wheel into an
existing approved DCC-MCP Runtime profile; do not add an interpreter or manager
per product. Development uses an isolated environment with the published Core
`>=0.20.44,<0.21` and official Python MCP SDK. No running shared runtime needs to
be changed to inspect or test this source candidate.

```python
from dcc_mcp_craft.deckcraft import DeckCraftMcpServer

server = DeckCraftMcpServer(
    cli="/absolute/path/deckcraft-cli",
    workspace="/work/deck-output",  # existing dedicated task-owned directory
    input_paths={"vectorcraft.png": "/work/input/verified-vectorcraft.png"},
)
try:
    handle = server.start(install_atexit_hook=False)
    print(handle.mcp_url())
    # Use Core MCP load_skill('deckcraft-core'), discover and call typed tools.
finally:
    server.stop()
```

The service identifies as `dcc-mcp-deckcraft`, `instance_type=standalone`, with
no bound GUI PID. Its primary service port is OS-selected by default; the
optional secondary gateway listener is disabled. The native MCP initialization
and actual schema discovery must complete before Core advertises readiness.

Core `load_skill` with `skill_name: deckcraft-core` exposes:

| Tool | Purpose |
|---|---|
| `deckcraft_core__native_tools` | Read the live catalog and each tool's execution eligibility |
| `deckcraft_core__native_describe` | Read one installed schema |
| `deckcraft_core__native_call` | Call a reviewed operation with `{name, arguments}` |

The reviewed subset creates a presentation, adds original blank/title slides,
text/shapes and staged PNG media, inspects it, saves native/PPTX, opens a staged
native/PPTX and exports one PNG or PDF slide. Discovery of another native tool
does not enable its execution. Generic commands, app calls, inline base64 media,
arbitrary native paths and multi-file image exports are not included.

## Save, reopen and publication

Native paths are simple logical basenames, such as `authored.deckcraft`,
`authored.pptx`, `slide.png` and `slide.pdf`. The adapter rewrites them into its
fresh private session directory. Save and export publish a new regular file to
the operator-owned output directory and return path, size and SHA-256. They do
not overwrite earlier output. Staging/publishing use POSIX descriptor-relative
no-follow access; unsupported platforms reject native mutations before edits.
The Windows doctor and schema path remains separate from output qualification.

The official native `.deckcraft` is a ZIP container with its mimetype,
`presentation.json` and original media objects. It is not a flat JSON file.
PPTX is a separate OOXML ZIP contract. A genuine reopen test closes the first
owned process and starts a new native session with an explicitly staged saved
file. Native errors are recorded as completed errors; a timeout, EOF or failed
publication after a write leaves an unknown outcome and revokes reuse. The
adapter never automatically restarts or replays the edit.

Staged presentations pass a bounded, self-contained input admission before the
native open call: at most1024 ZIP members,16MiB per inflated member,64MiB total,
and32 slides no larger than4096points per dimension. Duplicate paths, links,
encrypted parts, external media/relationships, macros and active application
content are rejected. The candidate admits UTF-8 XML without document types or
entities. Both directly inserted and package-embedded PNG media use the same
RGB8/RGBA8, noninterlaced, at-most2000-pixel dimension admission with CRC checks;
animated PNG and compressed ICC payloads need a separate reviewed contract.
These bounds reduce the reviewed workflow before the general upstream importer
and do not rewrite the original document or image bytes.

## Interoperability acceptance sample

`scripts/deckcraft_native_acceptance.py` is an opt-in Linux qualification case.
The intended flow reuses the exact already-qualified VectorCraft RGB PNG,
publishes/materializes it with Core's `FileAssetSyncStore`, and stages that
revision into a new DeckCraft session. It creates original title/shape content,
saves native and PPTX, reopens both in new sessions and exports single-slide
PNG/PDF. Independent ZIP/JSON/OOXML checks inspect text, dimensions and embedded
media hashes; Pillow checks authored image/color regions; a PDF reader checks
page geometry and text. If configured, the existing PdfCraft adapter consumes
the actual exported PDF through another genuine Core MCP service.

The source PNG is original test geometry, 320x200 RGB8, carrying an sRGB intent0
chunk and approximately72 dpi metadata. Its original producer is not rerun.
The sample is an interoperability acceptance fixture, not a final promotional
deck or film. It does not establish complete PowerPoint binary compatibility,
GUI editor state, identical typography, engineering scale or ICC/OCIO/scene-linear
equivalence. Native qualification is claimed only from an actual successful
runtime report; source inspection and synthetic protocol tests do not establish it.

## Licenses

The adapter and original example geometry are MIT. Upstream source at this tag
is separately `MIT OR Apache-2.0`; its [NOTICE](https://github.com/storytold/deckcraft/blob/9ec39267931c0163dd5648c879043edcb9603cb8/NOTICE)
includes separately governed fonts, icons and dependencies, including OFL fonts
and the documented compact ICC asset. The adapter does not bundle the vendor
executable, fonts or a third-party office installation. Whole-bundle free
redistribution, ownership of marks and permission for external services are not
inferred from the root code license. No PyPI publisher or upload is created by
this product profile.

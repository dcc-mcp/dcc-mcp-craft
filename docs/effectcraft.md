# EffectCraft native adapter candidate

The family package reuses Core standalone lifecycle, HTTP/MCP, readiness and
Skills, the official Python MCP SDK, and one shared `common/` host client and
POSIX file-publication implementation. EffectCraft keeps its upstream engine,
rendering, native project format and complete dynamic tool schema catalog.
No editor, vendor runtime or separate Python interpreter is bundled.

The audited official release is
[`v0.16.0`, `9581b53c3f8945683252af0eb5fac79e0e43aed4`](https://github.com/storytold/effectcraft/tree/9581b53c3f8945683252af0eb5fac79e0e43aed4).
Its CLI uses `mcp --empty --automation-read-root <private-dir>
--automation-write-root <private-dir>`. `mcp` is headless by default; there is
no sibling VectorCraft `--headless` flag. This candidate never supplies
`--bridge`, `--autosave` or `--gpu`, binds a desktop PID or changes an existing
application/runtime. Native MCP must initialize as `effectcraft` before Core
advertises readiness. CLI location/Launcher hints alone are not readiness or
executable provenance.

```sh
dcc-mcp-craft --product effectcraft doctor --cli /absolute/path/effectcraft-cli
dcc-mcp-craft --product effectcraft serve --cli /absolute/path/effectcraft-cli --workspace /work/owned-output
```

Create the output directory explicitly. Use the existing approved DCC-MCP
Runtime profile for this external Python package; do not install a runtime per
product or update a running shared Runtime. Through Core load `effectcraft-core`.
Its three typed actions are `native_tools`, `native_describe` and `native_call`.
For example:

```json
{"name":"command_run","arguments":{"id":"comp.new","params":{"name":"InteropAlpha","width":320,"height":200,"frameRate":30,"duration":1}}}
```

The execution subset is deliberately bounded: original composition/solid
creation, static transform opacity, project/comp inspection, native `.ecproj`
save/reopen and bounded PNG frame rendering. `render_frame` requires a new
logical `.png` basename, `max_side` from 4 through 1024 and metadata-only replies
(`inline:false`). The full installed catalog remains discoverable; that does
not authorize arbitrary commands, scripts, expressions, plug-ins, file import,
render queues, UI or the other export formats.

Each save/render publishes a new regular file with bytes/SHA-256 receipt.
Paths are simple logical basenames rewritten to a fresh private native
directory. Publication/input staging requires POSIX descriptor-relative
no-follow create-new support; Windows writes fail before native mutation.
An incomplete response or uncertain publication revokes session reuse, and
edits are never replayed. The official root restrictions are command-path
checks, not an OS sandbox against other processes changing files.

To reopen a self-contained generated project in a new service:

```python
from dcc_mcp_craft.effectcraft import EffectCraftMcpServer

server = EffectCraftMcpServer(
    cli="/absolute/path/effectcraft-cli",
    workspace="/work/fresh-output",
    input_paths={"original.ecproj": "/work/owned-output/original.ecproj"},
)
handle = server.start(install_atexit_hook=False)
# Call open_project with path "original.ecproj" through the loaded Skill.
server.stop()
```

Staged inputs are restricted to this candidate's static-solid profile:
bounded JSON, composition/solid/folder items, solid-only layers and bounded
geometry. Footage/model references, proxies, expressions (`expr`), effect
groups, file-backed parameter controls, keyframes, render queues and absolute
references are refused before native open. This is not a general `.ecproj`
compatibility claim. Exact native schemas still validate every admitted call.

## Executable interoperability case

`scripts/effectcraft_native_acceptance.py` runs genuine Core HTTP/MCP actions
against the hash-qualified official CLI. It creates a 320×200, 30fps, 1s comp,
adds a centered 96×64 original red solid (`#ff0000`), sets opacity 50%, renders
frame 0 as transparent PNG, saves `.ecproj`, closes, and reopens that project
in a new Core/native service. The fixed oracle is declared before vendor
execution: straight RGBA center `(255,0,0,128)` within one quantization unit,
outside-solid alpha 0, exact geometry/time and identical decoded RGBA after
reopen. It is an interoperability acceptance sample, not a finished promotion.

The entire pixel grid is checked against the authored solid bounds
`[112,68,208,132]`: every definite interior pixel must be straight red with
half alpha; every pixel beyond a predeclared one-pixel antialias boundary band
must have alpha zero. The boundary band is also inspected, with bounded RGB,
alpha and total-coverage checks; it is not excluded. Total alpha must match
the 96×64 solid within one 8-bit quantization unit for each possible support
pixel. Native project JSON independently confirms the exact 96×64 source
dimensions. Single-pixel, wrong-extent and off-sample-alpha regressions guard
against accepting a few correct sample points as whole-image geometry proof.

The native calls, their returned payloads and attempted calls are stored in the
report before semantic assertions. A failed Core/native response and partial
phase stay visible; cleanup errors are separate and cannot replace the primary
failure. Qualification checks the audited repository/tag/source and CLI digest
before initialization. This fixed-release case pin does not impose an exact
application-version guard on the reusable runtime adapter.

The produced PNG is published through released Core `FileAssetSyncStore`,
using optimistic head 0→revision 1, a path-free `AssetSyncRevision` manifest and
digest, then materialized into an operator-owned consumer input root. PdfCraft
actually imports those bytes, saves PDF, closes, reopens in a fresh native
batch and renders it. Independent pypdf checks require exact source RGB and
alpha soft-mask planes; white preview MAE must stay ≤2. A separate Poppler
reference renders at 288dpi and samples every fixed 4×cell center without
filtering or edge exclusion; raw reference/hash/version/sampling receipts stay
in the report. This uses the already reviewed PDF reference contract.

Unit tests use a real stdio fixture plus real Core routing without vendor/GUI.
Native acceptance is separate: unit/source checks do not establish that the
actual official engine ran. No H264, GUI, ICC/OCIO/scene-linear conversion,
After Effects binary compatibility or complete 19-PNG contract is claimed.

Adapter/example code and the original solid scene use MIT. The audited
upstream release's root code is separately MIT OR Apache-2.0; NOTICE, fonts,
third-party assets, codec and mark terms remain separate. No publisher,
credential, package upload, release or public-visibility change is performed
by this candidate.

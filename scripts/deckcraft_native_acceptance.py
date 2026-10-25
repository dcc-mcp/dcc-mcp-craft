"""Opt-in Core AssetSync -> Core MCP -> native DeckCraft native/PPTX round trips.

This is an interoperability acceptance example with original content, not a
finished promotional deck, GUI proof or blanket PowerPoint/color compatibility.
Only the CI/operator supplies an audited official CLI; this script downloads none.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

from deckcraft_case_client import McpClient
from deckcraft_case_oracles import SOURCE_SHA256, TITLE, inspect_native, inspect_pdf, inspect_png, inspect_pptx, require

SOURCE_COMMIT = "9ec39267931c0163dd5648c879043edcb9603cb8"
SOURCE_TAG = "v0.11.1"
ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(report, condition, label):
    report["checks"].append({"name": label, "ok": bool(condition)})
    require(condition, label)


def detail(value):
    return value["result"] if isinstance(value, dict) and "result" in value else value


def exception_receipt(exc):
    receipt = {"type": type(exc).__name__, "message": str(exc)[:1500]}
    if exc.args and isinstance(exc.args[0], dict):
        receipt["mcp_response"] = exc.args[0]
    return receipt


def native_json(result):
    native = result["native"]
    require(not native.get("isError"), "native returned a tool error")
    texts = [item["text"] for item in native.get("content", []) if item.get("type") == "text"]
    require(len(texts) == 1, "native case requires one JSON text result")
    return json.loads(texts[0])


def validate_runtime_provenance(provenance, cli_sha256):
    """Bind this fixed-release qualification to its audited runtime receipt."""
    require(isinstance(provenance, dict), "runtime provenance object required")
    require(provenance.get("repository") == "storytold/deckcraft", "runtime repository differs from this case")
    require(provenance.get("tag") == SOURCE_TAG, "runtime tag differs from this fixed-release case")
    require(provenance.get("source_commit") == SOURCE_COMMIT, "runtime source commit differs from this case")
    require(provenance.get("cli_sha256") == cli_sha256, "CLI differs from audited runtime provenance")


def initialize(client, product, report):
    result = client.request(
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "deckcraft-native-handoff-proof", "version": "1"},
        },
    )
    client.request("notifications/initialized", {}, notification=True)
    check(report, result["serverInfo"]["name"] == "dcc-mcp-" + product, "genuine Core MCP initialized: " + product)
    loaded = client.call("load_skill", {"skill_name": product + "-core"})
    check(report, loaded.get("loaded") is True, "packaged Skill loaded: " + product)
    names = [row["name"] for row in client.tools()]

    def name(suffix):
        matches = [item for item in names if item == suffix or item.endswith("__" + suffix)]
        require(len(matches) == 1, "one typed Core tool required: " + suffix)
        return matches[0]

    return name


def sync_source(args, report):
    from dcc_mcp_core import AssetSyncConflictError, FileAssetSyncStore

    source = args.source_image.resolve(strict=True)
    check(
        report,
        not args.source_image.is_symlink() and sha(source) == SOURCE_SHA256,
        "exact qualified VectorCraft PNG admitted",
    )
    store = FileAssetSyncStore(args.output / "asset-sync-store")
    revision = store.publish(
        source,
        channel_id="vectorcraft-deckcraft",
        asset_id="badge",
        format="png",
        mime="image/png",
        expected_head_revision=0,
        metadata={"producer": "VectorCraft0.16.0", "purpose": "original interoperability acceptance example"},
    )
    manifest = revision.to_dict()
    encoded = json.dumps(manifest)
    check(
        report,
        str(source) not in encoded and str(args.output) not in encoded,
        "Core AssetSync revision manifest contains no process-local source or destination path",
    )
    check(
        report,
        revision.digest == "sha256:" + SOURCE_SHA256 and revision.revision == 1,
        "Core AssetSync created immutable revision1 with expected digest",
    )
    conflict = False
    try:
        store.publish(
            source,
            channel_id="vectorcraft-deckcraft",
            asset_id="badge",
            format="png",
            mime="image/png",
            expected_head_revision=0,
        )
    except AssetSyncConflictError:
        conflict = True
    check(
        report,
        conflict and store.read_head("vectorcraft-deckcraft", "badge").to_dict() == manifest,
        "stale expected revision conflicts without changing the head",
    )
    inputs = args.output / "consumer-inputs"
    inputs.mkdir(mode=0o700)
    materialized = store.materialize(revision, inputs)
    check(
        report,
        materialized.parent == inputs and sha(materialized) == SOURCE_SHA256,
        "Core materialized exact revision beneath operator-owned consumer root",
    )
    (args.output / "asset-sync-revision.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    report["asset_sync"] = {
        "revision": manifest,
        "optimistic_conflict_verified": conflict,
        "source_unchanged": sha(source) == SOURCE_SHA256,
        "materialized_sha256": sha(materialized),
    }
    return materialized


def phase(args, workspace, inputs, steps, report):
    from dcc_mcp_craft.deckcraft import DeckCraftMcpServer

    completed = []
    phase_receipt = {"workspace": workspace.name, "steps": completed, "passed": False}
    report.setdefault("phases", []).append(phase_receipt)
    workspace.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="core-registry-", dir=workspace) as registry:
        server = DeckCraftMcpServer(
            cli=str(args.deckcraft_cli),
            workspace=workspace,
            input_paths=inputs,
            registry_dir=registry,
            port=0,
            enable_gateway_failover=False,
        )
        port, client = None, None
        try:
            handle = server.start(install_atexit_hook=False)
            port = handle.port
            client = McpClient(handle.mcp_url())
            name = initialize(client, "deckcraft", report)
            raw_catalog = client.call(name("native_tools"), {})
            phase_receipt["catalog_mcp_result"] = raw_catalog
            catalog = detail(raw_catalog)
            phase_receipt.update(native_identity=server.native.server_info, input_receipts=server.input_receipts)
            available = {row["name"] for row in catalog["tools"]}
            check(report, {tool for tool, _ in steps} <= available, "live installed schemas cover this phase")
            for tool, arguments in steps:
                attempt = {"tool": tool, "arguments": arguments}
                completed.append(attempt)
                try:
                    raw = client.call(name("native_call"), {"name": tool, "arguments": arguments})
                    attempt["mcp_result"] = raw
                    result = detail(raw)
                    attempt["result"] = result
                    check(
                        report,
                        result.get("ok") is True and result.get("outcome") == "completed",
                        "native completed: " + tool,
                    )
                    parsed = native_json(result)
                    if tool == "inspect_document":
                        check(
                            report,
                            isinstance(parsed.get("slides"), list) and len(parsed["slides"]) == 1,
                            "actual native document readback reports exactly one slide",
                        )
                    if tool == "inspect_slide":
                        check(
                            report,
                            isinstance(parsed.get("shapes"), list) and len(parsed["shapes"]) == 3,
                            "actual native slide readback retains three authored shapes",
                        )
                    if "published" in result:
                        receipt = result["published"]
                        path = Path(receipt["path"])
                        check(
                            report,
                            path.parent == workspace and not path.is_symlink(),
                            "publication remains under owned output root",
                        )
                        check(
                            report,
                            sha(path) == receipt["sha256"] and path.stat().st_size == receipt["bytes"],
                            "published output bytes match native adapter receipt",
                        )
                    attempt["passed"] = True
                except BaseException as exc:
                    attempt["error"] = exception_receipt(exc)
                    raise
            phase_receipt["passed"] = True
        except BaseException as exc:
            phase_receipt["error"] = exception_receipt(exc)
            raise
        finally:
            primary_failure = sys.exc_info()[0] is not None
            if client is not None:
                phase_receipt["mcp_requests"] = client.counter
            try:
                server.stop()
                check(report, server.native.state == "closed", "owned native MCP session closed")
                if port is not None:
                    with socket.socket() as probe:
                        check(report, probe.connect_ex(("127.0.0.1", port)) != 0, "owned Core MCP listener closed")
            except BaseException as exc:
                phase_receipt["passed"] = False
                phase_receipt["cleanup_error"] = exception_receipt(exc)
                report.setdefault("cleanup_errors", []).append(phase_receipt["cleanup_error"])
                if not primary_failure:
                    raise


def consume_pdf(args, pdf, report):
    if args.pdfcraft_cli is None:
        report["pdfcraft_consumer"] = {"completed": False, "reason": "no explicit audited PdfCraft CLI supplied"}
        return
    from dcc_mcp_pdfcraft import PdfCraftMcpServer

    consumer = {"completed": False, "attempts": []}
    report["pdfcraft_consumer"] = consumer
    output = args.output / "pdfcraft-consumer"
    output.mkdir(mode=0o700)
    preview = output / "deckcraft-readback.png"
    before = sha(pdf)
    consumer["input_pdf_sha256"] = before
    with tempfile.TemporaryDirectory(prefix="core-registry-", dir=output) as registry:
        server = PdfCraftMcpServer(
            cli_binary=str(args.pdfcraft_cli),
            root=str(args.output),
            registry_dir=registry,
            port=0,
            gateway_port=0,
            enable_gateway_failover=False,
            enable_file_logging=False,
            enable_job_persistence=False,
            enable_telemetry=False,
            enable_checkpoint_persistence=False,
            enable_checkpoint_tools=False,
        )
        port, client = None, None
        try:
            handle = server.start(install_atexit_hook=False)
            port = handle.port
            client = McpClient(handle.mcp_url())
            name = initialize(client, "pdfcraft", report)
            steps = [
                {"tool": "doc_open", "args": {"path": str(pdf)}},
                {"tool": "doc_info", "args": {"doc": 1}},
                {"tool": "page_render", "args": {"doc": 1, "page": 1, "dpi": 72}, "out": str(preview)},
                {"tool": "doc_close", "args": {"doc": 1}},
            ]
            attempt = {"tool": "execute_pdfcraft_batch", "arguments": {"steps": steps}}
            consumer["attempts"].append(attempt)
            try:
                raw = client.call(name("execute_pdfcraft_batch"), {"steps": steps})
                attempt["mcp_result"] = raw
                result = detail(raw)
                attempt["result"] = result
                consumer["result"] = result
            except BaseException as exc:
                attempt["error"] = exception_receipt(exc)
                raise
            check(report, len(result["steps"]) == 4, "actual PdfCraft native open/info/render/close completed")
            pages = result["steps"][1].get("pages")
            check(
                report, isinstance(pages, list) and len(pages) == 1, "actual PdfCraft doc_info reports one slide page"
            )
            check(
                report,
                len(result["outputs"]) == 1 and sha(preview) == result["outputs"][0]["sha256"],
                "PdfCraft render matches publication receipt",
            )
            consumer["preview"] = inspect_png(preview)
            consumer.update(completed=True, native_steps=4)
        except BaseException as exc:
            consumer["error"] = exception_receipt(exc)
            raise
        finally:
            primary_failure = sys.exc_info()[0] is not None
            if client is not None:
                consumer["mcp_requests"] = client.counter
            try:
                server.stop()
                if port is not None:
                    with socket.socket() as probe:
                        check(report, probe.connect_ex(("127.0.0.1", port)) != 0, "PdfCraft Core listener closed")
            except BaseException as exc:
                consumer["completed"] = False
                consumer["cleanup_error"] = exception_receipt(exc)
                report.setdefault("cleanup_errors", []).append(consumer["cleanup_error"])
                if not primary_failure:
                    raise
    check(report, sha(pdf) == before, "real PdfCraft consumption leaves exported DeckCraft PDF unchanged")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deckcraft-cli", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-image", type=Path, default=ROOT / "tests/fixtures/vectorcraft-qualified/reopened.png")
    parser.add_argument("--runtime-provenance", type=Path, required=True)
    parser.add_argument("--pdfcraft-cli", type=Path)
    args = parser.parse_args(argv)
    require(os.name == "posix", "native write qualification requires the POSIX publication profile")
    args.deckcraft_cli = args.deckcraft_cli.resolve(strict=True)
    if args.pdfcraft_cli:
        args.pdfcraft_cli = args.pdfcraft_cli.resolve(strict=True)
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report = {
        "passed": False,
        "checks": [],
        "phases": [],
        "transport": "Core MCP HTTP -> packaged Skill -> official SDK -> owned headless CLI",
        "acceptance_example_not_promotional_deck": True,
        "case_source": {"repository": "storytold/deckcraft", "tag": SOURCE_TAG, "commit": SOURCE_COMMIT},
        "runtime_cli_sha256": sha(args.deckcraft_cli),
        "source_image_sha256": SOURCE_SHA256,
        "versions": {name: version(name) for name in ("dcc-mcp-core", "dcc-mcp-craft", "mcp")},
        "gui_verified": False,
        "full_powerpoint_compatibility_verified": False,
        "icc_ocio_equivalence_verified": False,
        "publisher_created_or_package_uploaded": False,
    }
    try:
        provenance = json.loads(args.runtime_provenance.read_text(encoding="utf-8"))
        validate_runtime_provenance(provenance, report["runtime_cli_sha256"])
        check(report, True, "CLI/product/tag/source match this audited release qualification")
        report["runtime_provenance"] = provenance
        report["native_reported_version"] = subprocess.check_output(
            [str(args.deckcraft_cli), "--version"], text=True, timeout=20
        ).strip()
        materialized = sync_source(args, report)
        create = args.output / "create"
        phase(
            args,
            create,
            {"vectorcraft.png": materialized},
            [
                ("new_presentation", {"blank": True, "theme": "DeckCraft"}),
                ("add_slide", {"layout": "blank"}),
                (
                    "add_text_box",
                    {
                        "x": 64,
                        "y": 48,
                        "w": 832,
                        "h": 72,
                        "text": TITLE,
                        "size": 36,
                        "color": "#122033",
                        "align": "left",
                    },
                ),
                ("insert_picture", {"path": "vectorcraft.png", "x": 64, "y": 180, "w": 320, "h": 200}),
                (
                    "add_shape",
                    {"preset": "rect", "x": 64, "y": 470, "w": 832, "h": 12, "fill": "#2478e5", "line": "none"},
                ),
                ("inspect_document", {}),
                ("inspect_slide", {"index": 0}),
                ("save_presentation", {"path": "handoff.deckcraft"}),
                ("save_presentation", {"path": "handoff.pptx"}),
            ],
            report,
        )
        report["native_container"] = inspect_native(create / "handoff.deckcraft")
        report["pptx_container"] = inspect_pptx(create / "handoff.pptx")
        for suffix in ("deckcraft", "pptx"):
            source = create / ("handoff." + suffix)
            before = sha(source)
            destination = args.output / ("reopen-" + suffix)
            phase(
                args,
                destination,
                {source.name: source},
                [
                    ("open_presentation", {"path": source.name}),
                    ("inspect_document", {}),
                    ("inspect_slide", {"index": 0}),
                    ("export", {"path": "reopened.png", "format": "png", "slide": 0, "all": False, "scale": 1}),
                    (
                        "export",
                        {
                            "path": "reopened.pdf",
                            "format": "pdf",
                            "layout": "slides",
                            "slides": [0],
                            "dpi": 72,
                            "textLayer": True,
                        },
                    ),
                ],
                report,
            )
            check(report, sha(source) == before, "fresh reopening preserves original saved bytes: " + suffix)
            report.setdefault("round_trips", {})[suffix] = {
                "png": inspect_png(destination / "reopened.png"),
                "pdf": inspect_pdf(destination / "reopened.pdf"),
            }
            check(report, True, "independent PNG/PDF oracles passed: " + suffix)
        consume_pdf(args, args.output / "reopen-deckcraft/reopened.pdf", report)
        check(
            report,
            sha(args.source_image.resolve()) == SOURCE_SHA256 and sha(materialized) == SOURCE_SHA256,
            "original and Core-materialized VectorCraft PNG remain unchanged after all workflows",
        )
        report["native_deckcraft_steps"] = sum(len(item["steps"]) for item in report["phases"])
        report["artifacts"] = [
            {"path": str(path.relative_to(args.output)), "bytes": path.stat().st_size, "sha256": sha(path)}
            for folder in (
                create,
                args.output / "reopen-deckcraft",
                args.output / "reopen-pptx",
                args.output / "pdfcraft-consumer",
            )
            if folder.exists()
            for path in sorted(folder.iterdir())
            if path.is_file()
        ]
        report["passed"] = True
    except BaseException as exc:
        report["error"] = exception_receipt(exc)
        raise
    finally:
        (args.output / "deckcraft-native-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"passed": report["passed"], "checks": len(report["checks"])}))


if __name__ == "__main__":
    main()

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from dcc_mcp_craft.common import host


@pytest.fixture(autouse=True)
def isolated_discovery(monkeypatch):
    for product in ("DECKCRAFT", "EFFECTCRAFT", "VECTORCRAFT"):
        monkeypatch.delenv(product + "_CLI", raising=False)
    monkeypatch.setattr(host.shutil, "which", lambda _: None)
    monkeypatch.setattr(host, "_launcher_directories", lambda: [])
    monkeypatch.setattr(host, "_platform_candidates", lambda _: [])


def executable(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    path.chmod(path.stat().st_mode | 0o111)
    return path.resolve()


@pytest.mark.parametrize("product", ["deckcraft", "effectcraft"])
def test_explicit_configuration_is_filesystem_only_and_precedes_env_path(product, monkeypatch, tmp_path):
    selected = executable(tmp_path / "selected")
    monkeypatch.setenv(product.upper() + "_CLI", "unselected")
    monkeypatch.setattr(host.shutil, "which", lambda _: "unselected")
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: pytest.fail("location lookup cannot spawn a binary"))
    assert host.resolve_cli(product, selected) == (selected, "constructor")


@pytest.mark.parametrize("product", ["deckcraft", "effectcraft"])
def test_invalid_explicit_or_environment_never_falls_back(product, monkeypatch, tmp_path):
    fallback = executable(tmp_path / "fallback")
    monkeypatch.setattr(host.shutil, "which", lambda _: str(fallback))
    with pytest.raises(FileNotFoundError):
        host.resolve_cli(product, tmp_path / "missing")
    with pytest.raises(ValueError, match="empty"):
        host.resolve_cli(product, "")
    monkeypatch.setenv(product.upper() + "_CLI", "")
    with pytest.raises(ValueError, match="empty"):
        host.resolve_cli(product)


@pytest.mark.parametrize("product", ["deckcraft", "effectcraft"])
def test_actual_launcher_apps_manifest_resolves_gui_sibling_cli(product, monkeypatch, tmp_path):
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    gui = executable(tmp_path / "installed" / (product + ".exe"))
    cli = executable(gui.parent / (product + ("-cli.exe" if os.name == "nt" else "-cli")))
    (launcher / "installed.json").write_text(json.dumps({"apps": {product: {"path": str(gui)}}}))
    monkeypatch.setattr(host, "_launcher_directories", lambda: [launcher])
    assert host.resolve_cli(product) == (cli, "Launcher hint")


def test_launcher_directory_hint_resolves_bin_cli(monkeypatch, tmp_path):
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    installed = tmp_path / "installed"
    cli = executable(installed / "bin" / "deckcraft-cli")
    (launcher / "installed.json").write_text(json.dumps({"apps": {"deckcraft": {"path": str(installed)}}}))
    monkeypatch.setattr(host, "_launcher_directories", lambda: [launcher])
    assert host.resolve_cli("deckcraft") == (cli, "Launcher hint")


def test_bundle_gui_path_does_not_invent_a_cli_inside_the_app(monkeypatch, tmp_path):
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    bundle = tmp_path / "DeckCraft.app"
    executable(bundle / "deckcraft-cli")
    (launcher / "installed.json").write_text(json.dumps({"apps": {"deckcraft": {"path": str(bundle)}}}))
    monkeypatch.setattr(host, "_launcher_directories", lambda: [launcher])
    assert host.resolve_cli("deckcraft") == (None, "not found")


def test_large_manifest_is_rejected_before_content_read(monkeypatch, tmp_path):
    (tmp_path / "installed.json").write_bytes(b" " * (host.MAX_MANIFEST_BYTES + 1))
    monkeypatch.setattr(host, "_launcher_directories", lambda: [tmp_path])
    monkeypatch.setattr(host.os, "fdopen", lambda *a, **kw: pytest.fail("oversized metadata cannot be read"))
    assert host.resolve_cli("deckcraft") == (None, "not found")


@pytest.mark.parametrize(
    "value", [[], {"apps": []}, {"apps": {"deckcraft": {"path": "relative/path"}}}, {"products": {}}]
)
def test_malformed_or_relative_launcher_hints_do_not_select_a_host(value, monkeypatch, tmp_path):
    (tmp_path / "installed.json").write_text(json.dumps(value))
    monkeypatch.setattr(host, "_launcher_directories", lambda: [tmp_path])
    assert host.resolve_cli("deckcraft") == (None, "not found")


@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO and no-follow metadata support")
def test_launcher_fifo_or_symlink_is_rejected_without_blocking(monkeypatch, tmp_path):
    fifo = tmp_path / "installed.json"
    os.mkfifo(fifo)
    monkeypatch.setattr(host, "_launcher_directories", lambda: [tmp_path])
    started = time.monotonic()
    assert host.resolve_cli("deckcraft") == (None, "not found")
    assert time.monotonic() - started < 1
    fifo.unlink()
    original = tmp_path / "real.json"
    original.write_text("{}")
    fifo.symlink_to(original)
    assert host.resolve_cli("deckcraft") == (None, "not found")


def test_platform_hint_remains_a_location_not_runtime_proof(monkeypatch):
    selected = Path(sys.executable).resolve()
    monkeypatch.setattr(host, "_platform_candidates", lambda _: [selected])
    assert host.resolve_cli("effectcraft") == (selected, "platform hint")

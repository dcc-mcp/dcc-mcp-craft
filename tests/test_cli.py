import json
import subprocess
import sys

from dcc_mcp_craft.cli import main


def test_info_and_explicit_doctor_never_spawn_or_report_native_readiness(monkeypatch, capsys):
    def no_process(*args, **kwargs):
        raise AssertionError("metadata/doctor cannot start a host")

    monkeypatch.setattr(subprocess, "Popen", no_process)
    assert main(["info"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["products"] == ["deckcraft", "effectcraft"] and not info["native_started"]
    for product in info["products"]:
        assert main(["--product", product, "doctor", "--cli", sys.executable]) == 0
        doctor = json.loads(capsys.readouterr().out)
        assert doctor["available"] and not doctor["native_handshake_verified"] and not doctor["gui_connected"]


def test_invalid_explicit_doctor_does_not_fall_back(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("DECKCRAFT_CLI", sys.executable)
    assert main(["--product", "deckcraft", "doctor", "--cli", str(tmp_path / "missing-cli")]) != 0
    result = json.loads(capsys.readouterr().out)
    assert not result["available"] and not result["native_started"]

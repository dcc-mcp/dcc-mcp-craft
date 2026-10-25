import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest
from mcp import StdioServerParameters

from dcc_mcp_craft.common.native import ManagedMcpSession
from dcc_mcp_craft.effectcraft import EffectCraftMcpServer
from dcc_mcp_craft.effectcraft import server as module


class CoreClient:
    def __init__(self, url):
        self.url, self.session, self.counter = url, None, 0

    def rpc(self, method, params):
        self.counter += 1
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(
            self.url,
            headers=headers,
            data=json.dumps({"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}).encode(),
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            self.session = response.headers.get("Mcp-Session-Id", self.session)
            value = json.load(response)
        assert "error" not in value, value
        return value["result"]

    def call(self, name, arguments=None):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments or {}})
        assert not result.get("isError"), result
        return result.get("structuredContent") or json.loads(result["content"][0]["text"])


def test_effectcraft_real_core_http_skill_routing_owned_stdio_and_shutdown(monkeypatch, tmp_path):
    fake = Path(__file__).parent / "effectcraft_fake_peer.py"
    monkeypatch.setattr(
        ManagedMcpSession,
        "_parameters",
        lambda self: StdioServerParameters(command=sys.executable, args=[str(fake)], cwd=str(self.config.cwd)),
    )
    captured = []
    original = module.DccServerOptions.from_env

    def options(*args, **kwargs):
        configured = original(*args, **kwargs)
        captured.append(configured)
        return configured

    monkeypatch.setattr(module.DccServerOptions, "from_env", options)
    instance = EffectCraftMcpServer(cli=sys.executable, workspace=tmp_path, registry_dir=str(tmp_path / "registry"))
    try:
        handle = instance.start(install_atexit_hook=False)
        assert instance.native.state == "ready"
        assert captured[0].instance_type == "standalone" and captured[0].diagnostics.dcc_pid is None
        assert captured[0].gateway.remote_port == captured[0].gateway.port == 0
        assert captured[0].gateway.remote_host == "127.0.0.1"
        client = CoreClient(handle.mcp_url())
        initialized = client.rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "effectcraft-core-test", "version": "1"},
            },
        )
        assert initialized["serverInfo"]["name"] == "dcc-mcp-effectcraft"
        loaded = client.call("load_skill", {"skill_name": "effectcraft-core"})
        assert loaded["loaded"] and loaded["tool_count"] == 3
        assert client.call("effectcraft_core__native_tools")["server_info"]["name"] == "effectcraft"
        described = client.call("effectcraft_core__native_describe", {"name": "get_project"})
        assert described["inputSchema"]["type"] == "object"
        first = client.call("effectcraft_core__native_call", {"name": "get_project"})
        second = client.call("effectcraft_core__native_call", {"name": "get_project"})
        assert json.loads(first["native"]["content"][0]["text"])["calls"] == 1
        assert json.loads(second["native"]["content"][0]["text"])["calls"] == 2
        rejected = client.rpc(
            "tools/call",
            {
                "name": "effectcraft_core__native_call",
                "arguments": {"name": "run_script", "arguments": {"code": "unreviewed"}},
            },
        )
        assert rejected.get("isError")
    finally:
        instance.stop()
    assert instance.native.state == "closed" and not instance.native.client._thread.is_alive()
    with socket.socket() as probe:
        probe.settimeout(1)
        assert probe.connect_ex(("127.0.0.1", handle.port)) != 0


def test_effectcraft_does_not_advertise_ready_from_path_hint(monkeypatch, tmp_path):
    def fail(self):
        raise RuntimeError("native handshake refused")

    monkeypatch.setattr(module.EffectCraftNativeSession, "list_tools", fail)
    instance = EffectCraftMcpServer(cli=sys.executable, workspace=tmp_path, registry_dir=str(tmp_path / "registry"))
    with pytest.raises(RuntimeError, match="handshake refused"):
        instance.start(install_atexit_hook=False)
    assert instance._handle is None and instance.native.state == "closed"

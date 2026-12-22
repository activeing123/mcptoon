# search-first: 搜过=本机仓库 tests/test_plugin_install.py、src/mcptoon/plugin.py 候选=无 结论=自建 理由=复用现有 unittest 隔离模式，不引入新依赖
"""Install Agent Plugins from a local zip or an HTTP(S) zip URL."""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

_src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if _src not in sys.path:
    sys.path.insert(0, _src)

from mcptoon.plugin import (  # noqa: E402
    MCP_SCHEMA_URL,
    PLUGIN_SCHEMA_URL,
    install_plugin,
)


def make_plugin(root: Path, name: str = "demo-greeter") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "plugin.json").write_text(json.dumps({
        "$schema": PLUGIN_SCHEMA_URL,
        "name": name,
        "version": "1.0.0",
        "description": "installer source test plugin",
    }), encoding="utf-8")
    (root / "mcp.json").write_text(json.dumps({
        "$schema": MCP_SCHEMA_URL,
        "mcpServers": {
            "greeter": {"type": "stdio", "command": "./bin/run.sh"},
        },
    }), encoding="utf-8")
    (root / "bin").mkdir(exist_ok=True)
    (root / "bin" / "run.sh").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    skills = root / "skills" / "greet"
    skills.mkdir(parents=True, exist_ok=True)
    (skills / "SKILL.md").write_text("---\nname: greet\n---\nhi\n", encoding="utf-8")


def zip_plugin(src: Path, zip_path: Path, prefix: str = "") -> None:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in src.rglob("*"):
            if p.is_file():
                arc = Path(prefix) / p.relative_to(src)
                zf.write(p, str(arc).replace("\\", "/"))


class _Isolated(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory()
        self.base = Path(self.sandbox.name)
        self._old = {
            k: os.environ.get(k)
            for k in ("MCPTOON_PLUGINS_DIR", "MCPTOON_PLUGINS_DATA_DIR",
                      "MCPTOON_PLUGINS_REGISTRY", "MCPTOON_CONFIG_FILE")
        }
        os.environ["MCPTOON_PLUGINS_DIR"] = str(self.base / "plugins")
        os.environ["MCPTOON_PLUGINS_DATA_DIR"] = str(self.base / "plugins-data")
        os.environ["MCPTOON_PLUGINS_REGISTRY"] = str(self.base / "plugins.json")
        fake_home = self.base / "home"
        fake_home.mkdir()
        (fake_home / ".mcptoon").mkdir()
        os.environ["MCPTOON_CONFIG_FILE"] = str(
            fake_home / ".mcptoon" / "config.json"
        )

    def tearDown(self):
        self.sandbox.cleanup()
        for k, v in self._old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _master_plugin(self) -> Path:
        src = self.base / "master-plugin"
        make_plugin(src)
        return src


class TestPluginSources(_Isolated):
    def test_install_from_local_zip_with_wrapper_folder(self):
        src = self._master_plugin()
        zpath = self.base / "demo-greeter.zip"
        zip_plugin(src, zpath, prefix="demo-greeter")

        r = install_plugin(str(zpath), sync_agents=False)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["name"], "demo-greeter")
        self.assertTrue((Path(r["dest"]) / "plugin.json").is_file())
        reg = json.loads(
            Path(os.environ["MCPTOON_PLUGINS_REGISTRY"]).read_text(encoding="utf-8")
        )
        self.assertEqual(reg["demo-greeter"]["source"], str(zpath))

    def test_install_from_http_zip_url(self):
        src = self._master_plugin()
        zpath = self.base / "demo-greeter.zip"
        zip_plugin(src, zpath, prefix="demo-greeter")
        payload = zpath.read_bytes()

        with patch("mcptoon.plugin.urllib.request.urlopen",
                   return_value=io.BytesIO(payload)):
            r = install_plugin("https://example.test/demo-greeter.zip",
                               sync_agents=False)
        self.assertTrue(r["ok"], r)
        reg = json.loads(
            Path(os.environ["MCPTOON_PLUGINS_REGISTRY"]).read_text(encoding="utf-8")
        )
        self.assertEqual(
            reg["demo-greeter"]["source"],
            "https://example.test/demo-greeter.zip",
        )

    def test_download_failure_is_reported(self):
        with patch("mcptoon.plugin.urllib.request.urlopen",
                   side_effect=OSError("offline")):
            r = install_plugin("https://example.test/demo-greeter.zip",
                               sync_agents=False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["stage"], "download")
        self.assertIn("offline", r["message"])

    def test_zip_path_traversal_rejected(self):
        zpath = self.base / "evil.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            zf.writestr("plugin.json", "{}")
            zf.writestr("../evil.txt", "nope")

        r = install_plugin(str(zpath), sync_agents=False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["stage"], "extract")
        self.assertIn("unsafe path", r["message"])
        self.assertFalse((self.base / "evil.txt").exists())

    def test_zip_without_plugin_manifest_rejected(self):
        zpath = self.base / "empty.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            zf.writestr("README.txt", "not a plugin")

        r = install_plugin(str(zpath), sync_agents=False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["stage"], "package")

    def test_zip_with_multiple_roots_rejected(self):
        zpath = self.base / "ambiguous.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            for name in ("one", "two"):
                zf.writestr(f"{name}/plugin.json", json.dumps({
                    "name": name, "version": "1.0.0",
                }))

        r = install_plugin(str(zpath), sync_agents=False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["stage"], "package")
        self.assertIn("multiple plugin roots", r["message"])


if __name__ == "__main__":
    unittest.main()

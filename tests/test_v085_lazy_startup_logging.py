# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=仓库内测试文件，直接钉现有 mcptoon 行为，无外部依赖选择
# Copyright 2025-2026 activeing123
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Issue #65: stdio startup must not block on upstream manifests, and the
bridge needs file logging / a spec-compliant shutdown answer.
"""

import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from mcptoon import native_tools
from mcptoon.serve import MCPServerBridge, _log


class TestLazyStartup(unittest.TestCase):
    def test_compact_tools_list_does_not_initialize(self):
        b = MCPServerBridge()
        with patch.object(b, "_ensure_initialized",
                          side_effect=AssertionError("tools/list must not wait")):
            with patch("mcptoon.serve.config.compact_exposure", return_value=True):
                tools = b._handle_list_tools({})["tools"]
        self.assertEqual(sorted(t["name"] for t in tools),
                         sorted(native_tools.NATIVE_NAMES))

    def test_full_tools_list_still_initializes(self):
        b = MCPServerBridge()
        calls = []
        with patch.object(b, "_ensure_initialized", side_effect=lambda: calls.append(1)):
            with patch("mcptoon.serve.config.compact_exposure", return_value=False):
                b._handle_list_tools({})
        self.assertEqual(calls, [1])

    def test_prompts_do_not_initialize_upstream(self):
        b = MCPServerBridge()
        with tempfile.TemporaryDirectory() as td, \
                patch.dict(os.environ, {"MCPTOON_PLUGINS_DIR": td}):
            with patch.object(b, "_ensure_initialized",
                              side_effect=AssertionError("prompts must not wait")):
                self.assertEqual(b._handle_list_prompts()["prompts"], [])

    def test_native_call_does_not_initialize(self):
        b = MCPServerBridge()
        with patch.object(b, "_ensure_initialized",
                          side_effect=AssertionError("native call must not wait")):
            res = b._handle_call_tool({"name": "mcptoon_health", "arguments": {}})
        self.assertFalse(res.get("isError", False))

    def test_index_reading_native_tools_wait_for_init(self):
        for name in ("mcptoon_manifest", "mcptoon_servers", "mcptoon_inspect"):
            b = MCPServerBridge()
            calls = []
            with patch.object(b, "_ensure_initialized",
                              side_effect=lambda: calls.append(1)):
                b._handle_call_tool({"name": name, "arguments": {}})
            self.assertEqual(calls, [1], name)

    def test_upstream_call_initializes(self):
        b = MCPServerBridge()
        calls = []
        with patch.object(b, "_ensure_initialized", side_effect=lambda: calls.append(1)):
            b._handle_call_tool({"name": "alpha_find", "arguments": {}})
        self.assertEqual(calls, [1])

    def test_mcptoon_call_waits_only_for_the_inner_upstream_call(self):
        b = MCPServerBridge()
        calls = []
        with patch.object(b, "_ensure_initialized", side_effect=lambda: calls.append(1)):
            out = b._handle_call_tool({
                "name": "mcptoon_call",
                "arguments": {"name": "alpha_find", "arguments": {}},
            })
        self.assertEqual(calls, [1])
        self.assertTrue(out.get("isError"), "no such upstream in a bare bridge")

    def test_start_warmup_runs_once_in_background(self):
        b = MCPServerBridge()
        gate = threading.Event()
        started = threading.Event()
        calls = []

        def fake_init():
            calls.append(1)
            started.set()
            gate.wait(5)

        with patch.object(b, "_ensure_initialized", side_effect=fake_init):
            t1 = b.start_warmup()
            self.assertIsNotNone(t1)
            self.assertTrue(started.wait(5))
            # while the worker is blocked, the caller is not
            self.assertIsNone(b.start_warmup())
            gate.set()
            t1.join(5)
        self.assertFalse(t1.is_alive())
        self.assertEqual(calls, [1])


class TestLogging(unittest.TestCase):
    def test_log_file_gets_timestamped_line(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "nested" / "serve.log"
            env = {"MCPTOON_LOG_FILE": str(path), "MCPTOON_LOG_LEVEL": "info"}
            with patch.dict(os.environ, env):
                _log("hello log")
            text = path.read_text(encoding="utf-8")
        self.assertIn("hello log", text)
        self.assertIn("pid=", text)
        self.assertIn("INFO", text)
        self.assertRegex(text, r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_log_level_filters_debug(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "serve.log"
            env = {"MCPTOON_LOG_FILE": str(path), "MCPTOON_LOG_LEVEL": "info"}
            with patch.dict(os.environ, env):
                _log("hidden debug", "debug")
            self.assertFalse(path.exists())

    def test_notifications_are_logged(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "serve.log"
            b = MCPServerBridge()
            env = {"MCPTOON_LOG_FILE": str(path), "MCPTOON_LOG_LEVEL": "info"}
            with patch.dict(os.environ, env):
                b.handle_request({"jsonrpc": "2.0", "method": "notifications/cancelled",
                                  "params": {"requestId": 7, "reason": "client gave up"}})
            text = path.read_text(encoding="utf-8")
        self.assertIn("Client cancelled request 7", text)
        self.assertIn("client gave up", text)


class TestShutdown(unittest.TestCase):
    def test_shutdown_request_gets_an_empty_result(self):
        b = MCPServerBridge()
        resp = b.handle_request({"jsonrpc": "2.0", "id": 9, "method": "shutdown"})
        self.assertEqual(resp["id"], 9)
        self.assertEqual(resp["result"], {})
        self.assertNotIn("error", resp)
        self.assertTrue(b._shutdown)

    def test_exit_notification_sets_shutdown(self):
        b = MCPServerBridge()
        resp = b.handle_request({"jsonrpc": "2.0", "method": "exit"})
        self.assertIsNone(resp)
        self.assertTrue(b._shutdown)


if __name__ == "__main__":
    unittest.main()

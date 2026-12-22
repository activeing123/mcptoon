# search-first: skip=为现有发布工作流加静态回归测试，复用现有 unittest 风格，无需外部库
"""Keep core release workflows off enterprise release tags.

The 2026-12-20 `mcptoon-enterprise-v0.1.1` release triggered every workflow
that listens to `release: [published]`. The core smoke test waited for a
`mcptoon-enterprise-0.1.1` PyPI version that does not exist, and the registry
publisher tried to re-push core `mcptoon@0.8.55`. Both runs failed and left
permanent red notifications. These guards make the enterprise tag a no-op for
the core release pipeline.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"

MANUAL_OR_CORE = "github.event_name == 'workflow_dispatch' || startsWith(github.event.release.tag_name, 'v')"
CORE_ONLY = "startsWith(github.event.release.tag_name, 'v')"


class TestReleaseWorkflowTagGuard(unittest.TestCase):
    def _text(self, name: str) -> str:
        return (WORKFLOWS / name).read_text(encoding="utf-8")

    def test_manual_or_core_release_workflows_skip_enterprise_tags(self):
        for name in ("release-smoke.yml", "publish-mcp.yml", "release-portable.yml"):
            with self.subTest(workflow=name):
                self.assertIn(MANUAL_OR_CORE, self._text(name))

    def test_core_publish_skips_enterprise_tags(self):
        self.assertIn(CORE_ONLY, self._text("publish.yml"))


if __name__ == "__main__":
    unittest.main()

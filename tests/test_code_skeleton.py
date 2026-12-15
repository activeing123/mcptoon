# search-first: 搜过=GitHub(dean0x/skim)+本机mcptoon compressor.py候选模式 候选=dean0x/skim 结论=自建 理由=零依赖铁律禁止搬AST解析器，标准库ast重写迷你版；测试钉住不变量
"""Tests for the stdlib-only Python skeleton view (the skim idea inside mcptoon)."""

from __future__ import annotations

import unittest

from mcptoon import code_skeleton as sk


SOURCE = '''
"""Module doc.

Why: keep this rationale visible in the skeleton.
"""
import os
from pathlib import Path

MAX = 10

# 因为 中文理由也要保留
# ordinary comment that should be dropped

def add(a: int, b: int = 2) -> int:
    """Add two numbers."""
    x = a + b  # implementation detail
    return x

class Foo:
    """A class."""
    def bar(self, s: str):
        """Bar docstring."""
        return s.upper()
'''


class TestSkeleton(unittest.TestCase):
    def test_docstring_and_imports_kept(self):
        v = sk.skeleton(SOURCE)
        self.assertIn("Module doc", v)
        self.assertIn("import os", v)
        self.assertIn("from pathlib import Path", v)

    def test_constants_kept(self):
        self.assertIn("MAX = 10", sk.skeleton(SOURCE))

    def test_signatures_kept_bodies_dropped(self):
        v = sk.skeleton(SOURCE)
        self.assertIn("def add(a: int, b: int = 2) -> int:", v)
        self.assertIn("class Foo:", v)
        self.assertIn("def bar(self, s: str):", v)
        self.assertNotIn("x = a + b", v)
        self.assertNotIn("return s.upper()", v)

    def test_docstrings_and_rationale_kept(self):
        v = sk.skeleton(SOURCE)
        self.assertIn("Add two numbers.", v)
        self.assertIn("A class.", v)
        self.assertIn("Why: keep this rationale", v)
        self.assertIn("中文理由也要保留", v)
        self.assertNotIn("ordinary comment that should be dropped", v)

    def test_signature_edge_cases(self):
        src = "async def f(a, /, b: int, *args, c=1, **kw) -> None:\n    pass\n"
        v = sk.skeleton(src)
        self.assertIn("async def f(a, /, b: int, *args, c = 1, **kw) -> None:", v)

    def test_invalid_source_raises(self):
        with self.assertRaises(SyntaxError):
            sk.skeleton("def broken(:\n")

    def test_idempotent_view_is_smaller(self):
        st = sk.stats(SOURCE, sk.skeleton(SOURCE))
        self.assertLess(st["skeleton_chars"], st["source_chars"])
        self.assertLess(st["skeleton_lines"], st["source_lines"])

    def test_class_without_methods(self):
        v = sk.skeleton("class Empty:\n    \"\"\"Doc.\"\"\"\n    X = 1\n")
        self.assertIn("class Empty:", v)
        self.assertIn("    ...", v)


if __name__ == "__main__":
    unittest.main()

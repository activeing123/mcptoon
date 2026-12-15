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

# search-first: 搜过=GitHub(dean0x/skim)+本机mcptoon compressor.py+本机bin 候选=dean0x/skim 结论=自建 理由=skim AST思想已确认，零依赖铁律禁止搬解析器，用标准库ast重实现迷你版
"""Python source skeleton — the skim idea, standard-library only.

Like skim's ``structure`` mode this keeps the *navigation* (module docstring,
imports, constants, class/function names and signatures, and design notes in
comments) and drops function bodies. That answers "what is in this file and
why" without paying for every line of implementation.

Deliberately Python-only: ``ast`` is in the standard library, so this lives
inside mcptoon without breaking the zero-dependency rule (AGENTS.md). skim's
multi-language support needs a parser dependency and cannot be vendored here.

This is a *view*, never a rewrite: the original source is never modified and
no claim is made that the skeleton can replace reading the full file for
implementation detail.
"""

from __future__ import annotations

import ast
from typing import Any


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Render a function signature without its body."""
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    args = node.args
    parts: list[str] = []

    # Positional-only / positional-or-keyword.
    posonly = list(args.posonlyargs)
    pos = posonly + list(args.args)
    defaults = list(args.defaults)
    ndef = len(defaults)
    for i, a in enumerate(pos):
        piece = a.arg
        if a.annotation is not None:
            piece += ": " + ast.unparse(a.annotation)
        di = i - (len(pos) - ndef)
        if di >= 0:
            piece += " = " + ast.unparse(defaults[di])
        parts.append(piece)
        if posonly and i == len(posonly) - 1:
            parts.append("/")
    if args.vararg is not None:
        piece = "*" + args.vararg.arg
        if args.vararg.annotation is not None:
            piece += ": " + ast.unparse(args.vararg.annotation)
        parts.append(piece)
    elif args.kwonlyargs:
        parts.append("*")
    for a, d in zip(args.kwonlyargs, args.kw_defaults):
        piece = a.arg
        if a.annotation is not None:
            piece += ": " + ast.unparse(a.annotation)
        if d is not None:
            piece += " = " + ast.unparse(d)
        parts.append(piece)
    if args.kwarg is not None:
        piece = "**" + args.kwarg.arg
        if args.kwarg.annotation is not None:
            piece += ": " + ast.unparse(args.kwarg.annotation)
        parts.append(piece)
    sig = ", ".join(parts)
    head = f"{prefix} {node.name}({sig})"
    if node.returns is not None:
        head += " -> " + ast.unparse(node.returns)
    return head


def _decorators(node: ast.AST) -> list[str]:
    return [
        "@" + ast.unparse(d)
        for d in getattr(node, "decorator_list", [])
    ]


def skeleton(source: str) -> str:
    """Return a skeleton view of ``source``.

    Kept: module docstring, comment lines that carry design rationale (lines
    containing a why-marker such as "why", "because", "note", or CJK equivalents),
    imports, module-level constants, and every class/function with its signature
    and docstring. Dropped: function bodies (replaced by ``...``).

    Raises ``SyntaxError`` on invalid Python — callers decide how to report it.
    """
    tree = ast.parse(source)
    lines = source.splitlines()
    out: list[str] = []

    doc = ast.get_docstring(tree, clean=False)
    if doc:
        out.append('"""' + doc.strip() + '"""')
        out.append("")

    # Design-rationale comments anywhere in the file (skim keeps these; they are
    # what make the "why" questions answerable from the skeleton alone).
    why_markers = ("why", "because", "note", "measured", "reason", "为什么", "为何", "因为", "实测", "注意", "坑")
    rationale = [
        ln.strip() for ln in lines
        if ln.lstrip().startswith("#") and any(m in ln for m in why_markers)
    ]
    if rationale:
        out.append("# ── design notes ──")
        out.extend(rationale)
        out.append("")

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            out.append(ast.unparse(node))
        elif isinstance(node, ast.Assign) and all(
            isinstance(t, ast.Name) for t in node.targets
        ):
            # Constant assignment only; skip anything with a call on the RHS that
            # would be expensive or side-effecting to display.
            try:
                out.append(ast.unparse(node))
            except Exception:
                pass
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.extend(_decorators(node))
            out.append(_signature(node) + ":")
            fdoc = ast.get_docstring(node, clean=False)
            if fdoc:
                out.append('    """' + fdoc.strip() + '"""')
            out.append("    ...")
            out.append("")
        elif isinstance(node, ast.ClassDef):
            out.extend(_decorators(node))
            bases = ", ".join(ast.unparse(b) for b in node.bases)
            out.append(f"class {node.name}({bases}):" if bases else f"class {node.name}:")
            cdoc = ast.get_docstring(node, clean=False)
            if cdoc:
                out.append('    """' + cdoc.strip() + '"""')
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.extend("    " + d for d in _decorators(child))
                    out.append("    " + _signature(child) + ":")
                    mdoc = ast.get_docstring(child, clean=False)
                    if mdoc:
                        out.append('        """' + mdoc.strip() + '"""')
                    out.append("        ...")
            if not any(isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)) for c in node.body):
                out.append("    ...")
            out.append("")

    return "\n".join(out).rstrip() + "\n"


def stats(source: str, view: str) -> dict[str, Any]:
    """Token-free size stats (chars/lines); token counts belong to the caller."""
    return {
        "source_chars": len(source),
        "source_lines": source.count("\n") + 1,
        "skeleton_chars": len(view),
        "skeleton_lines": view.count("\n"),
    }

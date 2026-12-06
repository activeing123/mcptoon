# search-first: 搜过=无(本仓内部文案测试,不引入实现) 候选=无 结论=自建 理由=只验证本仓三处口径文案,无外部库可借
#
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

"""Three surfaces stated a number without its caliber (fixed 2026-12-06).

Measured on this machine before the fix:

* `mcptoon activity --summary` printed `150 slow (>3000 ms)` over a ledger where
  only 463 of 1,288 rows carry a duration (the gateway's own tools record none),
  so the real reading was 150/463 (32%), not 150/1,288 (12%).
* `mcptoon usage` printed `Total calls: 1292` then `Success rate: 992/1000` — the
  denominator is the capped window, and the renderer had the field but not the label.
* the bare `mcptoon` banner said `省 31,911` (slim schemas only) while `status`
  said `48,607 → 3,303 (saved 45,304)` (wired gateway): two of our own screens,
  one fact, two numbers.

These pin the labels, not the arithmetic: the arithmetic was already right.
"""
import io
import json
from contextlib import redirect_stdout

from mcptoon import cli, footer, usage, welcome


def _ledger(tmp_path, monkeypatch, rows):
    path = tmp_path / "activity.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    monkeypatch.setenv("MCPTOON_ACTIVITY_FILE", str(path))


def _out(fn):
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    return buf.getvalue()


def test_activity_summary_names_the_timed_sample(tmp_path, monkeypatch):
    _ledger(tmp_path, monkeypatch, [
        # two timed calls, one of them slow
        {"ts": 1.0, "host": "CLI", "server": "s", "tool": "slow", "ok": True,
         "tokens": 1, "ms": 4000},
        {"ts": 2.0, "host": "CLI", "server": "s", "tool": "fast", "ok": True,
         "tokens": 1, "ms": 100},
        # three gateway-internal calls, no duration recorded
        {"ts": 3.0, "host": "CLI", "server": "mcptoon", "tool": "manifest",
         "ok": True, "tokens": 48645},
        {"ts": 4.0, "host": "CLI", "server": "mcptoon", "tool": "resolve",
         "ok": True, "tokens": 40},
        {"ts": 5.0, "host": "CLI", "server": "mcptoon", "tool": "status",
         "ok": True, "tokens": 12},
    ])
    out = _out(lambda: cli._cmd_activity(["--summary"], "human"))
    assert "1 slow of 2 timed (50%)" in out, out
    assert "2 of 5 calls timed" in out, out
    assert "3 untimed" in out, out


def test_usage_names_the_window_the_rate_is_measured_over(monkeypatch):
    stats = {
        "total_calls": 1292, "window_calls": 1000, "success_rate": "992/1000",
        "total_tokens_est": 0, "lifetime_result_tokens": 0,
        "by_server": {}, "top_tools": {},
    }
    monkeypatch.setattr(usage, "get_usage_stats", lambda: dict(stats))
    out = _out(lambda: cli._cmd_usage([], "human"))
    assert "Success rate: 992/1000 (last 1,000 calls)" in out, out


def test_usage_stays_quiet_when_the_window_is_the_whole_history(monkeypatch):
    # Under 1,000 calls the two numbers are equal; a suffix would be noise.
    stats = {
        "total_calls": 42, "window_calls": 42, "success_rate": "42/42",
        "total_tokens_est": 0, "lifetime_result_tokens": 0,
        "by_server": {}, "top_tools": {},
    }
    monkeypatch.setattr(usage, "get_usage_stats", lambda: dict(stats))
    out = _out(lambda: cli._cmd_usage([], "human"))
    assert "Success rate: 42/42\n" in out, out


def test_banner_prefers_the_gateway_figure_and_names_it(monkeypatch):
    monkeypatch.setattr(footer, "facts", lambda: {
        "tools": 91, "tokens_saved": 31911, "gateway_saved": 45304})
    monkeypatch.setattr(welcome, "_terminal_width", lambda stream: 200)
    text = welcome.hint(lng="zh", stream=io.StringIO())
    assert "45,304" in text, text
    assert "31,911" not in text, text
    assert "网关省" in text, text


def test_banner_falls_back_to_the_slim_figure_before_the_gateway_is_wired(monkeypatch):
    monkeypatch.setattr(footer, "facts", lambda: {
        "tools": 91, "tokens_saved": 31911})
    monkeypatch.setattr(welcome, "_terminal_width", lambda stream: 200)
    text = welcome.hint(lng="zh", stream=io.StringIO())
    assert "31,911" in text, text
    assert "网关省" not in text, text

# search-first: 搜过=本仓 src/mcptoon/(discover.py/cli.py/footer.py/mode.py)+现有 tests/ 搜同类测试 候选=无 结论=自建 理由=被测行为是本仓尚未覆盖的三个既有缺陷,无外部实现可复用
# Tests for the 2026-12-09 "default experience" fixes.
#
# Three defects, all measured on a real machine before they were fixed:
#
# 1. `doctor` printed `! Mode: serve-alongside … nothing is saved yet` and then
#    `All good! ✓` three lines later. A reader keeps the last line.
# 2. `discover` never read Claude Code's `.claude.json`, even though `sync` had
#    always written to it — so `mcptoon import` on a machine with 19 servers in
#    Claude Code and 15 in Claude Desktop reported "Found 13".
# 3. The takeover offer is skipped on a non-tty stdin, which is the *normal*
#    agent-driven install path, and the old text read as "optional later".
#
# Each test below pins one of those, in the shape that would have caught it.
import contextlib
import inspect
import io
import json
import os
from unittest.mock import patch

from mcptoon import cli as cli_mod
from mcptoon import config as cfg
from mcptoon import discover as discover_mod
from mcptoon import manifest as manifest_mod
from mcptoon.cli import _cmd_doctor


def _run_doctor(tmp_path, delivery_mode, direct_entries=0, tools=None):
    config_file = tmp_path / "config.json"
    config_file.write_text("{}", encoding="utf-8")
    tools = tools or {"good": [{"name": "a"}]}
    servers = {name: {"transport": "stdio"} for name in tools}

    buf = io.StringIO()
    with patch.object(cfg, "CONFIG_FILE", config_file), \
         patch.object(cfg, "CACHE_DIR", tmp_path / "cache"), \
         patch.object(cfg, "load_config", return_value=servers), \
         patch.object(cfg, "has_config_file", return_value=True), \
         patch.object(manifest_mod, "get_server_tools",
                      side_effect=lambda n, use_cache=True: tools[n]), \
         patch("mcptoon.footer.current_mode", return_value=delivery_mode), \
         patch("mcptoon.mode.detect",
               return_value={"mode": delivery_mode,
                             "direct_entries": direct_entries}), \
         patch.dict(os.environ, {"MCPTOON_NO_STAR_HINT": "1", "CI": ""}), \
         contextlib.redirect_stdout(buf):
        try:
            _cmd_doctor([])
        except SystemExit:
            pass
    return buf.getvalue()


class TestDoctorNeverSaysAllGoodWhenNothingIsSaved:
    """A healthy install that saves nothing must not end on "All good! ✓"."""

    def test_serve_alongside_summary_names_the_gap(self, tmp_path):
        out = _run_doctor(tmp_path, "serve-alongside", direct_entries=39)
        assert "All good!" not in out, (
            "the mode row already said 'nothing is saved yet'; ending on "
            "'All good!' is the contradiction this pins")
        assert "nothing is saved yet" in out
        assert "mcptoon sync --takeover" in out
        # It must still say what DID pass, or the reader cannot tell whether
        # the servers themselves are broken.
        assert "checks pass" in out

    def test_direct_summary_names_the_gap(self, tmp_path):
        out = _run_doctor(tmp_path, "direct")
        assert "All good!" not in out
        assert "mcptoon sync --self" in out

    def test_a_genuinely_saving_install_still_says_all_good(self, tmp_path):
        # The fix must not turn every healthy machine into a warning: `serve`
        # (taken over) and `cli` both save, and both keep the plain summary.
        for mode in ("serve", "cli"):
            out = _run_doctor(tmp_path, mode)
            assert "All good!" in out, f"{mode} saves; it must not be warned about"
            assert "nothing is saved yet" not in out

    def test_no_star_hint_on_a_no_saving_install(self, tmp_path):
        # Asking for a GitHub star while telling the reader the install is
        # costing them more is the wrong note.
        out = _run_doctor(tmp_path, "serve-alongside", direct_entries=3)
        assert "A GitHub star helps" not in out


class TestDiscoverReadsClaudeCode:
    """`sync` writes `.claude.json`; discovery must read it back."""

    def _fake_home(self, tmp_path, payload):
        (tmp_path / ".claude.json").write_text(json.dumps(payload), encoding="utf-8")
        return patch.object(discover_mod, "_home", return_value=tmp_path)

    def test_global_servers_are_found(self, tmp_path):
        payload = {"mcpServers": {
            "my-stdio": {"command": "node", "args": ["srv.js"]},
        }}
        with self._fake_home(tmp_path, payload):
            found = discover_mod._scan_claude_code()
        names = {f["name"] for f in found}
        assert "my-stdio" in names
        assert all(f["source"] == "claude-code" for f in found)

    def test_project_scoped_servers_are_namespaced_not_dropped(self, tmp_path):
        # A project server must not silently overwrite a global one of the same
        # name, and must not be invisible either.
        payload = {
            "mcpServers": {"shared": {"command": "node", "args": ["g.js"]}},
            "projects": {
                "E:/work": {"mcpServers": {"shared": {"command": "node",
                                                      "args": ["p.js"]}}},
            },
        }
        with self._fake_home(tmp_path, payload):
            found = discover_mod._scan_claude_code()
        names = {f["name"] for f in found}
        assert "shared" in names
        assert "E:/work:shared" in names

    def test_type_http_entries_are_read(self, tmp_path):
        # Claude Code spells it `type`, mcptoon spells it `transport`.
        payload = {"mcpServers": {
            "remote": {"type": "http", "url": "https://example.test/mcp"},
        }}
        with self._fake_home(tmp_path, payload):
            found = discover_mod._scan_claude_code()
        assert len(found) == 1
        assert found[0]["config"]["transport"] == "http"
        assert found[0]["config"]["url"] == "https://example.test/mcp"

    def test_url_only_entries_are_read(self, tmp_path):
        # Measured on this machine: `allmcps` is `{"url": ...}` with no type and
        # no command at all. It used to fall through to the stdio branch, find
        # no command, and vanish.
        payload = {"mcpServers": {
            "allmcps": {"url": "https://allmcps.com/api/mcp"},
        }}
        with self._fake_home(tmp_path, payload):
            found = discover_mod._scan_claude_code()
        assert len(found) == 1
        assert found[0]["config"]["transport"] == "http"

    def test_the_gateway_entry_is_dropped(self, tmp_path):
        # Importing `mcptoon` back into mcptoon's own list is a fork bomb
        # (measured 2026-10-12). The shared guard must still apply here.
        payload = {"mcpServers": {
            "mcptoon": {"command": "python", "args": ["-m", "mcptoon", "serve"]},
            "real": {"command": "node", "args": ["srv.js"]},
        }}
        with self._fake_home(tmp_path, payload):
            found = discover_mod._scan_claude_code()
        kept = discover_mod._drop_self_entries(found)
        assert {f["name"] for f in kept} == {"real"}

    def test_a_missing_file_is_not_an_error(self, tmp_path):
        with patch.object(discover_mod, "_home", return_value=tmp_path):
            assert discover_mod._scan_claude_code() == []

    def test_a_corrupt_file_is_not_an_error(self, tmp_path):
        (tmp_path / ".claude.json").write_text("{not json", encoding="utf-8")
        with patch.object(discover_mod, "_home", return_value=tmp_path):
            assert discover_mod._scan_claude_code() == []

    def test_duplicate_env_keys_do_not_break_the_scan(self, tmp_path):
        # The real file carries `NO_PROXY` and `no_proxy`. json.loads keeps the
        # last one; what matters is that the scan does not raise.
        raw = ('{"NO_PROXY": "a", "no_proxy": "b", '
               '"mcpServers": {"x": {"command": "node", "args": ["s.js"]}}}')
        (tmp_path / ".claude.json").write_text(raw, encoding="utf-8")
        with patch.object(discover_mod, "_home", return_value=tmp_path):
            found = discover_mod._scan_claude_code()
        assert [f["name"] for f in found] == ["x"]

    def test_import_can_name_the_client(self):
        # `mcptoon import --from claude-code` must resolve to the scanner.
        assert discover_mod.IMPORT_CLIENT_ALIASES.get("claude-code") == "claude-code"
        assert discover_mod._CLIENT_SCANNERS.get("claude-code") == "_scan_claude_code"

    def test_auto_discover_includes_claude_code_findings(self, tmp_path):
        payload = {"mcpServers": {
            "from-cc-only": {"command": "node", "args": ["only.js"]},
        }}
        with self._fake_home(tmp_path, payload), \
             patch.object(discover_mod, "_scan_claude_desktop", return_value=[]), \
             patch.object(discover_mod, "_scan_cursor", return_value=[]), \
             patch.object(discover_mod, "_scan_cline", return_value=[]), \
             patch.object(discover_mod, "_scan_windsurf", return_value=[]):
            result = discover_mod.auto_discover(
                detect_env=False, detect_local=False, probe_network=False)
        assert "from-cc-only" in result.servers


class TestNonInteractiveTakeoverWarning:
    """The agent-driven install path must not end in the most expensive state.

    Superseded 2026-12-09 by "ask once and remember" (see
    `TestTakeoverIsAskedOnceAndRemembered`): warning about the cost and doing
    nothing was still delivering the cost. What survives here is the
    requirement that the subtraction is listed and the undo is named, and that
    a caller who said no is left alone.
    """

    def test_the_non_tty_path_names_the_plan_and_the_undo(self):
        src = inspect.getsource(cli_mod._maybe_offer_takeover)
        assert "asked only" in src, (
            "the message must say the question is asked once, not left open")
        assert "mcptoon restore" in src, "the undo must be named next to the risk"

    def test_no_offer_when_there_is_nothing_to_take_over(self):
        # An empty plan must stay silent — otherwise every fresh install with no
        # upstream entries prints a cost warning that does not apply.
        buf = io.StringIO()
        with patch("mcptoon.sync.takeover_plan", return_value=[]), \
             patch("sys.stdin.isatty", return_value=False), \
             contextlib.redirect_stdout(buf):
            cli_mod._maybe_offer_takeover([], "auto")
        assert buf.getvalue() == ""

    def test_dry_run_never_warns(self):
        buf = io.StringIO()
        with patch("mcptoon.sync.takeover_plan",
                   return_value=[{"agent_name": "X", "servers": ["a"]}]), \
             patch("sys.stdin.isatty", return_value=False), \
             contextlib.redirect_stdout(buf):
            cli_mod._maybe_offer_takeover(["--dry"], "auto")
        assert buf.getvalue() == ""


class TestPreAnsweredTakeover:
    """`--yes` is the caller answering the prompt in advance.

    Measured 2026-12-09: `quickstart --yes` was in the accepted flag set
    (`cli.py` parser) but `_maybe_offer_takeover` never read it, so a scripted
    install printed a warning it could not act on and landed on the alongside
    mount — the exact state the offer exists to prevent. Write Consent wants a
    subtraction "listed and confirmed once"; a typed `--yes` is that
    confirmation, so it must apply.
    """

    _PLAN = [{"agent_name": "Claude Code", "servers": ["rea", "fetch"]}]

    def _call(self, rest, isatty=False, plan=None):
        called = []
        buf = io.StringIO()
        with patch("mcptoon.sync.takeover_plan",
                   return_value=self._PLAN if plan is None else plan), \
             patch.object(cli_mod, "_cmd_sync",
                          side_effect=lambda a, f: called.append(a)), \
             patch("sys.stdin.isatty", return_value=isatty), \
             contextlib.redirect_stdout(buf):
            cli_mod._maybe_offer_takeover(rest, "auto")
        return buf.getvalue(), called

    def test_yes_applies_the_takeover(self):
        out, called = self._call(["--yes"])
        assert called == [["--takeover", "--yes"]], (
            "--yes must reach sync; printing advice instead is the defect")
        assert "Reversible" in out

    def test_yes_still_lists_what_it_removes(self):
        # "listed" is half of the Write Consent requirement, and for a scripted
        # run the log is the only record the subtraction will ever have.
        out, _ = self._call(["--yes"])
        assert "Claude Code" in out
        assert "rea" in out and "fetch" in out

    def test_yes_beats_the_missing_tty(self):
        # The whole point: a non-tty caller that said yes must not be treated
        # as a caller that said nothing.
        out, called = self._call(["--yes"], isatty=False)
        assert called == [["--takeover", "--yes"]]
        assert "Not asking" not in out

    def test_dry_still_wins_over_yes(self):
        # `--dry` refuses the action itself, not just the prompt.
        out, called = self._call(["--yes", "--dry"])
        assert called == [] and out == ""

    def test_no_self_still_wins_over_yes(self):
        # `--no-self` means "servers only, no gateway" — takeover is the
        # opposite of that request.
        out, called = self._call(["--yes", "--no-self"])
        assert called == [] and out == ""

    def test_yes_with_nothing_to_take_over_is_silent(self):
        # No plan means no subtraction; there is nothing for a yes to authorise.
        out, called = self._call(["--yes"], plan=[])
        assert called == [] and out == ""

    def test_machine_format_still_silent(self):
        called = []
        buf = io.StringIO()
        with patch("mcptoon.sync.takeover_plan", return_value=self._PLAN), \
             patch.object(cli_mod, "_cmd_sync",
                          side_effect=lambda a, f: called.append(a)), \
             patch("sys.stdin.isatty", return_value=False), \
             contextlib.redirect_stdout(buf):
            cli_mod._maybe_offer_takeover(["--yes"], "json")
        assert called == [] and buf.getvalue() == ""


class TestTheProgramTellsTheUserAboutYes:
    """Fixing the docs is not enough — the program's own surfaces must agree.

    Measured 2026-12-09, right after README/skill moved to `quickstart --yes`:
    `quickstart --help` did not list `--yes` at all, and `quickstart --dry`
    ended with `mcptoon quickstart  # write config + celebrate`. Both are
    places a user reads *before* typing, so the doc change was invisible on
    the exact path it was meant to fix.
    """

    def test_help_lists_yes(self):
        # `--help` renders the docstring, and `_command_flags` mines it for long
        # options — so a missing `--yes` line means it is missing from both.
        src = inspect.getsource(cli_mod._cmd_quickstart)
        assert "--yes" in src, (
            "quickstart --help reads the docstring; --yes must be documented there")
        flags = cli_mod._command_flags("quickstart")
        assert "--yes" in flags, f"--yes missing from the Options line: {flags}"

    def test_dry_next_step_passes_yes(self):
        # The --dry epilogue is the copy-me line. It must not send a reader back
        # to the bare command that stops at the alongside mount.
        src = inspect.getsource(cli_mod._cmd_quickstart)
        assert "mcptoon quickstart --yes" in src, (
            "the --dry Next-steps block must recommend --yes, not the bare command")


class TestDoctorStrictFailsWhenNothingIsSaved:
    """`--strict` turns "healthy but saving nothing" into a non-zero exit.

    Why opt-in: plain `doctor` already has a contract (exit 1 = a server is
    broken) and `mcptoon doctor && deploy` is a real pattern, so promoting the
    warning by default would break working scripts. A CI that needs "and it
    must actually save" asks for it.

    Exit 2 rather than 1 keeps the two failures apart: 1 = something is broken,
    2 = everything works and the install still is not doing its job.
    """

    _TOOLS = {"good": [{"name": "a"}]}

    def _run(self, tmp_path, delivery_mode, strict, direct_entries=39):
        code = 0
        buf = io.StringIO()
        config_file = tmp_path / "config.json"
        config_file.write_text("{}", encoding="utf-8")
        with patch.object(cfg, "CONFIG_FILE", config_file), \
             patch.object(cfg, "CACHE_DIR", tmp_path / "cache"), \
             patch.object(cfg, "load_config",
                          return_value={"good": {"transport": "stdio"}}), \
             patch.object(cfg, "has_config_file", return_value=True), \
             patch.object(manifest_mod, "get_server_tools",
                          return_value=[{"name": "a"}]), \
             patch("mcptoon.footer.current_mode", return_value=delivery_mode), \
             patch("mcptoon.mode.detect",
                   return_value={"mode": delivery_mode,
                                 "direct_entries": direct_entries}), \
             patch.dict(os.environ, {"MCPTOON_NO_STAR_HINT": "1", "CI": ""}), \
             contextlib.redirect_stdout(buf):
            try:
                _cmd_doctor(["--strict"] if strict else [])
            except SystemExit as e:
                code = e.code or 0
        return code, buf.getvalue()

    def test_strict_fails_on_serve_alongside(self, tmp_path):
        code, out = self._run(tmp_path, "serve-alongside", strict=True)
        assert code == 2, f"expected 2, got {code}"
        assert "nothing is saved yet" in out

    def test_strict_fails_on_direct(self, tmp_path):
        code, _ = self._run(tmp_path, "direct", strict=True)
        assert code == 2

    def test_strict_passes_when_actually_saving(self, tmp_path):
        for mode in ("serve", "cli"):
            code, _ = self._run(tmp_path, mode, strict=True)
            assert code == 0, f"{mode} saves; --strict must not fail it"

    def test_plain_doctor_keeps_exiting_zero(self, tmp_path):
        # The old contract must not change: without --strict, a no-saving
        # install is still exit 0.
        for mode in ("serve-alongside", "direct"):
            code, _ = self._run(tmp_path, mode, strict=False)
            assert code == 0, f"{mode} without --strict must stay 0"

    def test_strict_is_a_known_flag(self):
        # `--strict` must be accepted by the flag gate, or it never reaches the
        # handler (measured 2026-12-09: the first attempt was rejected with
        # "unknown option '--strict'").
        assert "--strict" in cli_mod.KNOWN_FLAGS
        assert "--strict" in cli_mod._command_flags("doctor")

    def test_json_reports_saving_separately_from_ok(self, tmp_path):
        # `ok` cannot express this: every server can be healthy while the
        # install delivers nothing. A script reading only `ok` would ship it.
        import json as _json
        buf = io.StringIO()
        config_file = tmp_path / "config.json"
        config_file.write_text("{}", encoding="utf-8")
        with patch.object(cfg, "CONFIG_FILE", config_file), \
             patch.object(cfg, "CACHE_DIR", tmp_path / "cache"), \
             patch.object(cfg, "load_config",
                          return_value={"good": {"transport": "stdio"}}), \
             patch.object(cfg, "has_config_file", return_value=True), \
             patch.object(manifest_mod, "get_server_tools",
                          return_value=[{"name": "a"}]), \
             patch("mcptoon.footer.current_mode", return_value="serve-alongside"), \
             patch("mcptoon.mode.detect",
                   return_value={"mode": "serve-alongside", "direct_entries": 5}), \
             patch.dict(os.environ, {"MCPTOON_NO_STAR_HINT": "1", "CI": ""}), \
             contextlib.redirect_stdout(buf):
            try:
                _cmd_doctor([], json_mode=True)
            except SystemExit:
                pass
        data = _json.loads(buf.getvalue())
        assert data["ok"] is True, "servers are fine"
        assert data["saving"] is False, "but nothing is saved"
        assert data["savings_gap"], "the gap must be named, not just flagged"


class TestRestoreSaysWhatItCosts:
    """The undo's result is "back to paying full price" — say so.

    Measured 2026-12-09: `mcptoon restore` ended with "Re-run `mcptoon quickstart`
    to re-register the gateway when you want mcptoon on again", which reads as a
    neutral state. It is the most expensive one: every agent loads the full
    catalog again. The same defect as `doctor`'s "All good!" on a no-saving
    machine, one screen later.
    """

    def test_restore_message_names_the_cost(self):
        src = inspect.getsource(cli_mod._cmd_restore)
        assert "nothing is being saved" in src, (
            "restore must say the machine is back to loading the full catalog")
        assert "quickstart --yes" in src, (
            "the way back on must be the form that works from a script")


class TestFailedOperationsExitNonZero:
    """A command that failed must not exit 0 (audited 2026-12-09).

    Six defects of this shape were found in one pass over `_cmd_install` and
    `_cmd_serve`. They are one bug wearing different clothes: the code renders
    an error and then returns normally, so a script or an agent reads success.
    Two of them were reproduced against a real command before being fixed.
    """

    def test_install_npm_failure_exits_1(self):
        # Reproduced: `install testfail --npm <nonexistent>` printed the
        # VERIFY_FAILED envelope and exited 0.
        src = inspect.getsource(cli_mod._cmd_install)
        npm_branch = src.split("if npm_pkg:", 1)[1].split("if pip_pkg:", 1)[0]
        assert "is_error(result)" in npm_branch and "sys.exit(1)" in npm_branch, (
            "the --npm branch must exit non-zero when the install failed")

    def test_install_pip_failure_exits_1(self):
        src = inspect.getsource(cli_mod._cmd_install)
        pip_branch = src.split("if pip_pkg:", 1)[1].split("if server_name and", 1)[0]
        assert "is_error(result)" in pip_branch and "sys.exit(1)" in pip_branch

    def test_install_remove_failure_exits_1(self):
        # `remove_installed` returns NOT_FOUND; the standalone `remove`
        # command already exits 1 for the identical state.
        src = inspect.getsource(cli_mod._cmd_install)
        remove_branch = src.split("if do_remove:", 1)[1].split("if do_search:", 1)[0]
        assert "is_error(result)" in remove_branch and "sys.exit(1)" in remove_branch

    def test_install_name_miss_exits_1(self):
        # The same sentence ("No MCP server found") used to exit 0 with a ❌ on
        # one path and 1 without it on another.
        src = inspect.getsource(cli_mod._cmd_install)
        miss = src.split("No MCP server found matching", 1)[1][:400]
        assert "sys.exit(1)" in miss, (
            "a registry miss must exit non-zero, like the --search path does")

    def test_install_dry_is_rejected_where_it_is_not_implemented(self):
        # `--dry` was accepted for every install path but only honoured for
        # --pack, so `install x --npm p --dry` really installed while the user
        # believed they were previewing.
        src = inspect.getsource(cli_mod._cmd_install)
        assert "only implemented for --pack" in src
        assert "sys.exit(2)" in src, (
            "an unimplemented --dry must fail loudly, never install silently")


class TestServeStatusSeesAutostart:
    """`--install-autostart` runs a foreground serve with no pid file.

    So `--status` and `--stop`, which read the pid file, both said "not
    running" while the process was in fact listening — and exited 0.
    """

    def test_autostart_probe_exists(self):
        from mcptoon import serve as serve_mod
        assert hasattr(serve_mod, "_autostart_registered"), (
            "status/stop need a way to see an autostart instance")

    def test_status_names_autostart_instead_of_denying_it(self):
        from mcptoon import serve as serve_mod
        src = inspect.getsource(serve_mod._background_status)
        assert "_autostart_registered" in src
        assert "via autostart" in src

    def test_stop_points_at_the_door_that_works(self):
        from mcptoon import serve as serve_mod
        src = inspect.getsource(serve_mod._background_stop)
        assert "_autostart_registered" in src
        assert "--uninstall-autostart" in src
        # And it must not report success for something it did not stop.
        stop_src = src.split("if _autostart_registered():", 1)[1][:300]
        assert "return 1" in stop_src

    def test_uninstall_distinguishes_missing_from_failed(self):
        from mcptoon import serve as serve_mod
        src = inspect.getsource(serve_mod._uninstall_autostart)
        assert "_autostart_registered" in src, (
            "a failed removal must be told apart from nothing-to-remove")
        assert "still registered" in src
        assert "return 1" in src


class TestTakeoverIsAskedOnceAndRemembered:
    """Write Consent says "confirmed once" — this pins what "once" means.

    The rule (CONTEXT.md, 2026-12-09): no marker + non-interactive -> take over
    once and record it; a recorded decline is never overruled; `--no-self` and
    MCPTOON_NO_TAKEOVER_OFFER record a decline; EOF records nothing (no answer
    is not a "no").
    """

    _PLAN = [{"agent_name": "Claude Desktop", "servers": ["fetch"],
              "path": "C:/x/claude_desktop_config.json"}]

    def _run(self, tmp_path, rest, isatty=False, env=None):
        called = []
        buf = io.StringIO()
        marker = tmp_path / "takeover-consent.json"
        patches = [
            patch("mcptoon.sync.takeover_plan", return_value=self._PLAN),
            patch.object(cli_mod, "_cmd_sync",
                         side_effect=lambda a, f: called.append(a)),
            patch("sys.stdin.isatty", return_value=isatty),
            patch.object(cfg, "TAKEOVER_CONSENT_FILE", marker),
        ]
        with contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            if env:
                stack.enter_context(patch.dict(os.environ, env))
            with contextlib.redirect_stdout(buf):
                cli_mod._maybe_offer_takeover(rest, "auto")
        return buf.getvalue(), called, marker

    def test_non_tty_takes_over_once(self, tmp_path):
        out, called, marker = self._run(tmp_path, [])
        assert called == [["--takeover", "--yes"]], (
            "a caller with no terminal must not be left in the most expensive state")
        assert json.loads(marker.read_text())["takeover"] == "accepted"

    def test_it_lists_what_it_removes(self, tmp_path):
        out, _, _ = self._run(tmp_path, [])
        assert "Claude Desktop" in out and "fetch" in out
        assert "restore" in out, "the undo must be named next to the subtraction"

    def test_a_second_run_does_not_ask_again(self, tmp_path):
        self._run(tmp_path, [])
        out, called, _ = self._run(tmp_path, [])
        assert called == [["--takeover", "--yes"]], "the recorded consent is acted on"
        assert "already confirmed" in out
        assert "No terminal to ask in" not in out, "it must not claim to be asking again"

    def test_no_self_records_a_decline(self, tmp_path):
        out, called, marker = self._run(tmp_path, ["--no-self"])
        assert called == []
        assert json.loads(marker.read_text())["takeover"] == "declined"

    def test_env_opt_out_records_a_decline(self, tmp_path):
        out, called, marker = self._run(
            tmp_path, [], env={"MCPTOON_NO_TAKEOVER_OFFER": "1"})
        assert called == []
        assert json.loads(marker.read_text())["takeover"] == "declined"

    def test_a_decline_is_never_overruled(self, tmp_path):
        marker = tmp_path / "takeover-consent.json"
        marker.write_text('{"takeover": "declined"}', encoding="utf-8")
        out, called, _ = self._run(tmp_path, [])
        assert called == [], "a recorded 'no' must not be silently reversed"
        assert out == "", "and it must not nag either"

    def test_yes_records_acceptance(self, tmp_path):
        out, called, marker = self._run(tmp_path, ["--yes"])
        assert called == [["--takeover", "--yes"]]
        assert json.loads(marker.read_text())["takeover"] == "accepted"

    def test_dry_never_records_anything(self, tmp_path):
        out, called, marker = self._run(tmp_path, ["--dry"])
        assert called == []
        assert not marker.exists(), "a preview must not answer the question"

    def test_a_corrupt_marker_reads_as_never_answered(self, tmp_path):
        marker = tmp_path / "takeover-consent.json"
        marker.write_text("{not json", encoding="utf-8")
        out, called, _ = self._run(tmp_path, [])
        assert called == [["--takeover", "--yes"]], (
            "a broken marker must fall back to the pre-existing behaviour, "
            "not crash and not block onboarding")


class TestEofIsNotADecline:
    """`input()` hitting EOF must leave the question open.

    Windows reports a piped stdin as a tty, so a scripted run reaches the prompt
    and raises EOFError. Recording "declined" there would turn one piped run
    into a permanent refusal the user never gave (measured 2026-12-09).
    """

    def test_eof_writes_no_marker(self, tmp_path):
        marker = tmp_path / "takeover-consent.json"
        called = []
        buf = io.StringIO()
        with patch("mcptoon.sync.takeover_plan",
                   return_value=[{"agent_name": "X", "servers": ["a"],
                                  "path": "C:/x.json"}]), \
             patch.object(cli_mod, "_cmd_sync",
                          side_effect=lambda a, f: called.append(a)), \
             patch("sys.stdin.isatty", return_value=True), \
             patch.object(cfg, "TAKEOVER_CONSENT_FILE", marker), \
             patch("builtins.input", side_effect=EOFError), \
             contextlib.redirect_stdout(buf):
            cli_mod._maybe_offer_takeover([], "auto")
        assert called == []
        assert not marker.exists(), (
            "no answer is not a 'no': recording it would be permanent")


class TestStatuslineAndFooterAgree:
    """One machine state must not have two verdicts.

    Measured 2026-12-09: on a `serve-alongside` machine, `statusline` printed
    "not taken over ... no saving" while `footer` printed "CLI route · saves
    N/turn" — for the same reader. `footer` has consulted `caller_can_shell()`
    since 2026-11-11 (a shell reader is already on the cheapest route; the "not
    saving" verdict is about the OTHER hosts). The badge never did.
    """

    _D = {"mode": "serve-alongside", "tokens_full": 12000, "tools": 40,
          "calls": 5, "calls_recorded": 5, "direct_entries": 3, "servers": 10,
          "gateway_registered": True}

    def _badge(self, shell):
        # `statusline` reads the mode from `detect()` and the token figures from
        # `_figures()`; both must be pinned, or the figures come from whatever
        # cache the developer's machine happens to hold. The reader type goes
        # through its own seam because the suite's conftest pins `detect_host()`
        # to `{"shell": None}` globally.
        from mcptoon import mode as mode_mod
        with patch.object(mode_mod, "detect", return_value=self._D), \
             patch.object(mode_mod, "_figures",
                          return_value={"tokens_full": 12000, "tools": 40,
                                        "calls_recorded": 5}), \
             patch.object(mode_mod, "_exposed", return_value=None), \
             patch.object(mode_mod, "_statusline_shell_reader",
                          return_value=shell):
            return mode_mod.statusline("en")

    def _footer(self, shell):
        from mcptoon import footer as footer_mod
        with patch.object(footer_mod, "current_mode",
                          return_value="serve-alongside"), \
             patch.object(footer_mod, "caller_can_shell", return_value=shell), \
             patch.object(footer_mod, "facts",
                          return_value={"tokens_full": 12000, "tools": 40}):
            return footer_mod.block(lng="en").splitlines()[0]

    def test_a_shell_reader_is_not_told_it_is_not_saving(self):
        out = self._badge(True)
        assert "no saving" not in out, (
            "a shell reader is on the cheapest route; 'no saving' is a claim "
            "about the other hosts, and footer does not make it to this reader")
        assert "resident" in out.lower(), "it should credit the zero-resident fact"

    def test_a_gui_reader_is_still_told_the_truth(self):
        out = self._badge(False)
        assert "no saving" in out, (
            "a host that cannot run a shell really is loading the full catalog")

    def test_both_surfaces_agree_for_the_same_reader(self):
        # The invariant, stated once: whatever the reader, the badge and the
        # footer must not contradict each other about whether THIS reader saves.
        for shell in (True, False):
            badge = self._badge(shell)
            line = self._footer(shell)
            assert ("no saving" not in badge) == ("no saving" not in line), (
                f"shell={shell}: badge={badge!r} footer={line!r} disagree on "
                "whether this reader is saving")


class TestFreshMachineNeverSeesTheAlarm:
    """On a machine that had no direct entries, `quickstart` used to alarm.

    Measured 2026-12-10 on a clean install with an empty Claude Desktop config:
    133 lines of output, a red "⚠ mcptoon is not saving tokens yet" at line 78,
    and "✓ Mode: serve — saving is on" at line 133. The alarm was true of the
    intermediate state (sync writes the discovered servers as direct entries) and
    false of the outcome (takeover removes them again) — the user reads the alarm
    and stops reading.

    Mechanism: `takeover_plan()` is consulted *before* the sync. Empty plan means
    nothing pre-existing to subtract, so there is no consent to obtain and no
    reason to write the expensive shape at all — sync runs with takeover=True and
    the gateway is the only entry from the first second.
    """

    def _run(self, plan):
        import contextlib
        import io
        import mcptoon.cli as cli_mod
        from mcptoon import config as cfg_mod
        from mcptoon import discover as disc_mod
        from mcptoon import manifest as manifest_mod
        from mcptoon import sync as sync_mod

        class _R:
            count = 2
            servers = {"fetch": {"transport": "stdio"}, "time": {"transport": "stdio"}}
            sources = {"fetch": ["local"], "time": ["local"]}
            reasons = {"fetch": "zero-config", "time": "zero-config"}

            def summary(self):
                return "Discovered 2 MCP server(s):"

        buf = io.StringIO()
        with patch.object(disc_mod, "auto_discover", return_value=_R()), \
             patch.object(cfg_mod, "merge_servers", return_value=(2, 0, [])), \
             patch.object(cfg_mod, "save_config"), \
             patch.object(cfg_mod, "has_config_file", return_value=False), \
             patch.object(cfg_mod, "takeover_consent", return_value="accepted"), \
             patch.object(sync_mod, "takeover_plan", return_value=plan), \
             patch.object(sync_mod, "sync_to_all", return_value=[]) as sync_mock, \
             patch.object(sync_mod, "format_sync_report", return_value=""), \
             patch.object(manifest_mod, "get_manifest",
                          side_effect=RuntimeError("no servers running")), \
             patch.object(cli_mod, "_cmd_sync"):
            with contextlib.redirect_stdout(buf):
                cli_mod._cmd_quickstart([])
        return buf.getvalue(), sync_mock

    def test_an_empty_plan_is_wired_straight_to_the_gateway(self):
        out, sync_mock = self._run([])
        kwargs = sync_mock.call_args.kwargs
        assert kwargs.get("takeover") is True, (
            "with nothing pre-existing to subtract there is no consent to obtain; "
            "writing the direct entries first only to remove them is the bug")
        assert "not saving tokens yet" not in out

    def test_pre_existing_entries_still_get_the_consent_flow(self):
        plan = [{"agent_id": "claude-desktop", "agent_name": "Claude Desktop",
                 "path": "/tmp/c.json", "servers": ["fetch", "time"]}]
        out, sync_mock = self._run(plan)
        kwargs = sync_mock.call_args.kwargs
        assert kwargs.get("takeover") is False, (
            "a machine that already had direct entries must still be asked before "
            "they are removed")

# search-first: 搜过=本仓 tests/test_discover.py 候选=无 结论=自建 理由=钉住 uv 写不了时自动重定向到可写目录的行为,防止回归
"""`uvx` must work on machines where uv's default directories are not writable.

Measured 2026-12-10 on an interpreter that could not write %TEMP%: fetch, time and
git all failed with `Failed to install … os error 5`, so the first `doctor` a new
user ran showed a wall of red crosses about servers mcptoon had recommended.

uv has four independent roots and each fails separately — redirecting only the
cache let `uvx --help` pass and still killed the server on
`AppData/Roaming/uv/tools/.lock`. Redirecting *every* root into one writable
folder made the same server answer an MCP handshake.

Second finding from the same probe: the redirect target must be **created**. uv
does not create its own TEMP/TMP root, so pointing TEMP at a non-existent
directory fails as `os error 3 系统找不到指定的路径` at a `.tmpXXXX` path.
"""

import os

from mcptoon import discover as discover_mod


class TestUvRedirectOnlyWhenNeeded:
    def test_nothing_is_stamped_when_the_default_dirs_are_writable(self, tmp_path,
                                                                  monkeypatch):
        """The common case must add no `env` block to anyone's config."""
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
        monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
        (tmp_path / "local" / "uv").mkdir(parents=True)
        (tmp_path / "roaming" / "uv").mkdir(parents=True)
        monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
        assert discover_mod._uv_writable_env() == {}

    def test_a_read_only_default_dir_produces_a_redirect(self, tmp_path,
                                                         monkeypatch):
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
        monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
        # "uv" as a *file* where a directory should be: cannot be written into.
        (tmp_path / "local").mkdir()
        (tmp_path / "local" / "uv").write_text("not a dir", encoding="utf-8")
        (tmp_path / "roaming" / "uv").mkdir(parents=True)
        monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
        (tmp_path / "home").mkdir()

        env = discover_mod._uv_writable_env()
        assert env, "an unwritable default must produce a redirect"
        for key in ("UV_CACHE_DIR", "UV_TOOL_DIR", "UV_TOOL_BIN_DIR",
                    "UV_PYTHON_INSTALL_DIR", "TMPDIR", "TMP", "TEMP"):
            assert key in env, f"{key} missing; uv fails on each root separately"

    def test_every_redirected_directory_exists(self, tmp_path, monkeypatch):
        """uv does not create its TEMP root — a missing one is `os error 3`."""
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
        monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
        (tmp_path / "local").mkdir()
        (tmp_path / "local" / "uv").write_text("x", encoding="utf-8")
        (tmp_path / "roaming" / "uv").mkdir(parents=True)
        monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
        (tmp_path / "home").mkdir()

        env = discover_mod._uv_writable_env()
        assert env
        for value in env.values():
            assert os.path.isdir(value), (
                f"{value} must exist before uv is pointed at it")

    def test_the_uvx_rows_carry_the_env_when_a_redirect_is_needed(self, monkeypatch):
        redirect = {"TEMP": "/somewhere/writable"}
        monkeypatch.setattr(discover_mod, "_uv_writable_env", lambda: redirect)
        monkeypatch.setattr(discover_mod, "_which",
                            lambda c: c if c in ("uvx", "git") else None)
        monkeypatch.setattr(discover_mod, "_in_git_repo", lambda: True)
        monkeypatch.setattr(discover_mod, "_resolve_local_module", lambda m: None)

        rows = discover_mod._detect_local_tools()
        uvx_rows = [r for r in rows if str(r["config"]["command"][0]).endswith("uvx")]
        assert uvx_rows, "expected uvx rows to be offered"
        for row in uvx_rows:
            assert row["config"].get("env") == redirect, (
                f"{row['name']} launches via uvx but carries no redirect")

    def test_a_local_module_entry_does_not_get_a_useless_env(self, monkeypatch):
        """`python -m pkg` never invokes uv, so stamping env there is noise."""
        monkeypatch.setattr(discover_mod, "_uv_writable_env",
                            lambda: {"TEMP": "/somewhere"})
        monkeypatch.setattr(discover_mod, "_which",
                            lambda c: c if c in ("uvx", "git") else None)
        monkeypatch.setattr(discover_mod, "_in_git_repo", lambda: True)
        monkeypatch.setattr(discover_mod, "_resolve_local_module",
                            lambda m: ["python", "-m", m])

        rows = discover_mod._detect_local_tools()
        for row in rows:
            if "uvx" not in str(row["config"]["command"]):
                assert "env" not in row["config"], (
                    f"{row['name']} does not use uvx but got an env block")

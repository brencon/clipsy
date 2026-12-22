import importlib.util
import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

_SCRIPT = Path(__file__).parent.parent / "scripts" / "update_homebrew_formula.py"
_spec = importlib.util.spec_from_file_location("update_homebrew_formula", _SCRIPT)
uhf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uhf)

SHA_OLD = "a" * 64
SHA_NEW = "b" * 64

FORMULA = f'''class Clipsy < Formula
  include Language::Python::Virtualenv

  desc "Lightweight clipboard history manager for macOS"
  homepage "https://github.com/brencon/clipsy"
  url "https://files.pythonhosted.org/packages/old/clipsy-1.0.0.tar.gz"
  sha256 "{SHA_OLD}"
  license "MIT"

  depends_on :macos
  depends_on "python@3.13"

  resource "rumps" do
    url "https://files.pythonhosted.org/packages/old/rumps-0.3.0.tar.gz"
    sha256 "{SHA_OLD}"
  end

  resource "pyobjc-core" do
    url "https://files.pythonhosted.org/packages/old/pyobjc_core-12.1.tar.gz"
    sha256 "{SHA_OLD}"
  end

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "clipsy", shell_output("#{{bin}}/clipsy --help 2>&1").downcase
  end
end
'''

NEW_RESOURCES = [
    ("rumps", "https://x/rumps-0.4.0.tar.gz", SHA_NEW),
    ("pyobjc-framework-Quartz", "https://x/pyobjc_framework_quartz-13.1.tar.gz", SHA_NEW),
    ("pyobjc-core", "https://x/pyobjc_core-13.1.tar.gz", SHA_NEW),
]


class TestUpdateFormula:
    def test_rewrites_url_sha_python_and_resources(self):
        out = uhf.update_formula(FORMULA, "https://x/clipsy-1.10.1.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)

        assert '  url "https://x/clipsy-1.10.1.tar.gz"\n  sha256 "' + SHA_NEW + '"' in out
        assert '  depends_on "python@3.14"' in out
        assert "python@3.13" not in out
        assert "old/" not in out
        names = [line.split('"')[1] for line in out.splitlines() if line.startswith('  resource "')]
        assert names == ["pyobjc-core", "pyobjc-framework-Quartz", "rumps"]

    def test_keeps_everything_else(self):
        out = uhf.update_formula(FORMULA, "https://x/c.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)

        for line in ['  license "MIT"', "  depends_on :macos", "  def install", "  test do", "end"]:
            assert line in out
        assert out.endswith("end\n")
        assert "  end\n\n  def install\n" in out

    def test_idempotent(self):
        once = uhf.update_formula(FORMULA, "https://x/c.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)
        twice = uhf.update_formula(once, "https://x/c.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)
        assert once == twice

    def test_resource_urls_are_not_mistaken_for_top_level(self):
        out = uhf.update_formula(FORMULA, "https://x/c.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)
        assert out.count('\n  url "') == 1
        assert out.count('\n    url "') == 3

    @pytest.mark.parametrize(
        ("broken", "label"),
        [
            (FORMULA.replace('  depends_on "python@3.13"\n', ""), "python@"),
            (FORMULA.replace("  def install\n", "  def install_it\n"), "def install"),
        ],
    )
    def test_refuses_unexpected_layout(self, broken, label):
        with pytest.raises(SystemExit, match=label):
            uhf.update_formula(broken, "https://x/c.tar.gz", SHA_NEW, "3.14", NEW_RESOURCES)


class TestRenderResources:
    def test_empty(self):
        assert uhf.render_resources([]) == ""

    def test_sorted_case_insensitively(self):
        out = uhf.render_resources([("b", "u", SHA_NEW), ("A", "u", SHA_NEW)])
        assert out.index('"A"') < out.index('"b"')


def _pypi_response(name, urls):
    return io.BytesIO(json.dumps({"info": {"name": name}, "urls": urls}).encode())


class TestFetchSdist:
    def test_returns_canonical_name_url_and_sha(self):
        urls = [
            {"packagetype": "bdist_wheel", "url": "https://x/w.whl", "digests": {"sha256": "w"}},
            {"packagetype": "sdist", "url": "https://x/s.tar.gz", "digests": {"sha256": SHA_NEW}},
        ]
        with patch("urllib.request.urlopen", return_value=_pypi_response("pyobjc-framework-Cocoa", urls)) as get:
            assert uhf.fetch_sdist("pyobjc-framework-cocoa", "13.1") == (
                "pyobjc-framework-Cocoa",
                "https://x/s.tar.gz",
                SHA_NEW,
            )
        get.assert_called_once_with("https://pypi.org/pypi/pyobjc-framework-cocoa/13.1/json")

    def test_no_sdist_is_an_error(self):
        urls = [{"packagetype": "bdist_wheel", "url": "https://x/w.whl", "digests": {"sha256": "w"}}]
        with patch("urllib.request.urlopen", return_value=_pypi_response("x", urls)):
            with pytest.raises(SystemExit, match="no sdist"):
                uhf.fetch_sdist("x", "1.0")


class TestResolve:
    def test_parses_pip_report(self):
        report = {"install": [{"metadata": {"name": "clipsy", "version": "1.10.1"}},
                              {"metadata": {"name": "rumps", "version": "0.4.0"}}]}
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout=json.dumps(report))) as run:
            assert uhf.resolve("clipsy==1.10.1") == [("clipsy", "1.10.1"), ("rumps", "0.4.0")]

        cmd = run.call_args[0][0]
        assert cmd[:3] == [sys.executable, "-m", "pip"]
        assert "--dry-run" in cmd and "--report" in cmd and cmd[-1] == "clipsy==1.10.1"
        assert "--no-cache-dir" in cmd

    def test_retries_until_the_release_is_in_the_index(self, capsys):
        report = {"install": [{"metadata": {"name": "clipsy", "version": "1.10.4"}}]}
        missing = MagicMock(returncode=1, stdout="", stderr="ERROR: No matching distribution found for clipsy==1.10.4")
        found = MagicMock(returncode=0, stdout=json.dumps(report), stderr="")
        with patch("subprocess.run", side_effect=[missing, missing, found]) as run, \
                patch.object(uhf.time, "sleep") as sleep:
            assert uhf.resolve("clipsy==1.10.4", delays=(10, 20, 30)) == [("clipsy", "1.10.4")]

        assert run.call_count == 3
        assert [c.args[0] for c in sleep.call_args_list] == [10, 20]
        err = capsys.readouterr().err
        assert "No matching distribution found" in err and "attempt 2" in err

    def test_gives_up_after_the_last_delay(self, capsys):
        missing = MagicMock(returncode=1, stdout="", stderr="ERROR: No matching distribution")
        with patch("subprocess.run", return_value=missing) as run, \
                patch.object(uhf.time, "sleep") as sleep, \
                pytest.raises(SystemExit, match="after 3 attempts"):
            uhf.resolve("clipsy==9.9.9", delays=(1, 2))

        assert run.call_count == 3
        assert sleep.call_count == 2
        assert "No matching distribution" in capsys.readouterr().err

    def test_default_delays_wait_long_enough(self):
        assert sum(uhf.RESOLVE_DELAYS) > 600


class TestMain:
    def test_end_to_end_with_stubs(self, tmp_path, capsys):
        formula = tmp_path / "clipsy.rb"
        formula.write_text(FORMULA)

        def fake_fetch(name, version):
            return name, f"https://x/{name}-{version}.tar.gz", SHA_NEW

        resolved = [("clipsy", "1.10.1"), ("pip", "26.0"), ("rumps", "0.4.0"), ("pyobjc-core", "13.1")]
        with patch.object(uhf, "fetch_sdist", side_effect=fake_fetch), patch.object(
            uhf, "resolve", return_value=resolved
        ):
            assert uhf.main(["--version", "1.10.1", "--formula", str(formula)]) == 0

        out = formula.read_text()
        assert '  url "https://x/clipsy-1.10.1.tar.gz"' in out
        assert f'  depends_on "python@{sys.version_info.major}.{sys.version_info.minor}"' in out
        names = [line.split('"')[1] for line in out.splitlines() if line.startswith('  resource "')]
        assert names == ["pyobjc-core", "rumps"]
        assert "resources: rumps, pyobjc-core" in capsys.readouterr().out

#!/usr/bin/env python3
"""Regenerate the Homebrew formula for a clipsy release.

Rewrites the formula's url, sha256, python@ dependency and every Python
resource. Resources are resolved by pip on the interpreter running this
script, so run it on macOS with the Python version the formula should use.

Usage:
    python scripts/update_homebrew_formula.py --version 1.10.1 --formula path/to/Formula/clipsy.rb
"""

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request

PYPI_JSON = "https://pypi.org/pypi/{name}/{version}/json"
NOT_RESOURCES = {"clipsy", "pip", "setuptools", "wheel"}
# Right after an upload, pip's index page can lag the JSON API. PyPI serves
# that page with max-age=600, so keep trying for a little over ten minutes.
RESOLVE_DELAYS = (10, 20, 30, 60, 60, 120, 120, 120, 120)

TOP_URL = re.compile(r'^  url "[^"]+"$', re.MULTILINE)
TOP_SHA = re.compile(r'^  sha256 "[0-9a-f]{64}"$', re.MULTILINE)
PYTHON_DEP = re.compile(r'^  depends_on "python@[0-9.]+"$', re.MULTILINE)
RESOURCE_BLOCK = re.compile(r'^  resource "[^"]+" do\n.*?^  end\n\n?', re.MULTILINE | re.DOTALL)
INSTALL = re.compile(r"^  def install$", re.MULTILINE)


def fetch_sdist(name: str, version: str) -> tuple[str, str, str]:
    """Return (canonical name, sdist url, sha256) for a PyPI release."""
    with urllib.request.urlopen(PYPI_JSON.format(name=name, version=version)) as resp:
        data = json.load(resp)
    sdists = [u for u in data["urls"] if u["packagetype"] == "sdist"]
    if not sdists:
        raise SystemExit(f"{name} {version} has no sdist on PyPI; Homebrew needs one")
    return data["info"]["name"], sdists[0]["url"], sdists[0]["digests"]["sha256"]


def resolve(requirement: str, delays: tuple[int, ...] = RESOLVE_DELAYS) -> list[tuple[str, str]]:
    """Resolve the full dependency set for ``requirement`` with pip, without installing.

    Retries after each delay in ``delays`` because a release just uploaded to
    PyPI may not be in pip's index yet. ``--no-cache-dir`` makes every attempt
    fetch the index again instead of reusing the first, stale copy. pip's
    error output is printed on every failure so the workflow log shows why.
    """
    cmd = [
        sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed",
        "--quiet", "--no-cache-dir", "--report", "-", requirement,
    ]
    for attempt, delay in enumerate((*delays, None), start=1):
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            return [
                (item["metadata"]["name"], item["metadata"]["version"])
                for item in json.loads(result.stdout)["install"]
            ]
        print(f"pip could not resolve {requirement} (attempt {attempt}):\n{result.stderr.strip()}", file=sys.stderr)
        if delay is None:
            raise SystemExit(f"gave up resolving {requirement} after {attempt} attempts")
        print(f"retrying in {delay} s", file=sys.stderr)
        time.sleep(delay)


def render_resources(resources: list[tuple[str, str, str]]) -> str:
    blocks = [
        f'  resource "{name}" do\n    url "{url}"\n    sha256 "{sha}"\n  end\n'
        for name, url, sha in sorted(resources, key=lambda r: r[0].lower())
    ]
    return "\n".join(blocks) + "\n" if blocks else ""


def update_formula(text: str, url: str, sha: str, python: str, resources: list[tuple[str, str, str]]) -> str:
    for pattern, label in ((TOP_URL, "url"), (TOP_SHA, "sha256"), (PYTHON_DEP, "python@"), (INSTALL, "def install")):
        if len(pattern.findall(text)) != 1:
            raise SystemExit(f"formula layout changed: expected exactly one top-level {label} line")
    text = TOP_URL.sub(f'  url "{url}"', text)
    text = TOP_SHA.sub(f'  sha256 "{sha}"', text)
    text = PYTHON_DEP.sub(f'  depends_on "python@{python}"', text)
    text = RESOURCE_BLOCK.sub("", text)
    return INSTALL.sub(render_resources(resources) + "  def install", text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True, help="clipsy version on PyPI")
    parser.add_argument("--formula", required=True, help="path to Formula/clipsy.rb")
    args = parser.parse_args(argv)

    _, url, sha = fetch_sdist("clipsy", args.version)
    resources = [
        fetch_sdist(name, version)
        for name, version in resolve(f"clipsy=={args.version}")
        if name.lower() not in NOT_RESOURCES
    ]
    python = f"{sys.version_info.major}.{sys.version_info.minor}"

    with open(args.formula) as f:
        text = f.read()
    with open(args.formula, "w") as f:
        f.write(update_formula(text, url, sha, python, resources))

    print(f"clipsy {args.version}, python@{python}, resources: " + ", ".join(r[0] for r in resources))
    return 0


if __name__ == "__main__":
    sys.exit(main())

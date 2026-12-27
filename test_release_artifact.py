"""The documented install line must point at an artifact that exists.

The gap this covers: these projects were published to GitHub with no
release, so the only install line anywhere was
`pip install git+https://github.com/hussain-alsaibai/<repo>.git`. That
form needs git, a clone and a build step before anything is importable -
three failure modes a visitor hits in the first minute.

The fix was to publish a wheel as a release asset and document
`pip install <release-asset-url>`. That works, but only as long as the
URL and the asset stay in step. The two drift silently:

- a version bump without a new release leaves the documented URL pointing
  at the previous version's asset (or 404s outright);
- a release deleted or renamed leaves the URL 404 while the README keeps
  advertising it.

Nothing in the test suite read the install line, so nothing failed. This
test reads it, and checks that it names this project's own repo, this
project's own current version, and a wheel filename whose version matches
what the package actually ships.

It runs offline. The network check is a separate, opt-in script
(`check_release_assets.py`) because CI should not depend on GitHub
availability to validate a README.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent

REPO_SLUG = "hussain-alsaibai"
PROJECT = REPO.name

# The wheel filename the release asset must have: <module>-<version>-py3-none-any.whl
WHEEL_RE = re.compile(
    r"^%s-(?P<version>[0-9]+\.[0-9]+\.[0-9]+)-py3-none-any\.whl$"
    % re.escape(PROJECT.replace("-", "_"))
)

# pip install <url> -- the URL of a release asset.
INSTALL_URL_RE = re.compile(
    r"https://github\.com/" + REPO_SLUG + "/" + PROJECT + r"/releases/download/(?P<tag>v[0-9]+\.[0-9]+\.[0-9]+)/(?P<asset>[^\s`\"']+\.whl)"
)


def _pyproject_version() -> str:
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    assert match, "pyproject.toml has no version field"
    return match.group(1)


class TestInstallLinePointsAtThisRelease(unittest.TestCase):
    """README.md and llms.txt must document a release asset of this version."""

    def setUp(self) -> None:
        self.version = _pyproject_version()
        self.tag = "v" + self.version

    def _files(self):
        yield "README.md"
        if (REPO / "llms.txt").exists():
            yield "llms.txt"

    def test_install_line_uses_a_release_asset(self) -> None:
        """At least one documented install path must be a release asset."""
        found = False
        for name in self._files():
            text = (REPO / name).read_text(encoding="utf-8")
            for match in INSTALL_URL_RE.finditer(text):
                found = True
                self.assertEqual(
                    match.group("tag"),
                    self.tag,
                    "%s documents install URL for %s but the package ships %s"
                    % (name, match.group("tag"), self.version),
                )
                wheel = WHEEL_RE.match(match.group("asset"))
                self.assertIsNotNone(
                    wheel,
                    "%s documents a non-wheel asset %r"
                    % (name, match.group("asset")),
                )
                self.assertEqual(
                    wheel.group("version"),
                    self.version,
                    "%s documents wheel %r but the package ships %s"
                    % (name, match.group("asset"), self.version),
                )
        self.assertTrue(
            found,
            "no install line points at a GitHub release asset; "
            "the documented install still requires git + a build step",
        )

    def test_install_line_does_not_point_at_another_project(self) -> None:
        """The URL must be ours, not a same-named package from PyPI."""
        for name in self._files():
            text = (REPO / name).read_text(encoding="utf-8")
            for url in re.findall(r"https://github\.com/[^/\s]+/[^/\s]+/releases/download/[^\s`\"']+", text):
                self.assertIn(
                    "/" + REPO_SLUG + "/",
                    url,
                    "%s points at an install URL on another account: %s" % (name, url),
                )


class TestGitInstallFallbackStillDocumented(unittest.TestCase):
    """The git form stays as a fallback, but never as the only option."""

    def test_git_fallback_present(self) -> None:
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "git+https://github.com/%s/%s.git" % (REPO_SLUG, PROJECT),
            readme,
            "README.md no longer documents the git fallback",
        )


if __name__ == "__main__":
    unittest.main()


"""Version surfaces must agree with the shipped version.

fast-cache's README badge said 0.8.0 and its llms.txt said 0.7.0 while the
package shipped 0.9.1. The llms.txt also claimed Python 3.10+ when
pyproject.toml, the README badge, and the CI matrix all said 3.8+ - so the
one file an agent reads was wrong about the interpreter floor as well as the
version.

Nothing failed, because the only version test compared pyproject.toml to the
module's __version__ - a check that can never fail once both are bumped
together. These assertions are on *contracts* (the badge names the current
version; llms.txt names the current version and the real Python floor) rather
than on literal version strings, so they keep working across future bumps.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYPROJECT = REPO / "pyproject.toml"


def _pyproject_version() -> str:
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    assert match, "pyproject.toml has no version field"
    return match.group(1)


def _requires_python() -> str:
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(r'^requires-python\s*=\s*"([^"]+)"', text, re.M)
    assert match, "pyproject.toml has no requires-python field"
    return match.group(1)


def _minimum_python(spec: str) -> str:
    """Turn ">=3.8" into "3.8"."""
    match = re.search(r"([0-9]+\.[0-9]+)", spec)
    assert match, "cannot parse a minimum python from %r" % spec
    return match.group(1)


class TestReadmeVersionBadge(unittest.TestCase):
    def test_readme_badge_matches_shipped_version(self) -> None:
        version = _pyproject_version()
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        badges = re.findall(r"badge/version-([0-9]+\.[0-9]+\.[0-9]+)", readme)
        self.assertTrue(badges, "README.md has no shields.io version badge")
        self.assertIn(
            version,
            badges,
            "README badge says %s but the package ships %s"
            % (", ".join(sorted(set(badges))), version),
        )


class TestLlmsTxtVersion(unittest.TestCase):
    def test_llms_txt_advertises_the_shipped_version(self) -> None:
        version = _pyproject_version()
        text = (REPO / "llms.txt").read_text(encoding="utf-8")
        match = re.search(
            r"^-\s*\*\*Latest version:\*\*\s*([0-9]+\.[0-9]+\.[0-9]+)", text, re.M
        )
        self.assertIsNotNone(match, "llms.txt has no '**Latest version:**' line")
        self.assertEqual(
            match.group(1),
            version,
            "llms.txt says %s but the package ships %s" % (match.group(1), version),
        )

    def test_llms_txt_python_floor_matches_pyproject(self) -> None:
        """An agent reads llms.txt to decide if it can use the package."""
        floor = _minimum_python(_requires_python())
        text = (REPO / "llms.txt").read_text(encoding="utf-8")
        match = re.search(
            r"^-\s*\*\*Python:\*\*\s*([0-9]+\.[0-9]+)\+", text, re.M
        )
        self.assertIsNotNone(match, "llms.txt has no '**Python:**' line")
        self.assertEqual(
            match.group(1),
            floor,
            "llms.txt claims Python %s+ but pyproject requires %s"
            % (match.group(1), _requires_python()),
        )


class TestChangelogVersion(unittest.TestCase):
    def test_changelog_documents_the_shipped_version(self) -> None:
        version = _pyproject_version()
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(
            changelog,
            r"(?m)^## \[%s\]" % re.escape(version),
            "CHANGELOG.md has no ## [%s] entry" % version,
        )


if __name__ == "__main__":
    unittest.main()

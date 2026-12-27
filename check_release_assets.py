import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent
REPO_SLUG = "hussain-alsaibai"
PROJECT = REPO.name

_TEMPLATE = (
    r"https://github\.com/{slug}/{project}"
    r"/releases/download/(?P<tag>v[0-9]+\.[0-9]+\.[0-9]+)/(?P<asset>[^\s`\"']+)"
)
INSTALL_URL_RE = re.compile(
    _TEMPLATE.format(slug=re.escape(REPO_SLUG), project=re.escape(PROJECT))
)


def _pyproject_version() -> str:
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    if not match:
        raise SystemExit("pyproject.toml has no version field")
    return match.group(1)


def _head(url: str) -> int:
    """Return the HTTP status of a HEAD request without downloading the asset."""
    request = urllib.request.Request(url, method="HEAD")
    request.add_header("User-Agent", "openclaw-release-asset-check")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except urllib.error.URLError as exc:
        raise SystemExit("network error: %s" % exc)


def main() -> int:
    version = _pyproject_version()
    tag = "v" + version

    files = ["README.md"] + (["llms.txt"] if (REPO / "llms.txt").exists() else [])
    urls = []
    for name in files:
        text = (REPO / name).read_text(encoding="utf-8")
        for match in INSTALL_URL_RE.finditer(text):
            asset = match.group("asset")
            url = ("https://github.com/" + REPO_SLUG + "/" + PROJECT
                   + "/releases/download/" + match.group("tag") + "/" + asset)
            urls.append((name, match.group("tag"), asset, url))

    if not urls:
        print("no release-asset install URL is documented; nothing to check")
        return 1

    failures = []
    for name, found_tag, asset, url in urls:
        if found_tag != tag:
            failures.append("%s documents %s but the package ships %s"
                            % (name, found_tag, version))
            continue
        status = _head(url)
        if status == 200:
            print("OK   %s -> %s (%s)" % (name, asset, status))
        else:
            failures.append("%s -> %s returned HTTP %s" % (name, url, status))

    for failure in failures:
        print("FAIL " + failure)
    if failures:
        print("")
        print("%d problem(s) found" % len(failures))
        return 1
    print("")
    print("all documented release assets resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())

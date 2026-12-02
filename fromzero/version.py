"""The kit's version.

A version is a release: a git tag (v0.1.0) on one commit you chose, with its notes in CHANGELOG.md. The commits in
between aren't versions of their own: `./fz --version` shows them as the last release plus how many commits came
after it, and which commit this is (0.1.0+3, a17e1eb), so a bug report still says exactly what was running.
Making a release: CONTRIBUTING.md, "Releases".
"""
import re
import subprocess
from pathlib import Path

VERSION = "0.1.0"            # the latest release; change it (and pyproject.toml, CHANGELOG.md) only when making one
ROOT = Path(__file__).resolve().parents[1]


def describe():
    """'0.1.0' on a release; '0.1.0+3 (a17e1eb)' three commits after it; VERSION alone without git (a zip download)."""
    from .build import real_git                     # here, not at the top: build imports a lot, --version needs little
    git = real_git()
    if not git or not (ROOT / ".git").exists():
        return VERSION

    def run(*args):
        try:
            r = subprocess.run([git, "-C", str(ROOT), *args], capture_output=True, text=True, timeout=5)
            return r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""

    d = run("describe", "--tags", "--long", "--dirty", "--match", "v[0-9]*")
    m = re.fullmatch(r"v(.+)-(\d+)-g([0-9a-f]+)(-dirty)?", d)
    if not m:                                        # no release tagged yet
        sha = run("rev-parse", "--short", "HEAD")
        return f"{VERSION} (unreleased{', ' + sha if sha else ''})"
    tag, n, sha, dirty = m.groups()
    if n == "0" and not dirty:
        return tag
    return f"{tag}+{n} ({sha}{', with local changes' if dirty else ''})"

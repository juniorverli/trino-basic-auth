"""Generated secrets and local files must stay out of git.

password.db holds password hashes and keystore.jks holds a private key. Both are created
locally by the README steps, so git must ignore them and must not track any copy.
"""

from __future__ import annotations

import fnmatch
from pathlib import PurePosixPath

import pytest

PASSWORD_DB = "trino/extra-config/password.db"
GENERATED_SECRET_FILES = [".env", "trino/extra-config/keystore.jks", PASSWORD_DB]

# Name patterns of files that must never be tracked. sample.env is the template and is allowed.
SECRET_NAME_PATTERNS = [".env", "password.db", "*.jks", "*.p12", "*.pem", "*.key", "*.log"]


def test_password_db_is_git_ignored(git) -> None:
    # --no-index checks the ignore rules even if the file were tracked.
    # Exit status 0 means a rule matches; 1 means no rule matches.
    result = git("check-ignore", "--no-index", "--quiet", "--", PASSWORD_DB)
    assert result.returncode == 0, f"{PASSWORD_DB} is not matched by .gitignore"


def test_password_db_is_not_tracked(git) -> None:
    result = git("ls-files", "--", PASSWORD_DB)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "", f"{PASSWORD_DB} is tracked; run git rm --cached on it"


@pytest.mark.parametrize("path", GENERATED_SECRET_FILES)
def test_generated_secret_file_is_git_ignored(git, path: str) -> None:
    result = git("check-ignore", "--no-index", "--quiet", "--", path)
    assert result.returncode == 0, f"{path} is not matched by .gitignore"


def test_placeholder_in_extra_config_stays_tracked(git) -> None:
    # Only the placeholder is kept; everything else generated in that directory is ignored.
    result = git("check-ignore", "--no-index", "--quiet", "--", "trino/extra-config/.gitkeep")
    assert result.returncode == 1, "trino/extra-config/.gitkeep must not be git-ignored"


def test_no_secret_material_is_tracked(git) -> None:
    result = git("ls-files")
    assert result.returncode == 0, result.stderr
    leaked = [
        path
        for path in result.stdout.splitlines()
        if any(
            fnmatch.fnmatch(PurePosixPath(path).name, pattern) for pattern in SECRET_NAME_PATTERNS
        )
    ]
    assert leaked == [], f"secret or generated files are tracked: {leaked}"

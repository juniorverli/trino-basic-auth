"""password.db holds password hashes, so it must stay out of git."""

from __future__ import annotations

PASSWORD_DB = "trino/extra-config/password.db"


def test_password_db_is_git_ignored(git) -> None:
    # --no-index checks the ignore rules even if the file were tracked.
    # Exit status 0 means a rule matches; 1 means no rule matches.
    result = git("check-ignore", "--no-index", "--quiet", "--", PASSWORD_DB)
    assert result.returncode == 0, f"{PASSWORD_DB} is not matched by .gitignore"


def test_password_db_is_not_tracked(git) -> None:
    result = git("ls-files", "--", PASSWORD_DB)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "", f"{PASSWORD_DB} is tracked; run git rm --cached on it"

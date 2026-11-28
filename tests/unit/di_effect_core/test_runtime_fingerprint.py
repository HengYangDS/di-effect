"""Tests for runtime fingerprint primitives."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.runtime.fingerprints.content import digest_bytes
from di_effect_core.runtime.fingerprints.content import digest_chunks
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digests
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_fingerprint
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_tokens
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label
from di_effect_core.runtime.fingerprints.filesystem_paths import safe_resolve
from di_effect_core.runtime.fingerprints.filesystem_stats import append_path_stat_tokens
from di_effect_core.runtime.fingerprints.filesystem_stats import path_stat_fingerprint
from di_effect_core.runtime.fingerprints.filesystem_stats import path_stat_token
from di_effect_core.runtime.fingerprints.filesystem_stats import path_stat_tokens

# ============================================================================
# Tests
# ============================================================================


def test_digest_tokens_is_stable_for_normalized_values() -> None:
    assert digest_tokens(["a", 1]) == digest_tokens(("a", "1"))
    assert digest_tokens(["a", 1]) != digest_tokens(["a", 2])


def test_digest_text_and_bytes_share_encoding_semantics() -> None:
    assert digest_text("alpha") == digest_bytes(b"alpha")
    assert digest_chunks((b"al", b"pha")) == digest_bytes(b"alpha")


def test_fingerprint_tokens_returns_none_for_empty_input() -> None:
    assert fingerprint_tokens(()) is None


def test_path_stat_token_includes_label_and_changes_with_metadata(tmp_path: Path) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("alpha", encoding="utf-8")

    token = path_stat_token(path, label="sample")

    assert token is not None
    assert token.startswith("sample:")
    assert path.resolve().as_posix() not in token


def test_path_stat_tokens_returns_none_when_any_path_is_missing(tmp_path: Path) -> None:
    existing = tmp_path / "existing.txt"
    existing.write_text("alpha", encoding="utf-8")

    assert path_stat_tokens([existing, tmp_path / "missing.txt"]) is None


def test_path_stat_fingerprint_and_append_share_stat_semantics(tmp_path: Path) -> None:
    path = tmp_path / "existing.txt"
    path.write_text("alpha", encoding="utf-8")

    tokens = ["version:1"]

    assert append_path_stat_tokens(tokens, [path]) is True
    assert append_path_stat_tokens(tokens, [tmp_path / "missing.txt"]) is False
    assert path_stat_fingerprint([path]) == fingerprint_tokens(tokens[1:])


def test_path_content_token_uses_repo_relative_labels(tmp_path: Path) -> None:
    path = tmp_path / "docs" / "guide.md"
    path.parent.mkdir(parents=True)
    path.write_text("alpha", encoding="utf-8")

    token = path_content_token(path, root=tmp_path)

    assert token == f"file:docs/guide.md:{digest_text('alpha')}"
    assert fingerprint_path_label(path, root=tmp_path) == "docs/guide.md"


def test_path_content_fingerprint_is_worktree_neutral(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    for root in (first, second):
        (root / "pkg").mkdir(parents=True)
        (root / "pkg" / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
        (root / "docs").mkdir()

    first_tokens = path_content_tokens([first / "pkg" / "module.py", first / "docs"], root=first)
    second_tokens = path_content_tokens(
        [second / "pkg" / "module.py", second / "docs"],
        root=second,
    )

    assert first_tokens == second_tokens
    assert path_content_fingerprint(
        [first / "pkg" / "module.py", first / "docs"],
        root=first,
    ) == path_content_fingerprint(
        [second / "pkg" / "module.py", second / "docs"],
        root=second,
    )


def test_append_path_content_tokens_reports_missing_paths(tmp_path: Path) -> None:
    path = tmp_path / "existing.txt"
    path.write_text("alpha", encoding="utf-8")
    tokens = ["version:1"]

    assert append_path_content_tokens(tokens, [path], root=tmp_path) is True
    assert tokens == ["version:1", f"file:existing.txt:{digest_text('alpha')}"]
    assert append_path_content_tokens(tokens, [tmp_path / "missing.txt"], root=tmp_path) is False


def test_file_content_digest_returns_digest_or_none(tmp_path: Path) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("alpha", encoding="utf-8")

    assert file_content_digest(path) == digest_text("alpha")
    assert file_content_digest(tmp_path / "missing.txt") is None


def test_file_content_digests_returns_mapping_or_none(tmp_path: Path) -> None:
    left = tmp_path / "left.txt"
    right = tmp_path / "right.txt"
    left.write_text("left", encoding="utf-8")
    right.write_text("right", encoding="utf-8")

    assert file_content_digests([left, right]) == {
        left.as_posix(): digest_text("left"),
        right.as_posix(): digest_text("right"),
    }
    assert file_content_digests([left, tmp_path / "missing.txt"]) is None


def test_safe_resolve_resolves_existing_path(tmp_path: Path) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("sample", encoding="utf-8")

    assert safe_resolve(path) == path.resolve()


def test_safe_resolve_returns_input_when_resolve_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "sample.txt"

    def refuse(self: Path, strict: bool = False) -> Path:
        raise OSError("refused")

    monkeypatch.setattr(Path, "resolve", refuse)

    assert safe_resolve(path) is path

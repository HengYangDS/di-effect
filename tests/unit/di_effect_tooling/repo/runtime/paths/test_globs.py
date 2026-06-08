"""Tests for repository-relative glob matching helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.paths.globs import glob_pattern_to_regex
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.globs import matches_path_glob

# ============================================================================
# Tests
# ============================================================================


def test_single_star_does_not_cross_directory_boundaries() -> None:
    assert matches_path_glob('.githooks/_pre_commit/entrypoint.py', '.githooks/_*/*.py') is True
    assert (
        matches_path_glob(
            '.githooks/_pre_commit/planning/runtime.py',
            '.githooks/_*/*.py',
        )
        is False
    )
    assert (
        matches_path_glob('.githooks/_hook/repo/surfaces/docker.py', '.githooks/_*/*.py') is False
    )
    assert (
        matches_path_glob('.githooks/_hook/repo/__init__.py', '.githooks/_*/__init__.py') is False
    )


def test_double_star_matches_zero_or_more_directories() -> None:
    assert matches_path_glob('special/demo.py', 'special/**/*.py') is True
    assert matches_path_glob('special/nested/demo.py', 'special/**/*.py') is True
    assert matches_path_glob('demo.py', '**/*.py') is True
    assert matches_path_glob('nested/demo.py', '**/*.py') is True


def test_matches_any_path_glob_uses_shared_path_semantics() -> None:
    assert (
        matches_any_path_glob(
            '.githooks/_hook/repo/__init__.py',
            (
                '.githooks/_*/__init__.py',
                '.githooks/_*/**/__init__.py',
            ),
        )
        is True
    )
    assert (
        matches_any_path_glob(
            '.githooks/_hook/repo/surfaces/docker.py',
            (
                '.githooks/_*/__init__.py',
                '.githooks/_*/**/*.py',
            ),
        )
        is True
    )


def test_glob_pattern_to_regex_supports_character_classes() -> None:
    regex = glob_pattern_to_regex('docs/decisions/adr/accepted/adr-00[1-9]-*.md')

    assert (
        matches_path_glob(
            'docs/decisions/adr/accepted/adr-001-immutability.md',
            'docs/decisions/adr/accepted/adr-00[1-9]-*.md',
        )
        is True
    )
    assert (
        matches_path_glob(
            'docs/decisions/adr/accepted/adr-010-async-processing.md',
            'docs/decisions/adr/accepted/adr-00[1-9]-*.md',
        )
        is False
    )
    assert regex.startswith('^')

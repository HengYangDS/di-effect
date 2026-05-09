"""Regression tests for canonical command-boundary language in repo-owned helpers."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

_RETURN_CODE_LANGUAGE = re.compile(r'(?<!\.)\breturncode(?:\s*:(?!:)|\s*=(?!=))')
_DIRECT_RETURN_CODE_READ = re.compile(
    r"\b[A-Za-z_][A-Za-z0-9_]*\.returncode\b|getattr\([^)\n]*['\"]returncode['\"]"
)
_DIRECT_COMMAND_TEXT_READ = re.compile(
    r'\b[A-Za-z_][A-Za-z0-9_]*(?:result|completed)\.(?:stdout|stderr)\b'
    r"|getattr\([^)\n]*['\"](?:stdout|stderr)['\"]"
)
_ALLOWED_RETURN_CODE_FILES = frozenset(
    {
        Path('packages/di-effect-tooling/src/di_effect_tooling/process/commands/results/access.py'),
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/process/commands/execution/timed.py'
        ),
    }
)
_ALLOWED_COMMAND_TEXT_FILES = _ALLOWED_RETURN_CODE_FILES
_PACKAGE_ROOTS = (
    Path('packages/di-effect-tooling/src/di_effect_tooling'),
    Path('packages/di-effect-cli/src/di_effect_cli'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[5]


def _iter_package_files(root: Path) -> None:
    for package_root in _PACKAGE_ROOTS:
        yield from sorted((root / package_root).rglob('*.py'))


# ============================================================================
# Tests
# ============================================================================


def test_package_owned_helpers_do_not_reintroduce_returncode_language() -> None:
    root = _repo_root()
    offenders = {}
    for path in _iter_package_files(root):
        relative = path.relative_to(root)
        if relative in _ALLOWED_RETURN_CODE_FILES:
            continue
        matches = [
            match.group(0)
            for match in _RETURN_CODE_LANGUAGE.finditer(path.read_text(encoding='utf-8'))
        ]
        if matches:
            offenders[relative.as_posix()] = matches
    assert offenders == {}


def test_package_owned_helpers_do_not_read_returncode_directly() -> None:
    root = _repo_root()
    offenders = {}
    for path in _iter_package_files(root):
        relative = path.relative_to(root)
        if relative in _ALLOWED_RETURN_CODE_FILES:
            continue
        matches = [
            match.group(0)
            for match in _DIRECT_RETURN_CODE_READ.finditer(path.read_text(encoding='utf-8'))
        ]
        if matches:
            offenders[relative.as_posix()] = matches
    assert offenders == {}


def test_repo_owned_helpers_do_not_read_raw_command_text_directly() -> None:
    root = _repo_root()
    offenders = {}
    for path in _iter_package_files(root):
        relative = path.relative_to(root)
        if relative in _ALLOWED_COMMAND_TEXT_FILES:
            continue
        matches = [
            match.group(0)
            for match in _DIRECT_COMMAND_TEXT_READ.finditer(path.read_text(encoding='utf-8'))
        ]
        if matches:
            offenders[relative.as_posix()] = matches
    assert offenders == {}

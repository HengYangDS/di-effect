"""CLI framework inspection helpers.

Responsibility: audit repository CLI files for direct argparse/click/typer usage drift.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection and cache state only; no CLI bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.git.commands.files import git_ls_files

from ._framework.policy import CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES
from ._framework.policy import CLI_FRAMEWORK_EXCLUDED_DIRS

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'CLI framework'
CHECK_HINT = (
    'use framework CLI adapters instead of direct argparse/click/typer imports in enforced surfaces'
)
_ADAPTER_ENFORCED_PREFIXES = tuple(
    str(prefix) for prefix in cast(Sequence[object], CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES)
)
_EXCLUDED_DIRS = {str(part) for part in cast(Sequence[object], CLI_FRAMEWORK_EXCLUDED_DIRS)}
_ARGPARSE_RE = re.compile(r'^\s*(import argparse|from argparse import)\b')
_CLICK_IMPORT_RE = re.compile(r'^\s*(import click|from click import)\b')
_TYPER_IMPORT_RE = re.compile(r'^\s*(import typer|from typer import|from typer\.main import)\b')
CACHE_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'cli_framework'
DEFAULT_CACHE_PATH = Path('var/cache/cli_framework.json')

# ============================================================================
# Public API
# ============================================================================


def collect_cli_framework_violations(
    root: Path,
    pathspecs: Sequence[str],
) -> List[Tuple[str, int, str]]:
    """Collect CLI framework violations for one pathspec set."""
    candidates = _collect_candidates(root, pathspecs)
    return _collect_file_violations(root, candidates)


def compute_cli_framework_fingerprint(
    root: Path,
    pathspecs: Sequence[str],
) -> Optional[str]:
    """Compute a cache fingerprint for CLI framework inspection inputs."""
    return _compute_fingerprint(_collect_candidates(root, pathspecs))


# ============================================================================
# Private Helpers
# ============================================================================


def _walk_paths(root: Path, pathspecs: Sequence[str]) -> Iterable[Path]:
    for spec in pathspecs:
        start = root / spec
        if not start.exists():
            continue
        yield from iter_paths_by_glob(start, ['*.py'], skip_parts=_EXCLUDED_DIRS)


def _collect_candidates(root: Path, pathspecs: Sequence[str]) -> List[Path]:
    files = git_ls_files(root, pathspecs)
    if files:
        return files
    return list(_walk_paths(root, pathspecs))


def _path_matches_prefix(rel_path: str, prefix: str) -> bool:
    return rel_path == prefix or rel_path.startswith(prefix + '/')


def _collect_file_violations(root: Path, files: Iterable[Path]) -> List[Tuple[str, int, str]]:
    violations: List[Tuple[str, int, str]] = []
    for path in files:
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            rel_path = str(path)
        try:
            lines = read_lines(path, encoding='utf-8')
        except (OSError, UnicodeError):
            continue
        adapter_enforced = any(
            _path_matches_prefix(rel_path, prefix) for prefix in _ADAPTER_ENFORCED_PREFIXES
        )
        for idx, line in enumerate(lines, start=1):
            if _ARGPARSE_RE.match(line):
                violations.append((rel_path, idx, line.strip()))
            if adapter_enforced and _CLICK_IMPORT_RE.match(line):
                violations.append((rel_path, idx, 'direct click import: ' + line.strip()))
            if adapter_enforced and _TYPER_IMPORT_RE.match(line):
                violations.append((rel_path, idx, 'direct typer import: ' + line.strip()))
    return violations


def _compute_fingerprint(candidates: Sequence[Path]) -> Optional[str]:
    tokens = [f'version:{CACHE_VERSION}']
    if not append_path_stat_tokens(tokens, [Path(__file__).resolve()]):
        return None
    if candidates and not append_path_stat_tokens(
        tokens,
        sorted(path.resolve() for path in candidates),
    ):
        return None
    if not candidates:
        tokens.append('sources:none')
    return fingerprint_tokens(tokens)

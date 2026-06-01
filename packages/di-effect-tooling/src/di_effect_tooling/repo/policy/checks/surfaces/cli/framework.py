"""CLI framework inspection helpers.

Responsibility: audit repository CLI files for direct argparse/click/typer usage drift.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection and cache state only; no CLI bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CYCLOPTS_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

from ._framework.policy import CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES
from ._framework.policy import CLI_FRAMEWORK_EXCLUDED_DIRS
from ._framework.policy import CLI_FRAMEWORK_MIGRATION_PROOF_GATES
from ._framework.policy import CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS
from ._framework.policy import CLI_FRAMEWORK_POLICY_DEFAULT_PATH
from ._framework.policy import CliFrameworkMigrationProofGate

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'CLI framework'
CHECK_HINT = (
    'use framework CLI adapters instead of direct argparse/click/typer imports in enforced surfaces'
)
POLICY_PATH = CLI_FRAMEWORK_POLICY_DEFAULT_PATH.as_posix()
_ADAPTER_ENFORCED_PREFIXES = tuple(
    str(prefix) for prefix in cast(Sequence[object], CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES)
)
_EXCLUDED_DIRS = {str(part) for part in cast(Sequence[object], CLI_FRAMEWORK_EXCLUDED_DIRS)}
_EXPECTED_MIGRATION_PROOF_GATES: dict[str, tuple[tuple[str, ...], tuple[str, ...], str]] = {
    'command-inventory-parity': (
        ('command-inventory-parity',),
        ('docs.inventory.check',),
        'command-plane-registry',
    ),
    'help-exit-code-parity': (
        ('help-text-parity', 'exit-code-parity', 'public-command-smoke'),
        ('repo.check.cli.smoke', 'repo.check.cli.help-contract'),
        'command-plane-registry',
    ),
    'shell-completion-parity': (
        ('shell-completion-parity',),
        ('repo.check.cli.completions',),
        'generated-completion-artifacts',
    ),
    'benchmark-evidence': (
        ('cold-start-benchmark', 'command-dispatch-benchmark', 'python-minor-portability'),
        ('test.benchmarks', 'test.benchmark.baseline', 'test.benchmark.compare'),
        'python-portability-authority.runtime.portability-lanes',
    ),
}
_ARGPARSE_RE = re.compile(r'^\s*(import argparse|from argparse import)\b')
_CLICK_IMPORT_RE = re.compile(r'^\s*(import click|from click import)\b')
_TYPER_IMPORT_RE = re.compile(r'^\s*(import typer|from typer import|from typer\.main import)\b')
CACHE_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE_PATH'
CACHE_VERSION = 2
CACHE_KEY = 'cli_framework'
DEFAULT_CACHE_PATH = Path('var/cache/cli_framework.json')

# ============================================================================
# Public API
# ============================================================================


def collect_cli_framework_violations(
    root: Path,
    pathspecs: Sequence[str],
) -> list[tuple[str, int, str]]:
    """Collect CLI framework violations for one pathspec set."""
    candidates = _collect_candidates(root, pathspecs)
    return _collect_file_violations(root, candidates)


def compute_cli_framework_fingerprint(
    root: Path,
    pathspecs: Sequence[str],
) -> str | None:
    """Compute a cache fingerprint for CLI framework inspection inputs."""
    return _compute_fingerprint(root, _collect_candidates(root, pathspecs))


def collect_cli_framework_migration_proof_gate_issues() -> list[str]:
    """Return structured Cyclopts migration proof gate issues."""
    gates = tuple(
        cast(Sequence[CliFrameworkMigrationProofGate], CLI_FRAMEWORK_MIGRATION_PROOF_GATES)
    )
    issues: list[str] = []
    _check_expected_gate_ids(issues, gates)
    for gate in gates:
        expected = _EXPECTED_MIGRATION_PROOF_GATES.get(gate.id)
        if expected is None:
            continue
        expected_covers, expected_tool_ids, expected_scope = expected
        _check_exact_tokens(
            issues,
            gate_id=gate.id,
            label='covers',
            actual=gate.covers,
            expected=expected_covers,
        )
        _check_exact_tokens(
            issues,
            gate_id=gate.id,
            label='tool_ids',
            actual=gate.tool_ids,
            expected=expected_tool_ids,
        )
        if gate.evidence_scope != expected_scope:
            issues.append(
                f'{POLICY_PATH}: gate {gate.id!r} evidence_scope must be {expected_scope!r}'
            )
        for tool_id in gate.tool_ids:
            if resolve_command_plane_command_spec_for_tool(tool_id) is None:
                issues.append(
                    f'{POLICY_PATH}: gate {gate.id!r} references unregistered '
                    f'command-plane tool id {tool_id!r}'
                )
    issues.extend(collect_cli_framework_pilot_issues())
    return issues


def collect_cli_framework_pilot_issues() -> list[str]:
    """Return Cyclopts pilot command binding issues."""
    declared = tuple(str(tool_id) for tool_id in CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS)
    issues: list[str] = []
    if not declared:
        issues.append(f'{POLICY_PATH}: Cyclopts pilot command list must not be empty')
        return issues
    duplicates = sorted({tool_id for tool_id in declared if declared.count(tool_id) > 1})
    if duplicates:
        issues.append(
            f'{POLICY_PATH}: duplicate Cyclopts pilot command tool ids: ' + ', '.join(duplicates)
        )
    declared_set = set(declared)
    actual_cyclopts_tool_ids = {
        spec.tool_id
        for spec in iter_command_plane_command_specs()
        if spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    }
    for tool_id in sorted(declared_set):
        spec = resolve_command_plane_command_spec_for_tool(tool_id)
        if spec is None:
            issues.append(
                f'{POLICY_PATH}: Cyclopts pilot command {tool_id!r} is not registered '
                'on the command plane'
            )
            continue
        if spec.kind != COMMAND_PLANE_KIND_CYCLOPTS_APP:
            issues.append(
                f'{POLICY_PATH}: Cyclopts pilot command {tool_id!r} must use '
                f'{COMMAND_PLANE_KIND_CYCLOPTS_APP!r} binding'
            )
    extra = sorted(actual_cyclopts_tool_ids - declared_set)
    if extra:
        issues.append(
            f'{POLICY_PATH}: undeclared Cyclopts command-plane bindings: ' + ', '.join(extra)
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _walk_paths(root: Path, pathspecs: Sequence[str]) -> Iterable[Path]:
    for spec in pathspecs:
        start = root / spec
        if not start.exists():
            continue
        yield from iter_paths_by_glob(start, ['*.py'], skip_parts=_EXCLUDED_DIRS)


def _collect_candidates(root: Path, pathspecs: Sequence[str]) -> list[Path]:
    files = git_ls_files(root, pathspecs)
    if files:
        return files
    return list(_walk_paths(root, pathspecs))


def _path_matches_prefix(rel_path: str, prefix: str) -> bool:
    return rel_path == prefix or rel_path.startswith(prefix + '/')


def _collect_file_violations(root: Path, files: Iterable[Path]) -> list[tuple[str, int, str]]:
    violations: list[tuple[str, int, str]] = []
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


def _compute_fingerprint(root: Path, candidates: Sequence[Path]) -> str | None:
    tokens = [f'version:{CACHE_VERSION}']
    if not append_path_content_tokens(
        tokens,
        [Path(__file__).resolve(), root / CLI_FRAMEWORK_POLICY_DEFAULT_PATH],
        root=root,
    ):
        return None
    if candidates and not append_path_content_tokens(
        tokens,
        sorted(path.resolve() for path in candidates),
        root=root,
    ):
        return None
    if not candidates:
        tokens.append('sources:none')
    return fingerprint_tokens(tokens)


def _check_expected_gate_ids(
    issues: list[str],
    gates: Sequence[CliFrameworkMigrationProofGate],
) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for gate in gates:
        if gate.id in seen:
            duplicates.add(gate.id)
        seen.add(gate.id)
    expected = set(_EXPECTED_MIGRATION_PROOF_GATES)
    missing = sorted(expected - seen)
    extra = sorted(seen - expected)
    if missing:
        issues.append(
            f'{POLICY_PATH}: missing Cyclopts migration proof gates: ' + ', '.join(missing)
        )
    if extra:
        issues.append(f'{POLICY_PATH}: unknown Cyclopts migration proof gates: ' + ', '.join(extra))
    if duplicates:
        issues.append(
            f'{POLICY_PATH}: duplicate Cyclopts migration proof gates: '
            + ', '.join(sorted(duplicates))
        )


def _check_exact_tokens(
    issues: list[str],
    *,
    gate_id: str,
    label: str,
    actual: Sequence[str],
    expected: Sequence[str],
) -> None:
    actual_set = set(actual)
    expected_set = set(expected)
    duplicates = sorted({token for token in actual if actual.count(token) > 1})
    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set)
    if missing:
        issues.append(f'{POLICY_PATH}: gate {gate_id!r} {label} missing: ' + ', '.join(missing))
    if extra:
        issues.append(f'{POLICY_PATH}: gate {gate_id!r} {label} unknown: ' + ', '.join(extra))
    if duplicates:
        issues.append(
            f'{POLICY_PATH}: gate {gate_id!r} {label} duplicates: ' + ', '.join(duplicates)
        )

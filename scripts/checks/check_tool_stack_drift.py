"""Fail when tool-stack literals or posture registry drift from canonical surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AGENTIC_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AGENTIC_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AIRFLOW_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AIRFLOW_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_GATE_IMAGE
from di_effect_tooling.repo.tool_stack_defaults import INTEGRATION_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import INTEGRATION_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import TEMPORAL_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import TEMPORAL_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import YOUTRACK_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import YOUTRACK_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY_POLICY_PATH
from di_effect_tooling.repo.tool_stack_registry_policy import validate_tool_stack_registry

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES: Sequence[str] = ('.py',)
SCAN_PREFIXES: Sequence[str] = ('.githooks/', 'scripts/', 'packages/')
ROOT_SCAN_GLOBS: Sequence[str] = ('justfile', '.githooks/*')
SPECIAL_SCAN_PATHS: Sequence[str] = (
    '.config/ci/README.md',
    'docs/operations/ci-contract.md',
    'docs/operations/ci-checklist.md',
    'docs/guides/reference/autonomous-execution.md',
    'docs/guides/reference/runbook-registry.md',
    'tools/README.md',
    'tools/autonomy/README.md',
)
ALLOWED_PATHS = frozenset(
    {
        '.githooks/_tool_stack_defaults.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/print_tool_stack_default.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py',
        'scripts/checks/check_config_layout.py',
        'scripts/checks/check_tool_stack_drift.py',
    }
)
PATH_LITERALS = (
    ('agentic compose path', AGENTIC_COMPOSE_REL),
    ('airflow compose path', AIRFLOW_COMPOSE_REL),
    ('autonomy compose path', AUTONOMY_COMPOSE_REL),
    ('integration compose path', INTEGRATION_COMPOSE_REL),
    ('lineage compose path', LINEAGE_COMPOSE_REL),
    ('temporal compose path', TEMPORAL_COMPOSE_REL),
    ('youtrack compose path', YOUTRACK_COMPOSE_REL),
    ('autonomy runtime image', AUTONOMY_GATE_IMAGE),
)
PROJECT_NAME_LITERALS = (
    ('agentic compose project name', AGENTIC_COMPOSE_PROJECT_NAME),
    ('airflow compose project name', AIRFLOW_COMPOSE_PROJECT_NAME),
    ('autonomy compose project name', AUTONOMY_COMPOSE_PROJECT_NAME),
    ('integration compose project name', INTEGRATION_COMPOSE_PROJECT_NAME),
    ('lineage compose project name', LINEAGE_COMPOSE_PROJECT_NAME),
    ('temporal compose project name', TEMPORAL_COMPOSE_PROJECT_NAME),
    ('youtrack compose project name', YOUTRACK_COMPOSE_PROJECT_NAME),
)
LITERAL_PATTERNS = tuple(
    (label, re.compile(re.escape(literal))) for label, literal in PATH_LITERALS
)
PROJECT_PATTERNS = tuple(
    (
        label,
        re.compile(r'(?<![A-Za-z0-9_./-]){0}(?![A-Za-z0-9_./-])'.format(re.escape(literal))),
    )
    for label, literal in PROJECT_NAME_LITERALS
)
PATTERNS = LITERAL_PATTERNS + PROJECT_PATTERNS
WHOLE_FILE_PATTERNS = (
    (
        'raw autonomy docker-gate command copy',
        re.compile(
            r'docker\s+compose\s+--project-name\s+{0}\s+-f\s+{1}'.format(
                re.escape(AUTONOMY_COMPOSE_PROJECT_NAME),
                re.escape(AUTONOMY_COMPOSE_REL),
            ),
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
)
REGISTRY_CANONICAL_COMPOSES = {
    'agentic': (AGENTIC_COMPOSE_REL,),
    'airflow': (AIRFLOW_COMPOSE_REL,),
    'autonomy': (AUTONOMY_COMPOSE_REL, TEMPORAL_COMPOSE_REL),
    'integration': (INTEGRATION_COMPOSE_REL,),
    'lineage': (LINEAGE_COMPOSE_REL,),
    'youtrack': (YOUTRACK_COMPOSE_REL,),
}

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Sequence[str]) -> SimpleNamespace:
    """Parse CLI args."""
    args = SimpleNamespace(changed_only=False, base=None, head=None, paths=[])
    index = 0
    tokens = [token for token in argv if token]
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                raise SystemExit(f'Missing value for option: {token}')
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            raise SystemExit(f'Unsupported argument: {token}')
        args.paths.append(token)
        index += 1
    return args


def _resolve_input_path(root: Path, raw: str) -> Optional[Path]:
    """Resolve one user-provided path to an absolute path."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        return candidate.resolve()
    except OSError:
        return None


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate governed executable paths."""
    found = {}
    for path in iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if any(rel.startswith(prefix) for prefix in SCAN_PREFIXES):
            found.setdefault(rel, path)
    for path in iter_paths_by_root_glob(root, ROOT_SCAN_GLOBS, include_dirs=False):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        found.setdefault(rel, path)
    for rel in SPECIAL_SCAN_PATHS:
        candidate = root / rel
        if candidate.exists() and candidate.is_file():
            found.setdefault(rel, candidate)
    return [found[key] for key in sorted(found)]


def _is_scan_candidate(path: Path, root: Path) -> bool:
    """Return whether path participates in drift scanning."""
    if not path.is_file():
        return False
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    if rel == 'justfile' or rel.startswith('.githooks/'):
        return True
    if rel in SPECIAL_SCAN_PATHS:
        return True
    if any(rel.startswith(prefix) for prefix in ('scripts/', 'packages/')):
        return path.suffix.lower() in SCAN_SUFFIXES
    return False


def _resolve_scan_paths(root: Path, args: SimpleNamespace) -> List[Path]:
    """Resolve scan paths from explicit args, changed-only scope, or full scan."""
    if args.paths:
        candidates = [_resolve_input_path(root, raw) for raw in args.paths]
    elif args.changed_only:
        changed = git_changed_files(root, args.base, args.head, include_untracked=False)
        if changed is None:
            emit_line('Unable to resolve git changed files; falling back to full scan.')
            candidates = list(_iter_scan_paths(root))
        else:
            candidates = [_resolve_input_path(root, rel) for rel in changed]
    else:
        candidates = list(_iter_scan_paths(root))

    resolved: List[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not _is_scan_candidate(candidate, root):
            continue
        resolved.append(candidate)
    return sorted(resolved, key=lambda path: path.as_posix())


def _is_allowed(path: Path, root: Path) -> bool:
    """Return whether one path is allowed to contain canonical literals."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    """Collect hard-coded tool-stack literal issues for one file."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        text = read_text(path, encoding='utf-8-sig', errors='replace')
    except OSError:
        return []
    lines = text.splitlines()
    issues: List[str] = []
    if rel not in SPECIAL_SCAN_PATHS:
        for idx, line in enumerate(lines, 1):
            for label, pattern in PATTERNS:
                if pattern.search(line):
                    issues.append(f'{rel}:{idx} contains hard-coded {label}')
    for label, pattern in WHOLE_FILE_PATTERNS:
        for match in pattern.finditer(text):
            line_number = text.count('\n', 0, match.start()) + 1
            issues.append(f'{rel}:{line_number} contains {label}')
    return issues


def _iter_tool_stack_dirs(root: Path) -> List[str]:
    """Return sorted declared tool stack directories."""
    tools_root = root / 'tools'
    if not tools_root.is_dir():
        return []
    return sorted(child.name for child in tools_root.iterdir() if child.is_dir())


def _collect_registry_issues(root: Path) -> List[str]:
    """Collect tool stack registry issues against current repo layout."""
    registry_rel = TOOL_STACK_REGISTRY_POLICY_PATH
    issues = [
        f'{registry_rel}: {issue}' for issue in validate_tool_stack_registry(TOOL_STACK_REGISTRY)
    ]
    by_name = {entry.name: entry for entry in TOOL_STACK_REGISTRY}
    tool_dirs = set(_iter_tool_stack_dirs(root))
    declared = set(by_name)

    for name in sorted(tool_dirs - declared):
        issues.append(f'{registry_rel}: tools/{name}/ exists but is not declared')

    for name in sorted(declared - tool_dirs):
        issues.append(f'{registry_rel}: stack `{name}` is declared but tools/{name}/ is missing')

    for name, entry in by_name.items():
        stack_prefix = f'tools/{name}/'
        if entry.readme:
            if not entry.readme.startswith(stack_prefix):
                issues.append(
                    f'{registry_rel}: stack `{name}` readme must stay under {stack_prefix}'
                )
            elif not (root / entry.readme).is_file():
                issues.append(f'{registry_rel}: stack `{name}` readme not found: {entry.readme}')
        for compose_path in entry.compose:
            if not compose_path.startswith(stack_prefix):
                issues.append(
                    f'{registry_rel}: stack `{name}` compose path must stay under {stack_prefix}: {compose_path}'
                )
            elif not (root / compose_path).is_file():
                issues.append(
                    f'{registry_rel}: stack `{name}` compose file not found: {compose_path}'
                )
        expected_compose = REGISTRY_CANONICAL_COMPOSES.get(name)
        if expected_compose is not None and entry.compose != expected_compose:
            issues.append(
                f'{registry_rel}: stack `{name}` compose {entry.compose!r} '
                f'!= canonical {expected_compose!r}'
            )
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    args = _parse_args(list(argv) if argv else list(sys.argv[1:]))
    root = repo_root()
    offenders: List[str] = []
    for path in _resolve_scan_paths(root, args):
        if _is_allowed(path, root):
            continue
        offenders.extend(_collect_path_issues(path, root))
    offenders.extend(_collect_registry_issues(root))

    if offenders:
        emit_line('Tool-stack drift detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line(
            'Import tool-stack defaults from di_effect_tooling.repo.tool_stack_defaults '
            'or read them via di_effect_tooling.repo.print_tool_stack_default. '
            'Keep .config/tooling/repo/tool_stack_registry.toml aligned with tools/.'
        )
        return 1

    emit_line('Tool-stack drift check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Fail when tool-stack literals or posture registry drift from canonical surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.tool_stack.defaults as tool_stack_defaults
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.layout.githooks import GITHOOKS_DIRNAME
from di_effect_tooling.repo.paths.resolution import resolve_repo_input_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.catalog import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack.catalog import TOOL_STACK_REGISTRY_POLICY_PATH
from di_effect_tooling.repo.tool_stack.catalog import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack.catalog import validate_tool_stack_registry
from di_effect_tooling.repo.tool_stack.compose.identity import autonomy_gate_image
from di_effect_tooling.repo.tool_stack.compose.identity import compose_project_name
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_COMPOSE_GLOBS
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_compose_variant_name
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Bootstrap
# ============================================================================

ROOT_SCAN_GLOBS: Sequence[str] = ('justfile',)

# ============================================================================
# Types and Constants
# ============================================================================

_TOOLS_COMPOSE_GLOBS = tuple(str(glob) for glob in cast(Sequence[object], TOOLS_COMPOSE_GLOBS))
CHECK_TITLE = 'Tool-stack drift'
CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.runtime.tool-stack-drift',
    '[--changed-only]',
    '[--base REF]',
    '[--head REF]',
    '[PATH ...]',
)
CHECK_DESCRIPTION = (
    'Fail when tool-stack literals or posture registry drift from canonical surfaces.'
)
_DEFAULTS_MODULE_REL = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py'
)
SCAN_SUFFIXES: Sequence[str] = ('.py',)
SCAN_PREFIXES: Sequence[str] = (f'{GITHOOKS_DIRNAME}/', 'packages/')
SPECIAL_SCAN_PATHS: Sequence[str] = (
    '.config/ci/README.md',
    'docs/operations/ci-contract.md',
    'docs/operations/ci-checklist.md',
    'docs/guides/reference/autonomous-execution.md',
    'packages/di-effect-tooling/docs/runbook-registry.md',
    'tools/README.md',
    'tools/autonomy/README.md',
)
ALLOWED_PATHS = frozenset(
    (
        str(Path(GITHOOKS_DIRNAME) / '_hook' / 'repo' / 'loading.py'),
        _DEFAULTS_MODULE_REL,
    )
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ComposeSpec:
    """Canonical compose metadata derived from one registry entry."""

    stack_name: str
    label_token: str
    compose_rel: str
    project_name: str


@frozen
class DefaultComposeSpec:
    """Compose metadata owned by the concrete tool-stack defaults owner."""

    module_rel: str
    compose_attr: str
    project_attr: str
    compose_rel: str
    project_name: str


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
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
    if not path.is_file():
        return False
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    if rel == 'justfile' or rel.startswith(f'{GITHOOKS_DIRNAME}/'):
        return True
    if rel in SPECIAL_SCAN_PATHS:
        return True
    if rel.startswith('packages/'):
        return path.suffix.lower() in SCAN_SUFFIXES
    return False


def _resolve_scan_paths(root: Path, args: ChangedScopeCliArgs) -> List[Path]:
    if args.paths:
        candidates = [resolve_repo_input_path(root, raw) for raw in args.paths]
    elif args.changed_only:
        changed = git_changed_files(root, args.base, args.head, include_untracked=False)
        if changed is None:
            emit_check_notice(
                'Tool-stack drift',
                notice='unable to resolve git changed files; falling back to full scan',
            )
            candidates = list(_iter_scan_paths(root))
        else:
            candidates = [resolve_repo_input_path(root, rel) for rel in changed]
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
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _dedupe_literals(entries: Sequence[Tuple[str, str]]) -> Tuple[Tuple[str, str], ...]:
    values = []
    seen = set()
    for label, literal in entries:
        token = str(literal).strip()
        key = (str(label).strip(), token)
        if not token or key in seen:
            continue
        seen.add(key)
        values.append((key[0], token))
    return tuple(values)


def _compose_variant_names(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    surface = tool_stack_runtime_surface(entry)
    if len(surface.variant_names) == len(entry.compose):
        return tuple(surface.variant_names)
    return tuple(
        tool_stack_compose_variant_name(compose_rel, entry.name) for compose_rel in entry.compose
    )


def _compose_label_token(entry: ToolStackRegistryEntry, variant_name: str) -> str:
    token = str(variant_name).strip()
    if not token or len(entry.compose) == 1:
        return entry.name
    entry_key = entry.name.strip().lower().replace('_', '-')
    token_key = token.lower().replace('_', '-')
    if token_key == entry_key or token_key.startswith(entry_key + '-'):
        return entry.name
    return token


def _registry_compose_specs(root: Path) -> Tuple[ComposeSpec, ...]:
    specs = []
    for entry in TOOL_STACK_REGISTRY:
        if not entry.compose:
            continue
        variant_names = _compose_variant_names(entry)
        for index, compose_rel in enumerate(entry.compose):
            variant_name = (
                variant_names[index]
                if index < len(variant_names)
                else tool_stack_compose_variant_name(compose_rel, entry.name)
            )
            label_token = _compose_label_token(entry, variant_name)
            if len(entry.compose) > 1 and label_token == entry.name:
                fallback_variant = entry.name.replace('_', '-')
            else:
                fallback_variant = variant_name or entry.name.replace('_', '-')
            fallback_project_name = 'di-effect-{}'.format(str(fallback_variant).replace('_', '-'))
            specs.append(
                ComposeSpec(
                    stack_name=entry.name,
                    label_token=label_token,
                    compose_rel=compose_rel,
                    project_name=compose_project_name(
                        compose_rel,
                        fallback=fallback_project_name,
                        root=root,
                    ),
                )
            )
    return tuple(specs)


def _compiled_literal_patterns(
    root: Path,
) -> Tuple[Tuple[Tuple[str, Pattern[str]], ...], Tuple[Tuple[str, Pattern[str]], ...]]:
    compose_specs = _registry_compose_specs(root)
    path_literals = [
        (f'{spec.label_token} compose path', spec.compose_rel) for spec in compose_specs
    ]
    path_literals.append(('autonomy runtime image', autonomy_gate_image()))
    project_literals = [
        (f'{spec.label_token} compose project name', spec.project_name) for spec in compose_specs
    ]
    path_patterns = tuple(
        (label, re.compile(re.escape(literal)))
        for label, literal in _dedupe_literals(tuple(path_literals))
    )
    project_patterns = tuple(
        (
            label,
            re.compile(rf'(?<![A-Za-z0-9_./-]){re.escape(literal)}(?![A-Za-z0-9_./-])'),
        )
        for label, literal in _dedupe_literals(tuple(project_literals))
    )
    literal_patterns = path_patterns + project_patterns
    whole_file_patterns = []
    for spec in compose_specs:
        if spec.label_token != 'autonomy':  # noqa: S105
            continue
        whole_file_patterns.append(
            (
                f'raw {spec.label_token} docker-gate command copy',
                re.compile(
                    rf'docker\s+compose\s+--project-name\s+{re.escape(spec.project_name)}\s+-f\s+{re.escape(spec.compose_rel)}',
                    re.IGNORECASE | re.MULTILINE,
                ),
            )
        )
    return literal_patterns, tuple(whole_file_patterns)


def _discover_stack_compose_files(root: Path, stack_name: str) -> Tuple[str, ...]:
    stack_root = root / 'tools' / stack_name
    if not stack_root.is_dir():
        return ()
    found = set()
    for pattern in _TOOLS_COMPOSE_GLOBS:
        for path in stack_root.glob(pattern):
            if path.is_file():
                found.add(path.relative_to(root).as_posix())
    return tuple(sorted(found))


def _default_compose_specs() -> Tuple[DefaultComposeSpec, ...]:
    specs = []
    for project_attr in sorted(dir(tool_stack_defaults)):
        if not project_attr.endswith('_COMPOSE_PROJECT_NAME'):
            continue
        compose_attr = project_attr.replace('_PROJECT_NAME', '_REL')
        compose_rel = getattr(tool_stack_defaults, compose_attr, None)
        project_name = getattr(tool_stack_defaults, project_attr, None)
        if not isinstance(compose_rel, str) or not isinstance(project_name, str):
            continue
        specs.append(
            DefaultComposeSpec(
                module_rel=_DEFAULTS_MODULE_REL,
                compose_attr=compose_attr,
                project_attr=project_attr,
                compose_rel=compose_rel,
                project_name=project_name,
            )
        )
    return tuple(specs)


def _collect_default_constant_issues(root: Path) -> List[str]:
    registry_compose = {
        compose_rel
        for entry in TOOL_STACK_REGISTRY
        for compose_rel in entry.compose
        if str(compose_rel).strip()
    }
    issues = []
    for spec in _default_compose_specs():
        compose_path = root / spec.compose_rel
        if spec.compose_rel not in registry_compose:
            issues.append(
                f'{spec.module_rel}: {spec.compose_attr}={spec.compose_rel!r} is not declared in {TOOL_STACK_REGISTRY_POLICY_PATH}'
            )
        if not compose_path.is_file():
            issues.append(
                f'{spec.module_rel}: {spec.compose_attr}={spec.compose_rel!r} does not exist on disk'
            )
            continue
        declared_name = compose_project_name(
            spec.compose_rel,
            fallback=spec.project_name,
            root=root,
        )
        if declared_name != spec.project_name:
            issues.append(
                f'{spec.module_rel}: {spec.project_attr}={spec.project_name!r} != compose declared {declared_name!r} for {spec.compose_rel}'
            )
    return issues


def _collect_path_issues(  # noqa: C901
    path: Path,
    root: Path,
    *,
    patterns: Optional[Sequence[Tuple[str, Pattern[str]]]] = None,
    whole_file_patterns: Optional[Sequence[Tuple[str, Pattern[str]]]] = None,
) -> List[str]:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        text, lines = read_text_lines(path, encoding='utf-8')
    except OSError:
        return []
    if patterns is None or whole_file_patterns is None:
        patterns, whole_file_patterns = _compiled_literal_patterns(root)
    issues: List[str] = []
    if rel not in SPECIAL_SCAN_PATHS:
        for idx, line in enumerate(lines, 1):
            for label, pattern in patterns:
                if pattern.search(line):
                    issues.append(f'{rel}:{idx} contains hard-coded {label}')
    for label, pattern in whole_file_patterns:
        for match in pattern.finditer(text):
            line_number = text.count('\n', 0, match.start()) + 1
            issues.append(f'{rel}:{line_number} contains {label}')
    return issues


def _iter_tool_stack_dirs(root: Path) -> List[str]:
    tools_root = root / 'tools'
    if not tools_root.is_dir():
        return []
    return sorted(child.name for child in tools_root.iterdir() if child.is_dir())


def _collect_registry_issues(root: Path) -> List[str]:  # noqa: C901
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
        if name not in tool_dirs:
            continue
        surface = tool_stack_runtime_surface(entry)
        expected_readme = f'{stack_prefix}README.md'
        if entry.readme != expected_readme:
            issues.append(f'{registry_rel}: stack `{name}` readme must be {expected_readme}')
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
        discovered_compose = _discover_stack_compose_files(root, name)
        if discovered_compose and entry.compose != discovered_compose:
            issues.append(
                f'{registry_rel}: stack `{name}` compose {entry.compose!r} '
                f'!= discovered {discovered_compose!r}'
            )
        if not surface.unified_launcher:
            issues.append(
                f'{registry_rel}: stack `{name}` has no unified launcher surface; '
                'declare compose or executable launcher metadata'
            )
    return issues


def _run(args: ChangedScopeCliArgs, *, root: Path) -> int:
    patterns, whole_file_patterns = _compiled_literal_patterns(root)
    offenders: List[str] = []
    for path in _resolve_scan_paths(root, args):
        if _is_allowed(path, root):
            continue
        offenders.extend(
            _collect_path_issues(
                path,
                root,
                patterns=patterns,
                whole_file_patterns=whole_file_patterns,
            )
        )
    offenders.extend(_collect_registry_issues(root))
    offenders.extend(_collect_default_constant_issues(root))

    return emit_issue_check_outcome(
        'Tool-stack drift',
        issues=offenders,
        hint=(
            'import concrete tool-stack default constants from '
            'di_effect_tooling.repo.tool_stack.defaults or '
            'read them via di_effect_tooling.repo.tool_stack.print_default; keep '
            '.config/tooling/repo/tool_stack_registry.toml aligned with tools/.'
        ),
    )


# ============================================================================
# Module State
# ============================================================================

main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    run_check=lambda args: _run(args, root=repo_root()),
)

"""Fail if module layout rules are violated in key paths."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import io
import json
import os
import re
import tokenize
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.module_layout_context import context_allowed_top_level_calls
from di_effect_tooling.repo.module_layout_context import context_helpers_private_only
from di_effect_tooling.repo.module_layout_context import context_size_levels
from di_effect_tooling.repo.module_layout_context import context_size_limits
from di_effect_tooling.repo.module_layout_context import context_split_trigger_level
from di_effect_tooling.repo.module_layout_context import context_split_trigger_limits
from di_effect_tooling.repo.module_layout_context import helper_section_for_context
from di_effect_tooling.repo.module_layout_context import promote_context_for_main_guard
from di_effect_tooling.repo.module_layout_docstrings import context_definition_docstrings
from di_effect_tooling.repo.module_layout_targets import iter_module_layout_target_files
from di_effect_tooling.repo.module_layout_targets import path_allowed_top_level_calls
from di_effect_tooling.repo.module_layout_targets import resolve_module_layout_changed_files
from di_effect_tooling.repo.module_layout_targets import resolve_module_layout_context
from di_effect_tooling.repo.module_layout_targets import resolve_module_layout_explicit_target_files
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DIVIDER_LINE = '# ============================================================================'
SCHEMA_PATH = SCRIPT_ROOT / 'rules' / 'lint' / 'module_layout.schema.json'
MIN_CONTENT_SECTIONS = 2
DIVIDER_BLANK_DEFAULT = 1
DIVIDER_BLANK_ADJACENT = 2
DOCSTRING_LABELS = ('Responsibility:', 'Usage:', 'Boundary:')
DOCSTRING_MIN_LINES = 4
DOCSTRING_MAX_LINES = 6
DOCSTRING_BLANK_INDEX = 1
DOCSTRING_CLOSING_QUOTES = ('"""', "'''")
DOCSTRING_IGNORE_DECORATORS = {'overload'}

CACHE_ENV = 'DI_EFFECT_MODULE_LAYOUT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MODULE_LAYOUT_CACHE_PATH'
BASELINE_PATH_ENV = 'DI_EFFECT_MODULE_LAYOUT_BASELINE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/module_layout.json')
DEFAULT_BASELINE_PATH = Path('rules/lint/baselines/module-layout-baseline.json')
_BASELINE_COUNT_PATTERNS = (
    (
        'soft-size',
        re.compile(
            r'^(?P<path>.+?): Module exceeds soft size threshold for (?P<context>[^:]+): '
            r'(?P<count>\d+) > (?P<limit>\d+) non-empty lines$'
        ),
    ),
    (
        'hard-size',
        re.compile(
            r'^(?P<path>.+?): Module exceeds hard size threshold for (?P<context>[^:]+): '
            r'(?P<count>\d+) > (?P<limit>\d+) non-empty lines$'
        ),
    ),
    (
        'exports',
        re.compile(
            r'^(?P<path>.+?): Module exceeds export split trigger for (?P<context>[^:]+): '
            r'len\(__all__\)=(?P<count>\d+) > (?P<limit>\d+)$'
        ),
    ),
    (
        'public-classes',
        re.compile(
            r'^(?P<path>.+?): Module exceeds public class split trigger for (?P<context>[^:]+): '
            r'(?P<count>\d+) > (?P<limit>\d+)$'
        ),
    ),
    (
        'public-functions',
        re.compile(
            r'^(?P<path>.+?): Module exceeds public function split trigger for (?P<context>[^:]+): '
            r'(?P<count>\d+) > (?P<limit>\d+)$'
        ),
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Fail if module layout rules are violated in key paths.',
    add_completion=False,
)

CHANGED_ONLY_OPT = typer.Option(
    False,
    '--changed-only',
    help='Check only changed files (default unless DI_EFFECT_MODULE_LAYOUT_FULL=1).',
)

BASE_OPT = typer.Option(None, '--base', help='Git base ref for changed-only scans.')

HEAD_OPT = typer.Option(None, '--head', help='Git head ref for changed-only scans.')

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Explicit Python files or directories to check.',
)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_OPT,
    base: Optional[str] = BASE_OPT,
    head: Optional[str] = HEAD_OPT,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip module layout checks when inputs are unchanged.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    baseline_path: Optional[str] = typer.Option(
        None,
        '--baseline-path',
        help='Tracked baseline JSON path for historical module-layout debt.',
    ),
    refresh_baseline: bool = typer.Option(
        False,
        '--refresh-baseline',
        help='Rewrite the module-layout baseline from current findings.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the module layout check."""
    args = SimpleNamespace(
        changed_only=changed_only,
        base=base,
        head=head,
        cache=cache,
        cache_path=cache_path,
        baseline_path=baseline_path if isinstance(baseline_path, str) else None,
        refresh_baseline=refresh_baseline if isinstance(refresh_baseline, bool) else False,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    configure_pycache_prefix(SCRIPT_ROOT)
    root = repo_root()
    try:
        schema = _load_schema(SCHEMA_PATH, root=root)
    except (FileNotFoundError, OSError, TypeError, ValueError) as exc:
        emit_check_error('Module layout', reason=str(exc))
        return 2
    baseline_path_resolved = _resolve_baseline_path(root, schema, args.baseline_path)
    if not args.changed_only and not _full_scan_allowed():
        args.changed_only = True
        emit_check_notice(
            'Module layout',
            notice=(
                'defaulting to --changed-only; set DI_EFFECT_MODULE_LAYOUT_FULL=1 for full scan'
            ),
        )
    targets = _resolve_targets(root, schema)

    target_files = None
    explicit_target_files = _resolve_explicit_target_files(root, args.paths, schema)
    if explicit_target_files is not None:
        target_files = explicit_target_files
        if target_files == []:
            emit_check_skip('Module layout', reason='no explicit governed code files')
            return 0
    elif args.changed_only:
        target_files = _resolve_target_files(root, schema, base=args.base, head=args.head)
        if target_files == []:
            return 0

    cache_enabled = (
        args.changed_only and target_files is not None and _resolve_cache_enabled(args.cache)
    )
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(target_files, schema)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_check_skip('Module layout', reason='cache hit')
                return 0

    offenders, warnings = _collect_results(root, schema, target_files, targets)
    offender_items = _baseline_issue_items(root=root, items=offenders)
    if bool(args.refresh_baseline):
        _write_baseline(
            baseline_path_resolved,
            tool='module-layout',
            items=offender_items,
        )
        emit_check_success(
            'Module layout',
            detail='baseline written to {0} ({1} entries)'.format(
                format_path(baseline_path_resolved, root),
                len(offender_items),
            ),
        )
        return 0
    baseline_items = _resolve_baseline_items(
        path=baseline_path_resolved,
        default_path=_default_baseline_path(schema),
        root=root,
    )
    if baseline_items is None:
        return 2
    new_issue_items = _new_module_layout_items(
        current_items=offender_items,
        baseline_items=baseline_items,
    )
    effective_offenders = _filtered_issue_items(root=root, items=offenders, allowed=new_issue_items)

    _emit_issue_report(
        'Module Layout Warnings',
        status='warning',
        root=root,
        items=warnings,
    )
    if effective_offenders:
        _emit_issue_report(
            'Module Layout',
            status='failed',
            root=root,
            items=effective_offenders,
            level='error',
        )
        return 1

    if offenders:
        emit_check_notice('Module layout', notice='findings matched baseline; no new findings')
    if (
        cache_enabled
        and cache_entries is not None
        and not warnings
        and not effective_offenders
        and fingerprint
    ):
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_check_success('Module layout')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve cache enablement from CLI/env defaults."""
    return resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path from CLI/env defaults."""
    return resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'module_layout'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _baseline_payload(*, tool: str, items: Set[str]) -> str:
    """Serialize one module-layout baseline payload."""
    payload = {
        'version': 1,
        'tool': tool,
        'format': 'keys-v1',
        'items': sorted(items),
    }
    return json.dumps(payload, indent=2, sort_keys=True) + '\n'


def _write_baseline(path: Path, *, tool: str, items: Set[str]) -> None:
    """Persist one module-layout baseline file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, _baseline_payload(tool=tool, items=items), encoding='utf-8')


def _load_baseline(path: Path, *, root: Path) -> Optional[Set[str]]:
    """Load one module-layout baseline payload."""
    display_path = format_path(path, root)
    try:
        payload = json.loads(read_text(path, encoding='utf-8', errors='replace'))
    except OSError as exc:
        emit_check_error(
            'Module layout',
            reason='failed to read baseline: {0} ({1})'.format(display_path, str(exc)),
        )
        return None
    except json.JSONDecodeError:
        emit_check_error(
            'Module layout',
            reason='baseline is not valid JSON: {0}'.format(display_path),
        )
        return None
    items = payload.get('items') if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        emit_check_error(
            'Module layout',
            reason='baseline must contain an item list: {0}'.format(display_path),
        )
        return None
    values: Set[str] = set()
    for item in items:
        if not isinstance(item, str):
            emit_check_error(
                'Module layout',
                reason='baseline contains a non-string item: {0}'.format(display_path),
            )
            return None
        token = item.strip()
        if token:
            values.add(token)
    return values


def _default_baseline_path(schema: dict) -> Path:
    """Return the default module-layout baseline path from schema or fallback."""
    baseline = schema.get('baseline')
    if isinstance(baseline, dict):
        raw_path = baseline.get('path')
        if isinstance(raw_path, str) and raw_path.strip():
            return Path(raw_path.strip())
    return DEFAULT_BASELINE_PATH


def _resolve_baseline_path(root: Path, schema: dict, value: Optional[str]) -> Path:
    """Resolve the effective module-layout baseline path."""
    token = value or os.environ.get(BASELINE_PATH_ENV)
    candidate = Path(token) if token else _default_baseline_path(schema)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _resolve_baseline_items(*, path: Path, default_path: Path, root: Path) -> Optional[Set[str]]:
    """Load baseline items or treat a missing default baseline as zero debt."""
    if path.exists():
        return _load_baseline(path, root=root)
    default_resolved = (
        default_path if default_path.is_absolute() else (root / default_path).resolve()
    )
    if path == default_resolved:
        return set()
    emit_check_error(
        'Module layout', reason='baseline not found: {0}'.format(format_path(path, root))
    )
    return None


def _baseline_issue_items(*, root: Path, items: List[Tuple[Path, List[str]]]) -> Set[str]:
    """Flatten issue tuples into baseline item strings."""
    flattened: Set[str] = set()
    for path, messages in items:
        rel = path.relative_to(root).as_posix()
        for message in messages:
            flattened.add(f'{rel}: {message}')
    return flattened


def _parse_module_layout_count_key(item: str) -> Optional[Tuple[Tuple[str, str, str, int], int]]:
    """Parse one numeric module-layout issue into a comparable key/count pair."""
    token = item.strip().replace('\\', '/')
    for kind, pattern in _BASELINE_COUNT_PATTERNS:
        match = pattern.match(token)
        if match is None:
            continue
        signature = (
            match.group('path'),
            kind,
            match.group('context'),
            int(match.group('limit')),
        )
        return signature, int(match.group('count'))
    return None


def _baseline_issue_state(items: Set[str]) -> SimpleNamespace:
    """Return parsed baseline state for exact and numeric issue items."""
    numeric: Dict[Tuple[str, str, str, int], int] = {}
    exact: Set[str] = set()
    for item in items:
        parsed = _parse_module_layout_count_key(item)
        if parsed is None:
            exact.add(item.strip().replace('\\', '/'))
            continue
        signature, count = parsed
        numeric[signature] = max(numeric.get(signature, 0), count)
    return SimpleNamespace(numeric=numeric, exact=exact)


def _new_module_layout_items(*, current_items: Set[str], baseline_items: Set[str]) -> Set[str]:
    """Return module-layout issues that exceed the tracked baseline."""
    baseline = _baseline_issue_state(baseline_items)
    new_items: Set[str] = set()
    for item in current_items:
        normalized = item.strip().replace('\\', '/')
        parsed = _parse_module_layout_count_key(normalized)
        if parsed is None:
            if normalized not in baseline.exact:
                new_items.add(normalized)
            continue
        signature, count = parsed
        if count > baseline.numeric.get(signature, 0):
            new_items.add(normalized)
    return new_items


def _filtered_issue_items(
    *,
    root: Path,
    items: List[Tuple[Path, List[str]]],
    allowed: Set[str],
) -> List[Tuple[Path, List[str]]]:
    """Filter issue tuples to the subset present in `allowed` baseline item strings."""
    filtered: List[Tuple[Path, List[str]]] = []
    for path, messages in items:
        rel = path.relative_to(root).as_posix()
        kept = [
            message for message in messages if f'{rel}: {message}'.replace('\\', '/') in allowed
        ]
        if kept:
            filtered.append((path, kept))
    return filtered


def _script_token() -> Optional[str]:
    """Return a fingerprint token for this script."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return f'{Path(__file__).resolve().as_posix()}:{stat.st_mtime_ns}:{stat.st_size}'


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append stat tokens for paths, returning success."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append(f'{path.as_posix()}:{stat.st_mtime_ns}:{stat.st_size}')
    return True


def _compute_fingerprint(target_files: List[Path], schema: dict) -> Optional[str]:
    """Compute a cache fingerprint for inputs and schema."""
    tokens = [f'version:{CACHE_VERSION}']
    script_token = _script_token()
    if script_token:
        tokens.append(f'script:{script_token}')
    if SCHEMA_PATH.exists() and not _append_stat_tokens(tokens, [SCHEMA_PATH]):
        return None
    if schema:
        tokens.append('schema:loaded')
    if not _append_stat_tokens(tokens, sorted(path.resolve() for path in target_files)):
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path], cache_entries: Optional[dict], fingerprint: str
) -> None:
    """Update cache entries with the latest fingerprint."""
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _script_import_violations(tree: ast.Module) -> List[str]:
    """Return script import violations."""
    issues: List[str] = []
    allowed_blocks = 3
    import_blocks = 0
    in_import_block = False
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if not in_import_block:
                import_blocks += 1
                in_import_block = True
                if import_blocks > allowed_blocks:
                    issues.append('Import appears after non-import statement')
            continue
        if in_import_block:
            in_import_block = False
    return issues


def _module_import_violations(tree: ast.Module) -> List[str]:
    """Return module import violations."""
    issues: List[str] = []
    saw_non_import = False
    seen_import = False
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if saw_non_import and seen_import:
                issues.append('Import appears after non-import statement')
            seen_import = True
            continue
        saw_non_import = True
    return issues


def _import_block_violations(tree: ast.Module, context: str) -> List[str]:
    """Return import block violations."""
    if context in ('script', 'tool', 'example', 'entrypoint'):
        return _script_import_violations(tree)
    return _module_import_violations(tree)


def _last_import_line(tree: ast.Module) -> Optional[int]:
    """Return last import line."""
    lines = [node.lineno for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
    return max(lines) if lines else None


def _all_assign_lines(tree: ast.Module) -> List[int]:
    """Return __all__ assignment line numbers."""
    lines: List[int] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == '__all__':
                    lines.append(node.lineno)
        elif (
            isinstance(node, (ast.AnnAssign, ast.AugAssign))
            and isinstance(node.target, ast.Name)
            and node.target.id == '__all__'
        ):
            lines.append(node.lineno)
    return lines


def _all_assign_line(tree: ast.Module) -> Optional[int]:
    """Return first __all__ assign line."""
    lines = _all_assign_lines(tree)
    return min(lines) if lines else None


def _is_all_assign(node: ast.AST) -> bool:
    """Return whether all assign."""
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == '__all__':
                return True
    elif (
        isinstance(node, (ast.AnnAssign, ast.AugAssign))
        and isinstance(node.target, ast.Name)
        and node.target.id == '__all__'
    ):
        return True
    return False


def _first_public_def_line(tree: ast.Module) -> Optional[int]:
    """Return first public def line."""
    return next(
        (
            node.lineno
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and not node.name.startswith('_')
        ),
        None,
    )


def _public_defs(tree: ast.Module) -> List[str]:
    """Return public defs."""
    return [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and not node.name.startswith('_')
    ]


def _public_class_defs(tree: ast.Module) -> List[str]:
    """Return top-level public class definitions."""
    return [
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef) and not node.name.startswith('_')
    ]


def _public_function_defs(tree: ast.Module) -> List[str]:
    """Return top-level public function definitions."""
    names: List[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith(
            '_'
        ):
            names.append(node.name)
    return names


def _all_entries(tree: ast.Module) -> Optional[List[str]]:
    """Build all entries."""
    for node in tree.body:
        if not _is_all_assign(node):
            continue
        value = getattr(node, 'value', None)
        if not isinstance(value, (ast.List, ast.Tuple)):
            return None
        entries: List[str] = []
        for elt in value.elts:
            try:
                entry = ast.literal_eval(elt)
            except (TypeError, ValueError, SyntaxError):
                return None
            if not isinstance(entry, str):
                return None
            entries.append(entry)
        return entries
    return None


def _public_export_violations(tree: ast.Module, context: str) -> List[str]:
    """Return public export violations."""
    if context != 'library':
        return []
    public_defs = _public_defs(tree)
    if not public_defs:
        return []
    if _all_assign_line(tree) is None:
        return ['Missing __all__ export list for public definitions']
    all_entries = _all_entries(tree)
    if all_entries is None:
        return []
    missing = [name for name in public_defs if name not in all_entries]
    if not missing:
        return []
    return [f'__all__ missing public definitions: {", ".join(missing)}']


def _is_optional_call(node: ast.AST) -> bool:
    """Return whether optional call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == 'optional') or (
        isinstance(func, ast.Attribute) and func.attr == 'optional'
    )


def _optional_handle_violations(tree: ast.Module, context: str) -> List[str]:
    """Return optional handle violations."""
    if context != 'library':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        name = target.id
        if name.startswith('_'):
            continue
        if _is_optional_call(node.value):
            issues.append('Optional dependency handles must be private (prefix underscore)')
            break
    return issues


def _trivial_alias_violations(tree: ast.Module, context: str) -> List[str]:
    """Return trivial alias violations."""
    if context != 'library':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = None
        value = None
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                continue
            target = node.targets[0]
            value = node.value
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            value = node.value
        if not isinstance(target, ast.Name) or not isinstance(value, ast.Name):
            continue
        target_name = target.id
        if target_name.startswith('__'):
            continue
        if target_name.startswith('_') and target_name.lstrip('_') == value.id:
            issues.append('Trivial alias with leading underscore is not allowed')
            break
    return issues


def _assign_targets(node: ast.Assign) -> List[str]:
    """Return assign target names."""
    names: List[str] = []
    for target in node.targets:
        if isinstance(target, ast.Name):
            names.append(target.id)
    return names


def _collect_defined_names(tree: ast.Module) -> List[str]:
    """Return defined names excluding __all__."""
    names: List[str] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
            continue
        if isinstance(node, ast.Assign) and not _is_all_assign(node):
            names.extend(_assign_targets(node))
            continue
        if (
            isinstance(node, (ast.AnnAssign, ast.AugAssign))
            and not _is_all_assign(node)
            and isinstance(node.target, ast.Name)
        ):
            names.append(node.target.id)
            continue
    return names


def _collect_imported_names(tree: ast.Module) -> List[str]:
    """Return imported names."""
    names: List[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.append(alias.asname or alias.name)
            continue
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.append(alias.asname or alias.name)
    return names


def _pure_forwarding_module_issue(tree: ast.Module) -> Optional[str]:
    """Return a pure forwarding-module issue message if detected."""
    all_entries = _all_entries(tree)
    if not all_entries:
        return None
    if _collect_defined_names(tree):
        return None
    imported = _collect_imported_names(tree)
    if all(entry in imported for entry in all_entries):
        return 'Pure forwarding module is not allowed outside compat boundary'
    return None


def _pure_forwarding_module_violations(tree: ast.Module, path: Path, context: str) -> List[str]:
    """Return pure forwarding-module violations."""
    if context != 'library':
        return []
    if 'di_effect_compat' in str(path):
        return []
    issue = _pure_forwarding_module_issue(tree)
    return [issue] if issue else []


def _is_trivial_wrapper(node: ast.AST) -> bool:
    """Return whether node is a trivial wrapper function."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    if _is_wrapper_exempt(node):
        return False
    call = _wrapper_call(node)
    if call is None:
        return False
    return _call_matches_params(call, node.args)


def _is_wrapper_exempt(node: ast.AST) -> bool:
    """Return whether wrapper checks should be skipped."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return True
    return bool(node.name.startswith('_') or ast.get_docstring(node) or node.decorator_list)


def _wrapper_call(node: ast.AST) -> Optional[ast.Call]:
    """Return the wrapper call if the body is a single return call."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if len(node.body) != 1:
        return None
    stmt = node.body[0]
    if not isinstance(stmt, ast.Return):
        return None
    call = stmt.value
    if not isinstance(call, ast.Call) or call.keywords:
        return None
    return call


def _call_matches_params(call: ast.Call, args: ast.arguments) -> bool:
    """Return whether call args match the function parameters."""
    if args.vararg or args.kwarg or args.kwonlyargs:
        return False
    params = [arg.arg for arg in args.args]
    if any(not isinstance(arg, ast.Name) for arg in call.args):
        return False
    arg_names = [arg.id for arg in call.args]
    return params == arg_names


def _trivial_wrapper_violations(tree: ast.Module, context: str) -> List[str]:
    """Return trivial wrapper violations."""
    if context != 'library':
        return []
    for node in tree.body:
        if _is_trivial_wrapper(node):
            return ['Trivial public wrapper must add rationale or inline logic']
    return []


def _is_docstring(node: ast.AST) -> bool:
    """Return whether docstring."""
    if not isinstance(node, ast.Expr):
        return False
    value = node.value
    if type(value).__name__ == 'Str' and isinstance(getattr(value, 's', None), str):
        return True
    constant_type = getattr(ast, 'Constant', None)
    if constant_type is None:
        return False
    return isinstance(value, constant_type) and isinstance(value.value, str)


def _docstring_present(tree: ast.Module) -> bool:
    """Return docstring present."""
    return ast.get_docstring(tree) is not None


def _docstring_summary_violations(summary: str) -> List[str]:
    """Return docstring summary violations."""
    issues: List[str] = []
    if not summary:
        issues.append('Module docstring summary line is required')
    if any(summary.startswith(label) for label in DOCSTRING_LABELS):
        issues.append('Module docstring first line must be a summary, not a label')
    return issues


def _docstring_blank_line_violations(lines: List[str]) -> List[str]:
    """Return docstring blank line violations."""
    blank_indexes = [idx for idx, line in enumerate(lines) if line.strip() == '']
    if blank_indexes and blank_indexes != [DOCSTRING_BLANK_INDEX]:
        return ['Module docstring must use a single blank line after summary']
    return []


def _docstring_label_lines(lines: List[str]) -> List[str]:
    """Return docstring label lines."""
    start = 1
    if len(lines) > 1 and lines[1].strip() == '':
        start = 2
    return lines[start:]


def _docstring_label_violations(label_lines: List[str]) -> List[str]:
    """Return docstring label violations."""
    issues: List[str] = []
    if len(label_lines) != len(DOCSTRING_LABELS):
        issues.append('Module docstring must include Responsibility, Usage, Boundary lines')
        return issues
    for expected, line in zip(DOCSTRING_LABELS, label_lines):
        if not line.startswith(expected):
            issues.append(f'Module docstring line must start with "{expected}"')
            continue
        if not line[len(expected) :].strip():
            issues.append(f'Module docstring line "{expected}" must include content')
    return issues


def _module_docstring_node(tree: ast.Module) -> Optional[ast.Expr]:
    """Return module docstring node."""
    if not tree.body:
        return None
    node = tree.body[0]
    if not _is_docstring(node):
        return None
    if not isinstance(node, ast.Expr):
        return None
    return node


def _docstring_quote_violations(
    lines: List[str],
    tree: ast.Module,
    context: str,
) -> List[str]:
    """Return docstring quote violations."""
    if context != 'library':
        return []
    node = _module_docstring_node(tree)
    if node is None:
        return []
    span = _module_docstring_token_span('\n'.join(lines))
    if span is None:
        return []
    start, end = span
    if end is None or end <= start:
        return []
    closing_line = lines[end - 1].strip()
    if closing_line not in DOCSTRING_CLOSING_QUOTES:
        return ['Module docstring closing quotes must be on their own line']
    return []


def _module_docstring_token_span(source: str) -> Optional[Tuple[int, int]]:
    """Return the start and end line numbers for the module docstring token."""
    ignored = {
        tokenize.COMMENT,
        tokenize.DEDENT,
        tokenize.INDENT,
        tokenize.NL,
        tokenize.NEWLINE,
    }
    try:
        for token_info in tokenize.generate_tokens(io.StringIO(source).readline):
            if token_info.type == tokenize.STRING:
                return token_info.start[0], token_info.end[0]
            if token_info.type == tokenize.ENDMARKER:
                return None
            if token_info.type in ignored:
                continue
            return None
    except (IndentationError, tokenize.TokenError):
        return None
    return None


def _docstring_format_violations(tree: ast.Module, context: str) -> List[str]:
    """Return docstring format violations."""
    if context != 'library':
        return []
    docstring = ast.get_docstring(tree)
    if docstring is None:
        return []
    lines = docstring.splitlines()
    if not lines:
        return ['Module docstring must not be empty']
    issues: List[str] = []
    if len(lines) < DOCSTRING_MIN_LINES or len(lines) > DOCSTRING_MAX_LINES:
        issues.append('Module docstring must be 4-6 lines total')
    issues.extend(_docstring_summary_violations(lines[0].strip()))
    issues.extend(_docstring_blank_line_violations(lines))
    label_lines = _docstring_label_lines(lines)
    issues.extend(_docstring_label_violations(label_lines))
    return issues


def _private_docstring_reason_violations(_tree: ast.Module, _context: str) -> List[str]:
    """Return private docstring reason violations."""
    return []


def _decorator_base_name(node: ast.AST) -> str:
    """Return base decorator name."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _is_docstring_optional(node: ast.AST) -> bool:
    """Return whether docstring should be skipped."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for decorator in node.decorator_list:
        if _decorator_base_name(decorator) in DOCSTRING_IGNORE_DECORATORS:
            return True
    return False


def _function_docstring_violations(tree: ast.Module, context: str, schema: dict) -> List[str]:
    """Return function/class docstring violations."""
    policy = context_definition_docstrings(schema, context)
    if policy == 'none':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        name = node.name
        is_private = name.startswith('_')
        if policy == 'public-only' and is_private:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_docstring_optional(
            node
        ):
            continue
        if ast.get_docstring(node) is None:
            kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
            access = 'private' if is_private else 'public'
            issues.append(f'Missing docstring for {access} {kind} "{name}"')
    return issues


def _divider_status(lines: List[str]) -> bool:
    """Return divider status."""
    return any(line.rstrip() == DIVIDER_LINE for line in lines)


def _divider_pair_violations(lines: List[str]) -> List[str]:
    """Return divider pair violations."""
    issues: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        while header_idx < len(lines) and lines[header_idx].strip() == '':
            header_idx += 1
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            issues.append('Section divider must be followed by a section header')
            idx = header_idx
            continue
        trailer_idx = header_idx + 1
        while trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            trailer_idx += 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            issues.append('Section header must be closed by a divider line')
            idx = trailer_idx
            continue
        idx = trailer_idx + 1
    return issues


def _skip_blank_lines(lines: List[str], idx: int) -> int:
    """Return skip blank lines."""
    while idx < len(lines) and lines[idx].strip() == '':
        idx += 1
    return idx


def _count_blank_before(lines: List[str], idx: int) -> Tuple[int, int]:
    """Return count blank before."""
    return _count_blank_in_direction(lines, idx, step=-1)


def _count_blank_after(lines: List[str], idx: int) -> Tuple[int, int]:
    """Return count blank after."""
    return _count_blank_in_direction(lines, idx, step=1)


def _count_blank_in_direction(lines: List[str], idx: int, *, step: int) -> Tuple[int, int]:
    """Count adjacent blank lines in one direction from an anchor index."""
    count = 0
    cursor = idx + step
    while 0 <= cursor < len(lines) and lines[cursor].strip() == '':
        count += 1
        cursor += step
    return count, cursor


def _collect_top_level_nodes(tree: ast.Module) -> List[Tuple[str, int, int]]:
    """Return collect top level nodes."""
    nodes: List[Tuple[str, int, int]] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        end = getattr(node, 'end_lineno', start)
        kind = 'other'
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = 'def'
        nodes.append((kind, start, end))
    return nodes


def _nearest_previous_node(
    nodes: List[Tuple[str, int, int]], line: int
) -> Optional[Tuple[str, int, int]]:
    """Return nearest previous node."""
    return _nearest_node(nodes, line, use_previous=True)


def _nearest_next_node(
    nodes: List[Tuple[str, int, int]], line: int
) -> Optional[Tuple[str, int, int]]:
    """Return nearest next node."""
    return _nearest_node(nodes, line, use_previous=False)


def _nearest_node(
    nodes: List[Tuple[str, int, int]],
    line: int,
    *,
    use_previous: bool,
) -> Optional[Tuple[str, int, int]]:
    """Return nearest top-level node around one line."""
    nearest: Optional[Tuple[str, int, int]] = None
    for node in nodes:
        if use_previous:
            if node[2] < line and (nearest is None or node[2] > nearest[2]):
                nearest = node
            continue
        if node[1] > line and (nearest is None or node[1] < nearest[1]):
            nearest = node
    return nearest


def _divider_blank_requirement(node: Optional[Tuple[str, int, int]]) -> int:
    """Return divider blank requirement."""
    if node is not None and node[0] == 'def':
        return DIVIDER_BLANK_ADJACENT
    return DIVIDER_BLANK_DEFAULT


def _divider_spacing_message(required: int, position: str) -> str:
    """Return divider spacing message."""
    if required == DIVIDER_BLANK_ADJACENT:
        return (
            f'Divider block must be {position} by two blank lines when adjacent to a '
            'top-level def/class'
        )
    return f'Divider block must be {position} by a single blank line'


def _has_section(lines: List[str], name: str) -> bool:
    """Return whether a section header exists."""
    return any(section_name == name for section_name, _, _ in _extract_sections(lines))


def _is_entrypoint_path(path: Path) -> bool:
    """Return whether a path is a package entrypoint."""
    return path.name in ('__main__.py', 'cli.py')


def _is_main_guard(node: ast.AST) -> bool:
    """Return whether node represents __name__ == '__main__'."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    left = test.left
    right = test.comparators[0]

    def _is_name(expr: ast.AST) -> bool:
        return isinstance(expr, ast.Name) and expr.id == '__name__'

    def _is_main(expr: ast.AST) -> bool:
        return isinstance(expr, ast.Constant) and expr.value == '__main__'

    return (_is_name(left) and _is_main(right)) or (_is_name(right) and _is_main(left))


def _has_main_guard(tree: ast.Module) -> bool:
    """Return whether the module includes a __main__ guard."""
    return any(_is_main_guard(node) for node in tree.body)


def _divider_spacing_before(
    lines: List[str], nodes: List[Tuple[str, int, int]], idx: int
) -> List[str]:
    """Return divider spacing before."""
    issues: List[str] = []
    blank_before, before_idx = _count_blank_before(lines, idx)
    if before_idx < 0:
        return issues
    divider_line = idx + 1
    prev_node = _nearest_previous_node(nodes, divider_line)
    required = _divider_blank_requirement(prev_node)
    if blank_before != required:
        issues.append(_divider_spacing_message(required, 'preceded'))
    return issues


def _divider_spacing_after(
    lines: List[str], nodes: List[Tuple[str, int, int]], trailer_idx: int
) -> List[str]:
    """Return divider spacing after."""
    issues: List[str] = []
    blank_after, after_idx = _count_blank_after(lines, trailer_idx)
    if after_idx >= len(lines):
        return issues
    trailer_line = trailer_idx + 1
    next_node = _nearest_next_node(nodes, trailer_line)
    required = _divider_blank_requirement(next_node)
    if blank_after != required:
        issues.append(_divider_spacing_message(required, 'followed'))
    return issues


def _divider_spacing_violations(lines: List[str], tree: ast.Module) -> List[str]:
    """Return divider spacing violations."""
    issues: List[str] = []
    nodes = _collect_top_level_nodes(tree)
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue

        header_idx = idx + 1
        if header_idx < len(lines) and lines[header_idx].strip() == '':
            issues.append('Blank line between divider and section header is not allowed')
            header_idx = _skip_blank_lines(lines, header_idx)
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            idx = header_idx
            continue

        trailer_idx = header_idx + 1
        if trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            issues.append('Blank line between section header and divider is not allowed')
            trailer_idx = _skip_blank_lines(lines, trailer_idx)
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue

        issues.extend(_divider_spacing_before(lines, nodes, idx))
        issues.extend(_divider_spacing_after(lines, nodes, trailer_idx))

        idx = trailer_idx + 1
    return issues


def _extract_sections(lines: List[str]) -> List[Tuple[str, int, int]]:
    """Return extract sections."""
    sections: List[Tuple[str, int, int]] = []
    idx = 0
    while idx < len(lines) - 2:
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        if not lines[header_idx].startswith('# '):
            idx += 1
            continue
        trailer_idx = header_idx + 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue
        name = lines[header_idx].lstrip('#').strip()
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        sections.append((name, idx, content_end))
        idx = content_end
    return sections


def _section_order_violations(
    lines: List[str],
    context: str,
    schema: dict,
) -> List[str]:
    """Return section order violations."""
    issues: List[str] = []
    contexts = schema.get('contexts', {})
    context_spec = contexts.get(context)
    if context_spec is None:
        return issues
    order = context_spec.get('order', [])
    allow_unknown = bool(context_spec.get('allow_unknown', False))
    aliases = schema.get('aliases', {})
    section_names = [
        _normalize_section_name(name, context=context, order=order, aliases=aliases)
        for name, _, _ in _extract_sections(lines)
    ]
    last_index = -1
    for name in section_names:
        if name not in order:
            if not allow_unknown:
                issues.append(f'Unknown section "{name}" for context "{context}"')
            continue
        idx = order.index(name)
        if idx < last_index:
            issues.append(f'Section order violation: "{name}" appears out of order')
            continue
        last_index = idx
    return issues


def _normalize_section_name(
    name: str,
    *,
    context: str,
    order: List[str],
    aliases: dict,
) -> str:
    """Return canonical section name for schema checks."""
    normalized = str(aliases.get(name, name))
    if context == 'test' and normalized not in order:
        return 'Tests'
    return normalized


def _load_schema(path: Path, *, root: Optional[Path] = None) -> dict:
    """Load schema."""
    display_path = format_path(path, root or SCRIPT_ROOT)
    if not path.exists():
        reason = 'schema not found: {0}'.format(display_path)
        raise FileNotFoundError(reason)
    try:
        raw_text = read_text(path, encoding='utf-8')
    except OSError as exc:
        reason = 'failed to read schema: {0} ({1})'.format(display_path, str(exc))
        raise OSError(reason) from exc
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        reason = 'invalid schema JSON: {0} ({1}: line {2} column {3})'.format(
            display_path,
            exc.msg,
            exc.lineno,
            exc.colno,
        )
        raise ValueError(reason) from exc
    if not isinstance(data, dict):
        reason = 'schema must be a JSON object: {0}'.format(display_path)
        raise TypeError(reason)
    return data


def _non_empty_line_count(lines: List[str]) -> int:
    """Return non empty line count."""
    return sum(1 for line in lines if line.strip())


def _divider_required(tree: ast.Module, _lines: List[str], _context: str) -> bool:
    """Return divider required."""
    if not any(not _is_docstring(node) for node in tree.body):
        return False

    defs = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    first_def_line = min((node.lineno for node in defs), default=None)
    has_public_defs = any(not node.name.startswith('_') for node in defs)
    has_private_defs = any(node.name.startswith('_') for node in defs)

    has_constants = False
    has_module_state = False
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and not _is_all_assign(
            node
        ):
            if first_def_line is None or node.lineno < first_def_line:
                has_constants = True
            elif node.lineno > first_def_line:
                has_module_state = True

    content_sections = 0
    if has_constants:
        content_sections += 1
    if has_public_defs:
        content_sections += 1
    if has_private_defs:
        content_sections += 1
    if has_module_state:
        content_sections += 1

    return content_sections >= MIN_CONTENT_SECTIONS


def _empty_section_violations(lines: List[str]) -> List[str]:
    """Return empty section violations."""
    issues: List[str] = []
    for name, start, end in _extract_sections(lines):
        content_start = start + 3
        has_content = False
        for line in lines[content_start:end]:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            has_content = True
            break
        if not has_content:
            issues.append(f'Empty section "{name}" is not allowed')
    return issues


def _section_repeat_violations(lines: List[str]) -> List[str]:
    """Return section repeat violations."""
    issues: List[str] = []
    seen = {}
    for name, _, _ in _extract_sections(lines):
        seen[name] = seen.get(name, 0) + 1
    for name, count in seen.items():
        if count > 1:
            issues.append(f'Section "{name}" must not repeat within a module')
    return issues


def _exports_section_violations(lines: List[str]) -> List[str]:
    """Return exports section violations."""
    issues: List[str] = []
    for name, start, end in _extract_sections(lines):
        if name != 'Public API':
            continue
        content_start = start + 3
        for line in lines[content_start:end]:
            if line.lstrip().startswith('__all__'):
                issues.append('__all__ must be in an "Exports" section, not "Public API"')
                break
    return issues


def _exports_all_placement_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return __all__ placement violations for Exports sections."""
    if context not in {'library', 'script', 'example'}:
        return []

    assign_lines = _all_assign_lines(tree)
    if not assign_lines:
        return []

    exports_section = None
    for name, start, end in _extract_sections(lines):
        if name == 'Exports':
            exports_section = (start + 3, end)
            break

    if exports_section is None:
        return ['__all__ requires an "Exports" section when dividers are used']

    start, end = exports_section
    for line in assign_lines:
        idx = line - 1
        if idx < start or idx >= end:
            return ['__all__ must be defined in the "Exports" section']

    return []


def _exports_section_content_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return exports section content violations."""
    if context not in {'library', 'script', 'example'}:
        return []

    exports_section = None
    for name, start, end in _extract_sections(lines):
        if name == 'Exports':
            exports_section = (start + 3, end)
            break

    if exports_section is None:
        return []

    start, end = exports_section
    has_all = False
    issues: List[str] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        lineno = getattr(node, 'lineno', None)
        if lineno is None:
            continue
        idx = lineno - 1
        if idx < start or idx >= end:
            continue
        if isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == '__all__' for t in node.targets):
                has_all = True
                continue
        elif (
            isinstance(node, (ast.AnnAssign, ast.AugAssign))
            and isinstance(node.target, ast.Name)
            and node.target.id == '__all__'
        ):
            has_all = True
            continue
        issues.append('Exports section must contain only __all__ assignments')
        break

    if not has_all:
        issues.append('Exports section must define __all__')

    return issues


def _typer_cli_assignments(tree: ast.Module) -> List[Tuple[int, int, str]]:
    """Return top-level Typer assignments with their line ranges."""
    assignments: List[Tuple[int, int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Call):
            call = node.value
        else:
            continue
        func = call.func
        if not isinstance(func, ast.Attribute):
            continue
        if not isinstance(func.value, ast.Name) or func.value.id != 'typer':
            continue
        if func.attr not in ('Typer', 'Option', 'Argument'):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        end = getattr(node, 'end_lineno', None) or start
        assignments.append((start, end, func.attr))
    return assignments


def _typer_app_placement_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Typer app placement violations."""
    if context not in ('script', 'tool', 'entrypoint'):
        return []
    assignments = _typer_cli_assignments(tree)
    if not assignments:
        return []

    cli_start = None
    cli_end = None
    for name, start, end in _extract_sections(lines):
        if name == 'CLI':
            cli_start = start + 3
            cli_end = end
            break

    if cli_start is None or cli_end is None:
        return ['Missing CLI section for Typer app/options']

    issues: List[str] = []
    for start, end, kind in assignments:
        start_idx = start - 1
        end_idx = end - 1
        if start_idx < cli_start or end_idx >= cli_end:
            label = 'app' if kind == 'Typer' else kind.lower()
            issues.append(f'Typer {label} must be defined in the CLI section')
    return issues


def _is_app_decorator(node: ast.AST) -> bool:
    """Return whether decorator targets app.command/callback."""
    target = node
    if isinstance(node, ast.Call):
        target = node.func
    if not isinstance(target, ast.Attribute):
        return False
    if target.attr not in ('command', 'callback'):
        return False
    value = target.value
    return isinstance(value, ast.Name) and value.id == 'app'


def _is_mcp_tool_decorator(node: ast.AST) -> bool:
    """Return whether decorator targets mcp.tool."""
    target = node
    if isinstance(node, ast.Call):
        target = node.func
    if not isinstance(target, ast.Attribute):
        return False
    if target.attr != 'tool':
        return False
    return isinstance(target.value, ast.Name) and target.value.id == 'mcp'


def _typer_command_placement_violations(  # noqa: C901 - explicit lint reporting
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Typer command placement violations."""
    if context not in ('script', 'tool', 'entrypoint'):
        return []
    commands: List[Tuple[int, int, str]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not any(_is_app_decorator(dec) for dec in node.decorator_list):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        end = getattr(node, 'end_lineno', None) or start
        commands.append((start, end, node.name))

    if not commands:
        return []

    cli_start = None
    cli_end = None
    for name, start, end in _extract_sections(lines):
        if name == 'CLI':
            cli_start = start + 3
            cli_end = end
            break

    if cli_start is None or cli_end is None:
        return ['Missing CLI section for Typer commands']

    issues: List[str] = []
    for start, end, name in commands:
        start_idx = start - 1
        end_idx = end - 1
        if start_idx < cli_start or end_idx >= cli_end:
            issues.append(f'Typer command "{name}" must be defined in the CLI section')
    return issues


def _is_main_guard_test(test: ast.AST) -> bool:
    """Return whether test is __name__ == '__main__'."""
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    left = test.left
    right = test.comparators[0]
    if not isinstance(left, ast.Name) or left.id != '__name__':
        return False
    return isinstance(right, ast.Constant) and right.value == '__main__'


def _main_guard_start(tree: ast.Module) -> Optional[int]:
    """Return main guard start line."""
    for node in tree.body:
        if isinstance(node, ast.If) and _is_main_guard_test(node.test):
            return getattr(node, 'lineno', None)
    return None


def _main_section_bounds(lines: List[str]) -> Tuple[Optional[int], Optional[int]]:
    """Return Main section bounds."""
    for name, start, end in _extract_sections(lines):
        if name == 'Main':
            return start + 3, end
    return None, None


def _main_def_line(tree: ast.Module) -> Optional[int]:
    """Return main() definition line."""
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name == 'main':
            return getattr(node, 'lineno', None)
    return None


def _main_section_presence_issue(
    *,
    main_def_start: Optional[int],
    guard_start: Optional[int],
    main_start: Optional[int],
    main_end: Optional[int],
) -> Optional[str]:
    """Return Main section presence issue."""
    if (main_def_start is not None or guard_start is not None) and (
        main_start is None or main_end is None
    ):
        return 'Missing Main section for main()/__main__ block'
    if guard_start is not None and main_def_start is None:
        return 'Missing main() for __main__ block'
    if main_def_start is not None and not (main_start <= main_def_start <= main_end):
        return 'main() must be defined in the Main section'
    if guard_start is not None and not (main_start <= guard_start <= main_end):
        return '__main__ block must be in the Main section'
    return None


def _main_section_content_issue(
    tree: ast.Module,
    *,
    main_start: int,
    main_end: int,
) -> Optional[str]:
    """Return Main section content issue."""
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        if start < main_start or start > main_end:
            continue
        name = getattr(node, 'name', '')
        if name != 'main':
            return 'Main section must only contain main()'
    return None


def _main_section_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Main section violations."""
    if context not in ('script', 'tool', 'example', 'entrypoint'):
        return []
    issues: List[str] = []
    main_start, main_end = _main_section_bounds(lines)
    main_def_start = _main_def_line(tree)
    guard_start = _main_guard_start(tree)

    issue = _main_section_presence_issue(
        main_def_start=main_def_start,
        guard_start=guard_start,
        main_start=main_start,
        main_end=main_end,
    )
    if issue:
        issues.append(issue)
        return issues

    if main_start is not None and main_end is not None:
        issue = _main_section_content_issue(tree, main_start=main_start, main_end=main_end)
        if issue:
            issues.append(issue)
    return issues


def _script_public_helper_violations(
    tree: ast.Module,
    context: str,
    path: Path,
    root: Path,
) -> List[str]:
    """Return script public helper violations."""
    if context not in ('script', 'tool'):
        return []
    rel_parts = path.relative_to(root).parts
    if '_shared' in rel_parts:
        return []
    cli_names: Set[str] = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if any(
            _is_app_decorator(dec) or _is_mcp_tool_decorator(dec) for dec in node.decorator_list
        ):
            cli_names.add(node.name)
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = node.name
        if name == 'main' or name.startswith('_') or name in cli_names:
            continue
        issues.append(f'Script helper "{name}" must be private (prefix underscore)')
    return issues


def _public_private_violations(tree: ast.Module) -> List[str]:
    """Return public private violations."""
    issues: List[str] = []
    saw_private = False
    saw_public_after_private = False
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name
            if name.startswith('_'):
                if not saw_public_after_private:
                    saw_private = True
                continue
            if saw_private:
                saw_public_after_private = True
    if saw_public_after_private:
        issues.append('Public definitions appear after private helpers')
    return issues


def _public_in_helpers_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
    schema: dict,
) -> List[str]:
    """Return public definitions placed in helper sections."""
    if not context_helpers_private_only(schema, context):
        return []
    target_section = _helper_section_for_context(schema, context)
    if target_section is None:
        return []

    issues: List[str] = []
    for name, start, end in _extract_sections(lines):
        if name != target_section:
            continue
        content_start = start + 3
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if node.name.startswith('_'):
                continue
            line = getattr(node, 'lineno', None)
            if line is None:
                continue
            if content_start <= line - 1 < end:
                issues.append(
                    f'Public definition "{node.name}" must not live in the {target_section} section'
                )
        break
    return issues


def _helper_section_for_context(schema: dict, context: str) -> Optional[str]:
    """Return helper section name for context."""
    return helper_section_for_context(schema, context)


def _helper_section_name_violations(lines: List[str], context: str, schema: dict) -> List[str]:
    """Return helper section name violations."""
    expected = _helper_section_for_context(schema, context)
    if expected is None:
        return []
    disallowed = 'Helpers' if expected == 'Private Helpers' else 'Private Helpers'
    sections = {name for name, _, _ in _extract_sections(lines)}
    if disallowed not in sections:
        return []
    if context == 'library':
        message = (
            'Library modules must use "Private Helpers"; '
            '"Helpers" is reserved for entrypoints/scripts/tools/examples/tests'
        )
    else:
        message = (
            'Entrypoints/scripts/tools/examples/tests must use "Helpers"; '
            '"Private Helpers" is reserved for library modules'
        )
    return [message]


def _public_docstring_warnings(_tree: ast.Module, _context: str) -> List[str]:
    """Return public teaching API docstring warnings."""
    return []


def _module_state_violations(tree: ast.Module) -> List[str]:
    """Return module state violations."""
    issues: List[str] = []
    saw_def = False
    saw_state = False
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if saw_state:
                issues.append('Module state must be contiguous at end (defs after state)')
                break
            saw_def = True
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            if saw_def:
                saw_state = True
            continue
    return issues


def _top_level_call_name(node: ast.AST) -> Optional[str]:
    """Return a dotted top-level call name when available."""
    if isinstance(node, ast.Name):
        return node.id
    if not isinstance(node, ast.Attribute):
        return None
    root = _top_level_call_name(node.value)
    if root is None:
        return node.attr
    return f'{root}.{node.attr}'


def _side_effect_violations(
    tree: ast.Module,
    context: str,
    *,
    root: Path,
    path: Path,
    schema: dict,
) -> List[str]:
    """Return side effect violations."""
    allowed_calls = set(context_allowed_top_level_calls(schema, context))
    allowed_calls.update(path_allowed_top_level_calls(root, path, schema))
    issues: List[str] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call_name = _top_level_call_name(node.value.func)
            if call_name is not None and call_name in allowed_calls:
                continue
        if isinstance(node, ast.Expr):
            issues.append('Import-time expression (side effect) is not allowed')
            break
    return issues


def _module_size_violations(
    lines: List[str],
    context: str,
    schema: dict,
    *,
    targeted: bool,
) -> Tuple[List[str], List[str]]:
    """Return module size issues and warnings for one file."""
    soft_limit, hard_limit = context_size_limits(schema, context)
    soft_level, hard_level = context_size_levels(schema, context)
    line_count = _non_empty_line_count(lines)
    issues: List[str] = []
    warnings: List[str] = []
    if hard_limit and line_count > hard_limit:
        _append_severity_message(
            issues,
            warnings,
            level=hard_level or 'error',
            message=f'Module exceeds hard size threshold for {context}: {line_count} > {hard_limit} non-empty lines',
        )
        return issues, warnings
    if soft_limit and line_count > soft_limit:
        _append_severity_message(
            issues,
            warnings,
            level=soft_level or ('error' if targeted else 'warning'),
            message=f'Module exceeds soft size threshold for {context}: {line_count} > {soft_limit} non-empty lines',
        )
    return issues, warnings


def _module_surface_violations(
    tree: ast.Module, context: str, schema: dict
) -> Tuple[List[str], List[str]]:
    """Return split-trigger issues and warnings for one module surface."""
    max_exports, max_public_classes, max_public_functions = context_split_trigger_limits(
        schema,
        context,
    )
    level = context_split_trigger_level(schema, context) or 'error'
    issues: List[str] = []
    warnings: List[str] = []
    all_entries = _all_entries(tree)
    if max_exports and all_entries is not None and len(all_entries) > max_exports:
        _append_severity_message(
            issues,
            warnings,
            level=level,
            message=f'Module exceeds export split trigger for {context}: len(__all__)={len(all_entries)} > {max_exports}',
        )
    public_classes = _public_class_defs(tree)
    if max_public_classes and len(public_classes) > max_public_classes:
        _append_severity_message(
            issues,
            warnings,
            level=level,
            message=f'Module exceeds public class split trigger for {context}: {len(public_classes)} > {max_public_classes}',
        )
    public_functions = _public_function_defs(tree)
    if max_public_functions and len(public_functions) > max_public_functions:
        _append_severity_message(
            issues,
            warnings,
            level=level,
            message=f'Module exceeds public function split trigger for {context}: {len(public_functions)} > {max_public_functions}',
        )
    return issues, warnings


def _append_severity_message(
    issues: List[str],
    warnings: List[str],
    *,
    level: str,
    message: str,
) -> None:
    """Append one message to the matching severity bucket."""
    if level == 'warning':
        warnings.append(message)
        return
    issues.append(message)


def _check_file(
    root: Path,
    path: Path,
    schema: dict,
    *,
    targeted: bool,
) -> Tuple[List[str], List[str]]:
    """Return check file."""
    text = read_text(path, encoding='utf-8')
    lines = text.splitlines()
    has_divider = _divider_status(lines)
    context = resolve_module_layout_context(root, path, schema)

    issues: List[str] = []
    warnings: List[str] = []

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        issues.append(f'Parse error: {exc.msg} (line {exc.lineno})')
        return issues, warnings

    promoted = promote_context_for_main_guard(schema, context)
    if promoted and _has_main_guard(tree):
        context = promoted

    if not _docstring_present(tree):
        issues.append('Missing module docstring')

    issues.extend(_docstring_format_violations(tree, context))
    issues.extend(_docstring_quote_violations(lines, tree, context))
    issues.extend(_private_docstring_reason_violations(tree, context))
    issues.extend(_function_docstring_violations(tree, context, schema))
    issues.extend(_import_block_violations(tree, context))
    issues.extend(_side_effect_violations(tree, context, root=root, path=path, schema=schema))

    all_line = _all_assign_line(tree)
    if all_line is not None:
        last_import = _last_import_line(tree)
        if last_import is not None and all_line <= last_import:
            issues.append('__all__ must appear after imports')
        first_public = _first_public_def_line(tree)
        if first_public is not None and all_line > first_public:
            issues.append('__all__ must appear before public definitions')

    issues.extend(_public_export_violations(tree, context))
    issues.extend(_optional_handle_violations(tree, context))
    issues.extend(_trivial_alias_violations(tree, context))
    issues.extend(_pure_forwarding_module_violations(tree, path, context))
    issues.extend(_trivial_wrapper_violations(tree, context))
    if context == 'library':
        issues.extend(_public_private_violations(tree))
        issues.extend(_module_state_violations(tree))

    if _divider_required(tree, lines, context) and not has_divider:
        issues.append('Missing section dividers for module structure')
    if has_divider:
        issues.extend(_divider_pair_violations(lines))
        issues.extend(_divider_spacing_violations(lines, tree))
        issues.extend(_empty_section_violations(lines))
        issues.extend(_helper_section_name_violations(lines, context, schema))
        issues.extend(_exports_section_violations(lines))
        issues.extend(_exports_all_placement_violations(tree, lines, context))
        issues.extend(_exports_section_content_violations(tree, lines, context))
        issues.extend(_section_order_violations(lines, context, schema))
        issues.extend(_section_repeat_violations(lines))
        issues.extend(_typer_app_placement_violations(tree, lines, context))
        issues.extend(_typer_command_placement_violations(tree, lines, context))
        issues.extend(_main_section_violations(tree, lines, context))
        issues.extend(_script_public_helper_violations(tree, context, path, root))
        issues.extend(_public_in_helpers_violations(tree, lines, context, schema))

    size_issues, size_warnings = _module_size_violations(
        lines,
        context,
        schema,
        targeted=targeted,
    )
    issues.extend(size_issues)
    warnings.extend(size_warnings)
    surface_issues, surface_warnings = _module_surface_violations(tree, context, schema)
    issues.extend(surface_issues)
    warnings.extend(surface_warnings)
    warnings.extend(_public_docstring_warnings(tree, context))

    return issues, warnings


def _full_scan_allowed() -> bool:
    """Return full scan allowed."""
    return get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False)


def _resolve_targets(root: Path, schema: dict) -> List[Path]:
    """Resolve targets."""
    return iter_module_layout_target_files(root, schema)


def _resolve_explicit_target_files(
    root: Path,
    paths: List[Path],
    schema: dict,
) -> Optional[List[Path]]:
    """Resolve explicit file/directory arguments into target Python files."""
    return resolve_module_layout_explicit_target_files(root, paths, schema)


def _resolve_target_files(
    root: Path, schema: dict, *, base: Optional[str], head: Optional[str]
) -> Optional[List[Path]]:
    """Resolve target files."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        emit_check_notice(
            'Module layout',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return None
    target_files = resolve_module_layout_changed_files(root, changed, schema)
    if not target_files:
        emit_check_skip('Module layout', reason='no changed governed code files')
        return []
    return target_files


def _collect_results(
    root: Path,
    schema: dict,
    target_files: Optional[List[Path]],
    targets: List[Path],
) -> Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]:
    """Return collect results."""
    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []
    paths = target_files if target_files is not None else targets
    targeted = target_files is not None
    for path in paths:
        issues, warn = _check_file(root, path, schema, targeted=targeted)
        if issues:
            offenders.append((path, issues))
        if warn:
            warnings.append((path, warn))
    return offenders, warnings


def _emit_issue_report(
    title: str,
    *,
    status: str,
    root: Path,
    items: List[Tuple[Path, List[str]]],
    level: str = 'info',
) -> None:
    """Emit one human-facing module-layout issue report."""
    if not items:
        return
    bullets = []
    for path, messages in items:
        rel = path.relative_to(root).as_posix()
        for message in messages:
            bullets.append(f'{rel}: {message}')
    emit_report(
        render_report(
            title,
            [
                render_section(
                    'Summary',
                    rows=[
                        ('Status', status),
                        ('Files', len(items)),
                        ('Issues', len(bullets)),
                    ],
                ),
                render_section('Issues', bullets=bullets),
            ],
        ),
        level=level,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

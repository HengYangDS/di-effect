"""Fail if module layout rules are violated in key paths."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TESTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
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
TARGET_DIRS = (
    PACKAGES_DIRNAME,
    TESTS_DIRNAME,
    SCRIPTS_DIRNAME,
    EXAMPLES_DIRNAME,
    TOOLS_DIRNAME,
)
HELPER_SECTION_BY_CONTEXT = {
    'library': 'Private Helpers',
    'script': 'Helpers',
    'tool': 'Helpers',
    'entrypoint': 'Helpers',
    'example': 'Helpers',
    'test': 'Helpers',
}
PUBLIC_IN_HELPERS_CONTEXTS = {'library', 'script', 'tool', 'entrypoint', 'example'}
SCRIPT_BOOTSTRAP_CALLS = {'configure_pycache_prefix'}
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
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/module_layout.json')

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
        schema = _load_schema(SCHEMA_PATH)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        emit_line(str(exc))
        return 1
    if not args.changed_only and not _full_scan_allowed():
        args.changed_only = True
        emit_check_notice(
            'Module layout',
            notice=(
                'defaulting to --changed-only; set DI_EFFECT_MODULE_LAYOUT_FULL=1 for full scan'
            ),
        )
    targets = _resolve_targets(root)

    target_files = None
    explicit_target_files = _resolve_explicit_target_files(root, args.paths)
    if explicit_target_files is not None:
        target_files = explicit_target_files
        if target_files == []:
            emit_check_skip('Module layout', reason='no explicit Python files under target paths')
            return 0
    elif args.changed_only:
        target_files = _resolve_target_files(root, base=args.base, head=args.head)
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

    _emit_issue_report(
        'Module Layout Warnings',
        status='warning',
        root=root,
        items=warnings,
    )
    if offenders:
        _emit_issue_report(
            'Module Layout',
            status='failed',
            root=root,
            items=offenders,
            level='error',
        )
        return 1

    if cache_enabled and cache_entries is not None and not warnings and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_line('Module layout check passed.')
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


def _script_token() -> Optional[str]:
    """Return a fingerprint token for this script."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append stat tokens for paths, returning success."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(target_files: List[Path], schema: dict) -> Optional[str]:
    """Compute a cache fingerprint for inputs and schema."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    script_token = _script_token()
    if script_token:
        tokens.append('script:{0}'.format(script_token))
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
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not (
            node.name.startswith('_')
        ):
            return node.lineno
    return None


def _public_defs(tree: ast.Module) -> List[str]:
    """Return public defs."""
    names: List[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not (
            node.name.startswith('_')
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
            if not (isinstance(elt, ast.Constant) and isinstance(elt.value, str)):
                return None
            entries.append(elt.value)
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
    return ['__all__ missing public definitions: {0}'.format(', '.join(missing))]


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


def _iter_py_files(root: Path) -> Iterable[Path]:
    """Return iter py files."""
    return iter_repo_paths_by_suffix(root, suffixes=['.py'])


def _is_docstring(node: ast.AST) -> bool:
    """Return whether docstring."""
    if not isinstance(node, ast.Expr):
        return False
    value = node.value
    if hasattr(ast, 'Constant'):
        return isinstance(value, ast.Constant) and isinstance(value.value, str)
    return isinstance(value, ast.Str)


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
    start = getattr(node, 'lineno', None)
    end = getattr(node, 'end_lineno', None)
    if start is None or end is None:
        return []
    if end <= start:
        return []
    closing_line = lines[end - 1].strip()
    if closing_line not in DOCSTRING_CLOSING_QUOTES:
        return ['Module docstring closing quotes must be on their own line']
    return []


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


def _function_docstring_violations(tree: ast.Module, context: str) -> List[str]:
    """Return function/class docstring violations."""
    if context in ('test', 'other'):
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        name = node.name
        is_private = name.startswith('_')
        if context == 'library' and is_private:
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


def _load_schema(path: Path) -> dict:
    """Load schema."""
    if not path.exists():
        message = f'Module layout schema not found: {path}'
        raise FileNotFoundError(message)
    data = json.loads(read_text(path, encoding='utf-8'))
    if not isinstance(data, dict):
        raise TypeError('Module layout schema must be a JSON object.')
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
    if context not in ('script', 'tool', 'entrypoint'):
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
) -> List[str]:
    """Return public definitions placed in helper sections."""
    if context not in PUBLIC_IN_HELPERS_CONTEXTS:
        return []
    target_section = _helper_section_for_context(context)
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


def _helper_section_for_context(context: str) -> Optional[str]:
    """Return helper section name for context."""
    return HELPER_SECTION_BY_CONTEXT.get(context)


def _helper_section_name_violations(lines: List[str], context: str) -> List[str]:
    """Return helper section name violations."""
    expected = _helper_section_for_context(context)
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


def _side_effect_violations(tree: ast.Module, context: str) -> List[str]:
    """Return side effect violations."""
    issues: List[str] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        if (
            context in ('script', 'tool', 'example', 'entrypoint')
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id in SCRIPT_BOOTSTRAP_CALLS
        ):
            continue
        if isinstance(node, ast.Expr):
            issues.append('Import-time expression (side effect) is not allowed')
            break
    return issues


def _context_for_path(root: Path, path: Path) -> str:
    """Return context for path."""
    rel = path.relative_to(root)
    if not rel.parts:
        return 'other'
    head = rel.parts[0]
    if head == PACKAGES_DIRNAME:
        if _is_entrypoint_path(path):
            return 'entrypoint'
        return 'library'
    if head == SCRIPTS_DIRNAME:
        return 'script'
    if head == TOOLS_DIRNAME:
        return 'tool'
    if head == EXAMPLES_DIRNAME:
        return 'example'
    if head == TESTS_DIRNAME:
        return 'test'
    return 'other'


def _check_file(root: Path, path: Path, schema: dict) -> Tuple[List[str], List[str]]:
    """Return check file."""
    text = read_text(path, encoding='utf-8')
    lines = text.splitlines()
    has_divider = _divider_status(lines)
    context = _context_for_path(root, path)

    issues: List[str] = []
    warnings: List[str] = []

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        issues.append(f'Parse error: {exc.msg} (line {exc.lineno})')
        return issues, warnings

    if context == 'library' and _has_main_guard(tree):
        context = 'entrypoint'

    if not _docstring_present(tree):
        issues.append('Missing module docstring')

    issues.extend(_docstring_format_violations(tree, context))
    issues.extend(_docstring_quote_violations(lines, tree, context))
    issues.extend(_private_docstring_reason_violations(tree, context))
    issues.extend(_function_docstring_violations(tree, context))
    issues.extend(_import_block_violations(tree, context))
    issues.extend(_side_effect_violations(tree, context))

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
        issues.extend(_helper_section_name_violations(lines, context))
        issues.extend(_exports_section_violations(lines))
        issues.extend(_exports_all_placement_violations(tree, lines, context))
        issues.extend(_exports_section_content_violations(tree, lines, context))
        issues.extend(_section_order_violations(lines, context, schema))
        issues.extend(_section_repeat_violations(lines))
        issues.extend(_typer_app_placement_violations(tree, lines, context))
        issues.extend(_typer_command_placement_violations(tree, lines, context))
        issues.extend(_main_section_violations(tree, lines, context))
        issues.extend(_script_public_helper_violations(tree, context, path, root))
        issues.extend(_public_in_helpers_violations(tree, lines, context))

    warnings.extend(_public_docstring_warnings(tree, context))

    return issues, warnings


def _full_scan_allowed() -> bool:
    """Return full scan allowed."""
    return get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False)


def _resolve_targets(root: Path) -> List[Path]:
    """Resolve targets."""
    return [root / name for name in TARGET_DIRS if (root / name).exists()]


def _is_target_python_path(root: Path, path: Path) -> bool:
    """Return whether path is a Python file in target top-level directories."""
    if path.suffix != '.py':
        return False
    if not path.exists():
        return False
    try:
        rel_parts = path.relative_to(root).parts
    except ValueError:
        return False
    return bool(rel_parts and rel_parts[0] in TARGET_DIRS)


def _resolve_explicit_target_files(root: Path, paths: List[Path]) -> Optional[List[Path]]:
    """Resolve explicit file/directory arguments into target Python files."""
    if not paths:
        return None
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        candidate = candidate.resolve()
        if candidate.is_file():
            if not _is_target_python_path(root, candidate):
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            resolved.append(candidate)
            continue
        if not candidate.is_dir():
            continue
        for nested in sorted(candidate.rglob('*.py')):
            if not _is_target_python_path(root, nested):
                continue
            if nested in seen:
                continue
            seen.add(nested)
            resolved.append(nested)
    return resolved


def _resolve_target_files(
    root: Path, *, base: Optional[str], head: Optional[str]
) -> Optional[List[Path]]:
    """Resolve target files."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        emit_check_notice(
            'Module layout',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return None
    changed_paths = [(root / path).resolve() for path in changed if path.endswith('.py')]
    target_files = [path for path in changed_paths if _is_target_python_path(root, path)]
    if not target_files:
        emit_check_skip('Module layout', reason='no changed Python files under target paths')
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
    paths = target_files
    if paths is None:
        paths = []
        for target in targets:
            paths.extend(_iter_py_files(target))
    for path in paths:
        issues, warn = _check_file(root, path, schema)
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
        rel = path.relative_to(root)
        for message in messages:
            bullets.append('{0}: {1}'.format(rel, message))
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

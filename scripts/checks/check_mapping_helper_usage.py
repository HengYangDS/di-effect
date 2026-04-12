"""Check that Python mapping readers use canonical mapping helpers only."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
<<<<<<< HEAD
from typing import Protocol
from typing import Set

from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.toml_parser_usage import collect_direct_toml_parser_usage_issues

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Mapping helper usage'
PYTHON_SCAN_ROOTS = (
    Path('packages'),
    Path('scripts'),
    Path('tools'),
)
EXAMPLE_PYTHON_SCAN_ROOTS = (Path('examples'),)
GITHOOK_PYTHON_SCAN_ROOTS = (Path('.githooks'),)
REPO_PYTHON_SCAN_ROOTS = PYTHON_SCAN_ROOTS + EXAMPLE_PYTHON_SCAN_ROOTS + GITHOOK_PYTHON_SCAN_ROOTS
TEST_PYTHON_SCAN_ROOTS = (Path('tests'),)
JSON_FILE_WRITE_SCAN_ROOTS = REPO_PYTHON_SCAN_ROOTS + TEST_PYTHON_SCAN_ROOTS
DIRECT_TOML_PARSER_ALLOWED_PATHS = {
    Path('packages/di-effect-compat/src/di_effect_compat/toml.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py'),
}
DIRECT_LINE_READ_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
}
DIRECT_TEXT_IO_ALLOWED_PATHS: Set[Path] = set()
# The sole non-canonical text-handle boundary outside stdlib text.py is hook bootstrap.
DIRECT_TEXT_HANDLE_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('.githooks/_repo_env.py'),
}
LOAD_TOML_FILE_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/registry.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/config/files.py'),
    Path('scripts/checks/check_resource_schema.py'),
    Path('scripts/generate/generate_resource_registry.py'),
    Path('scripts/generate/resource_tool.py'),
    Path('scripts/run/run_changed_tests.py'),
    Path('tools/data_map/scripts/generate_snapshot.py'),
}
LOAD_JSON_FILE_ALLOWED_PATHS: Set[Path] = set()
LOADERS_FILE_MODULE = 'di_effect_stdlib.config.loaders.files'
LOADERS_PACKAGE = 'di_effect_stdlib.config.loaders'
CONFIG_PACKAGE = 'di_effect_stdlib.config'
TEXT_IO_MODULE = 'di_effect_stdlib.io.text'
WORKFLOW_JSONIO_MODULE = 'di_effect_tooling.workflow.jsonio'
WORKFLOW_PACKAGE = 'di_effect_tooling.workflow'
HOOK_REPO_LOADERS_MODULE = '_hook.repo_loaders'
HOOK_REPO_LOADERS_PACKAGE = '_hook'
HOOK_STDLIB_TEXT_MODULE_LOADER = 'load_stdlib_text_module'
TEST_JSON_MODULE = 'json'
TEST_TOML_MODULE = 'tomllib'
TEST_COMPAT_TOML_MODULE = 'di_effect_compat.toml'
TEST_BOUNDARY_ATTRIBUTE_CHAINS = frozenset(
    {
        'captured.err',
        'captured.out',
        'result.output',
    }
)
DIRECT_TOML_WRITE_ALLOW_MARKERS = (
    'allow_direct_toml_write',
    'Intentionally invalid TOML',
)
CANONICAL_PRIVATE_WRITER_HELPERS = frozenset(
    {
        'append_jsonl_document',
        'append_jsonl_mapping',
        'write_json_document',
        'write_json_mapping',
        'write_toml_mapping',
        'write_toml_text',
    }
)
HELPER_HINT = (
    'replace direct TOML parsing with '
    'di_effect_stdlib.config.loaders.files.parse_toml_mapping, '
    'di_effect_stdlib.config.loaders.files.load_toml_mapping, or '
    'di_effect_stdlib.config.loaders.files.load_optional_toml_mapping; '
    'replace TOML file writes with '
    'di_effect_stdlib.config.loaders.files.write_toml_mapping, or use '
    'di_effect_stdlib.config.loaders.files.write_toml_text when preserving '
    'curated TOML comments/layout; '
    'replace JSON mapping loads with '
    'di_effect_stdlib.config.loaders.files.parse_json_mapping, '
    'di_effect_stdlib.config.loaders.files.load_json_mapping, or '
    'di_effect_stdlib.config.loaders.files.load_optional_json_mapping; '
    'replace general JSON document loads with '
    'di_effect_stdlib.config.loaders.files.parse_json_document or '
    'di_effect_stdlib.config.loaders.files.load_json_document; '
    'replace JSON file writes with '
    'di_effect_stdlib.config.loaders.files.write_json_document or '
    'di_effect_stdlib.config.loaders.files.write_json_mapping; '
    'replace JSONL appends with '
    'di_effect_stdlib.config.loaders.files.append_jsonl_document or '
    'di_effect_stdlib.config.loaders.files.append_jsonl_mapping; '
    'replace JSONL file loads with '
    'di_effect_stdlib.config.loaders.files.parse_jsonl_documents, '
    'di_effect_stdlib.config.loaders.files.parse_jsonl_mappings, '
    'di_effect_stdlib.config.loaders.files.load_jsonl_documents, '
    'di_effect_stdlib.config.loaders.files.load_jsonl_mappings, or '
    'di_effect_stdlib.config.loaders.files.load_optional_jsonl_mappings; '
    'in tests, parse TOML boundary text and files through '
    'di_effect_stdlib.config.loaders.files.parse_toml_mapping or '
    'di_effect_stdlib.config.loaders.files.load_toml_mapping; '
    'do not parse JSON files through json.loads(path.read_text(...)) or '
    'json.loads(read_text(...)); do not parse JSONL files through json.loads(...splitlines()); '
    'do not route fixed JSON mapping loads through retired '
    'di_effect_tooling.workflow.jsonio.load_json_object; '
    'in tests, parse JSON boundary text and files through tests._json helpers '
    '(parse_json_document_text, parse_json_mapping_text, load_json_document_file, '
    'load_json_mapping_file, or load_jsonl_documents); '
    'in tests, write JSON and JSONL fixtures through tests._json helpers '
    '(write_json_document_file, write_json_mapping_file, write_json_text_file, '
    'write_jsonl_documents_file, or write_jsonl_text_file); '
    'do not introduce trivial private wrapper functions around canonical '
    'JSON/JSONL/TOML writer helpers; '
    'replace direct path.read_text(...) with di_effect_stdlib.io.text.read_text; '
    'replace direct path.write_text(...) with di_effect_stdlib.io.text.write_text; '
    'replace direct text handle opens via open(...) or path.open(...) with '
    'di_effect_stdlib.io.text.open_text; in git hooks, use '
    'load_stdlib_text_module().open_text; '
    'replace direct read_text(...).splitlines() or path.read_text(...).splitlines() '
    'with di_effect_stdlib.io.text.read_lines, or use '
    'di_effect_stdlib.io.text.read_text_lines when both whole-text and line views '
    'are required; '
    'reserve di_effect_stdlib.config.loaders.files.load_toml_file for generic '
    'format-dispatch surfaces only, and do not use retired '
    'di_effect_stdlib.config.loaders.files.load_json_file; '
    'replace direct bytes.decode(..., errors="replace") with '
    'di_effect_tooling.process.commands.decode_external_text; '
    'replace direct text-boundary calls that pass errors="replace" with '
    'di_effect_tooling.process.commands.EXTERNAL_TEXT_ERRORS or the '
    'canonical decode_external_text helper'
)
GENERIC_MAPPING_HELPERS = (
    ('load_toml_file', 'fixed TOML mapping reader', LOAD_TOML_FILE_ALLOWED_PATHS),
    ('load_json_file', 'fixed JSON mapping reader', LOAD_JSON_FILE_ALLOWED_PATHS),
)
JSON_WRITE_TEXT_ISSUE = 'direct JSON file write via path.write_text(json.dumps(...))'
JSON_TEXT_HELPER_WRITE_ISSUE = 'direct JSON file write via write_text(json.dumps(...))'
JSON_HANDLE_WRITE_ISSUE = 'direct JSON file write via handle.write(json.dumps(...))'
JSON_DUMP_ISSUE = 'direct JSON file write via json.dump(...)'
TOML_WRITE_TEXT_ISSUE = 'direct TOML file write via path.write_text(...)'
TOML_TEXT_HELPER_WRITE_ISSUE = 'direct TOML file write via write_text(...)'
DIRECT_TEXT_READ_ISSUE = 'direct text file read via path.read_text(...)'
DIRECT_TEXT_WRITE_ISSUE = 'direct text file write via path.write_text(...)'
DIRECT_TEXT_HANDLE_OPEN_ISSUE = 'direct text file handle open via open(...)'
DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE = 'direct text file handle open via path.open(...)'
TEXT_LINE_READ_ISSUE = 'direct line read via read_text(...).splitlines()'
PATH_LINE_READ_ISSUE = 'direct line read via path.read_text(...).splitlines()'
TEXT_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from read_text(...)'
PATH_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from path.read_text(...)'
TEXT_HANDLE_OPEN_TEXT_KEYWORDS = frozenset({'encoding', 'errors', 'newline'})
TEXT_HANDLE_OPEN_IGNORED_BASES = frozenset(
    {'bz2', 'gzip', 'io', 'lzma', 'os', 'tarfile', 'zipfile'}
)
LOSSY_TEXT_ERRORS_ISSUE = 'direct text-boundary call with errors="replace"'
LOSSY_BYTES_DECODE_ISSUE = 'direct bytes decode via value.decode(..., errors="replace")'


def _iter_python_paths(root: Path, rel_roots: Iterable[Path]) -> Iterable[Path]:
    """Yield Python files under the configured scan roots without duplicates."""
    seen: Set[Path] = set()
    for rel_root in rel_roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for path in _iter_python_module_paths(
            base,
            include_extensionless_python=rel_root in GITHOOK_PYTHON_SCAN_ROOTS,
        ):
            rel_path = path.relative_to(root)
            if rel_path in seen:
                continue
            seen.add(rel_path)
            yield path


def _iter_python_module_paths(
    base: Path,
    *,
    include_extensionless_python: bool = False,
) -> Iterable[Path]:
    """Yield Python modules under one base directory."""
    yield from sorted(base.rglob('*.py'))
    if not include_extensionless_python:
        return
    for path in sorted(base.rglob('*')):
        if not path.is_file() or path.suffix:
            continue
        if _has_python_shebang(path):
            yield path


def _has_python_shebang(path: Path) -> bool:
    """Return whether one file starts with a Python shebang."""
    try:
        with open_text(path, encoding='utf-8') as handle:
            first_line = handle.readline()
    except OSError:
        return False
    shebang = str(first_line or '').strip().lower()
    return shebang.startswith('#!') and 'python' in shebang


def _read_python_source(path: Path) -> str:
    """Read one Python source file as canonical UTF-8 text."""
    return read_text(path, encoding='utf-8')


def _iter_disallowed_loader_wildcard_import_issues(tree: ast.AST, rel_path: str) -> Iterable[str]:
    """Yield wildcard-import issues from the canonical loaders module."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            if str(alias.name or '').strip() != '*':
                continue
            yield ('{0}:{1}: wildcard import from {2} hides generic mapping helper usage').format(
                rel_path, node.lineno, module_name
            )


def _iter_disallowed_generic_helper_import_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    helper_name: str,
    issue_subject: str,
) -> Iterable[str]:
    """Yield direct generic-helper import issues for one helper name."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != helper_name:
                continue
            yield ('{0}:{1}: {2} imports generic {3} helper').format(
                rel_path, node.lineno, issue_subject, helper_name
            )


def _mapping_loader_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose mapping helper attributes."""
    aliases: Set[str] = {LOADERS_FILE_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == LOADERS_FILE_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == LOADERS_PACKAGE and local_name:
                    aliases.add('{0}.files'.format(local_name))
                    continue
                if module_name == CONFIG_PACKAGE and local_name:
                    aliases.add('{0}.loaders.files'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name == LOADERS_PACKAGE:
            for alias in node.names:
                imported_name = str(alias.name or '').strip()
                if imported_name != 'files':
                    continue
                local_name = str(alias.asname or alias.name or '').strip()
                if local_name:
                    aliases.add(local_name)
            continue
        if module_name != CONFIG_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'loaders':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add('{0}.files'.format(local_name))
    return aliases


def _mapping_loader_function_aliases(
    tree: ast.AST,
    *,
    helper_names: Set[str],
) -> Dict[str, str]:
    """Return direct function aliases imported from the canonical loaders module."""
    aliases: Dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name not in helper_names:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases[local_name] = imported_name
    return aliases


def _workflow_jsonio_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose workflow jsonio helper attributes."""
    aliases: Set[str] = {WORKFLOW_JSONIO_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == WORKFLOW_JSONIO_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == WORKFLOW_PACKAGE and local_name:
                    aliases.add('{0}.jsonio'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != WORKFLOW_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'jsonio':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _attribute_chain(node: ast.AST) -> str:
    """Return the dotted attribute chain for ``ast.Name``/``ast.Attribute`` nodes."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip()
    if not isinstance(node, ast.Attribute):
        return ''
    prefix = _attribute_chain(node.value)
    if not prefix:
        return str(node.attr or '').strip()
    return '{0}.{1}'.format(prefix, node.attr)


def _function_body_without_docstring(node: ast.AST) -> list[ast.stmt]:
    """Return function body statements without one leading docstring literal."""
    if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
        return []
    body = list(node.body)
    if not body:
        return body
    first = body[0]
    if not isinstance(first, ast.Expr):
        return body
    value = first.value
    if not isinstance(value, ast.Constant) or not isinstance(value.value, str):
        return body
    return body[1:]


def _canonical_private_writer_helper_name(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Dict[str, str],
) -> Optional[str]:
    """Return canonical helper name when one call resolves to a writer helper."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        return function_aliases.get(str(func.id or '').strip())
    if not isinstance(func, ast.Attribute):
        return None
    helper_name = str(func.attr or '').strip()
    if helper_name not in CANONICAL_PRIVATE_WRITER_HELPERS:
        return None
    if _attribute_chain(func.value) not in module_aliases:
        return None
    return helper_name


def _iter_disallowed_workflow_jsonio_helper_import_issues(
    tree: ast.AST,
    rel_path: str,
) -> Iterable[str]:
    """Yield import issues for the retired workflow json object helper."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != WORKFLOW_JSONIO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'load_json_object':
                continue
            yield (
                '{0}:{1}: fixed JSON mapping reader imports retired '
                'workflow jsonio load_json_object helper'
            ).format(rel_path, node.lineno)


def _iter_disallowed_workflow_jsonio_helper_call_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    module_aliases: Set[str],
) -> Iterable[str]:
    """Yield attribute-call issues for the retired workflow json object helper."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if str(func.attr or '').strip() != 'load_json_object':
            continue
        base_chain = _attribute_chain(func.value)
        if base_chain not in module_aliases:
            continue
        yield (
            '{0}:{1}: fixed JSON mapping reader uses retired '
            'workflow jsonio load_json_object helper'
        ).format(rel_path, node.lineno)


def _iter_disallowed_generic_helper_call_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    helper_name: str,
    issue_subject: str,
    module_aliases: Set[str],
) -> Iterable[str]:
    """Yield generic-helper attribute-call issues for one helper name."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if str(func.attr or '').strip() != helper_name:
            continue
        base_chain = _attribute_chain(func.value)
        if base_chain not in module_aliases:
            continue
        yield ('{0}:{1}: {2} uses generic {3} helper').format(
            rel_path, node.lineno, issue_subject, helper_name
        )


def _iter_trivial_private_writer_wrapper_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    module_aliases: Set[str],
    function_aliases: Dict[str, str],
) -> Iterable[str]:
    """Yield issues for private writer wrappers that only forward to canonical helpers."""
    for node in ast.walk(tree):
        if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            continue
        if not str(node.name or '').strip().startswith('_'):
            continue
        body = _function_body_without_docstring(node)
        if len(body) != 1:
            continue
        statement = body[0]
        if isinstance(statement, (ast.Expr, ast.Return)):
            call = statement.value
        else:
            continue
        helper_name = _canonical_private_writer_helper_name(
            call,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
        )
        if helper_name is None:
            continue
        yield ('{0}:{1}: trivial private writer wrapper around canonical helper {2}').format(
            rel_path, node.lineno, helper_name
        )


def _collect_direct_toml_parser_issues(root: Path) -> List[str]:
    """Collect repo-wide direct TOML-parser usage issues outside the canonical layer."""
    return collect_direct_toml_parser_usage_issues(
        root,
        target_paths=_iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS),
        allowed_paths=DIRECT_TOML_PARSER_ALLOWED_PATHS,
    )


def _is_file_read_boundary_source_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves from a repo-side text-file read."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.Subscript):
        return _is_file_read_boundary_source_expr(node.value, tainted_names=tainted_names)
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        attr_name = str(func.attr or '').strip()
        if attr_name == 'read_text':
            return True
        if attr_name == 'splitlines':
            return _is_file_read_boundary_source_expr(func.value, tainted_names=tainted_names)
        return False
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() == 'read_text'
    return False


def _collect_generic_helper_issues(root: Path) -> List[str]:
    """Collect repo-wide generic mapping-helper drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        issues.extend(_iter_disallowed_loader_wildcard_import_issues(tree, rel_path_text))
        module_aliases = _mapping_loader_module_aliases(tree)
        workflow_jsonio_aliases = _workflow_jsonio_module_aliases(tree)
        for helper_name, issue_subject, allowed_paths in GENERIC_MAPPING_HELPERS:
            if rel_path in allowed_paths:
                continue
            issues.extend(
                _iter_disallowed_generic_helper_import_issues(
                    tree,
                    rel_path_text,
                    helper_name=helper_name,
                    issue_subject=issue_subject,
                )
            )
            issues.extend(
                _iter_disallowed_generic_helper_call_issues(
                    tree,
                    rel_path_text,
                    helper_name=helper_name,
                    issue_subject=issue_subject,
                    module_aliases=module_aliases,
                )
            )
        issues.extend(
            _iter_disallowed_workflow_jsonio_helper_import_issues(
                tree,
                rel_path_text,
            )
        )
        issues.extend(
            _iter_disallowed_workflow_jsonio_helper_call_issues(
                tree,
                rel_path_text,
                module_aliases=workflow_jsonio_aliases,
            )
        )
        issues.extend(
            _iter_trivial_private_writer_wrapper_issues(
                tree,
                rel_path_text,
                module_aliases=module_aliases,
                function_aliases=_mapping_loader_function_aliases(
                    tree,
                    helper_names=set(CANONICAL_PRIVATE_WRITER_HELPERS),
                ),
            )
        )
    return issues


def _json_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose json.loads."""
    aliases: Set[str] = {TEST_JSON_MODULE}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            module_name = str(alias.name or '').strip()
            if module_name != TEST_JSON_MODULE:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_load_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.loads."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'loads':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_dump_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.dump."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'dump':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_dumps_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.dumps."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'dumps':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_write_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from di_effect_stdlib.io.text.write_text."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEXT_IO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'write_text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_read_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from di_effect_stdlib.io.text.read_text."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEXT_IO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'read_text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_io_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose di_effect_stdlib.io.text helpers."""
    aliases: Set[str] = {TEXT_IO_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == TEXT_IO_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == 'di_effect_stdlib.io' and local_name:
                    aliases.add('{0}.text'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != 'di_effect_stdlib.io':
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _hook_repo_loaders_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose hook-side repo loader helpers."""
    aliases: Set[str] = {HOOK_REPO_LOADERS_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == HOOK_REPO_LOADERS_MODULE and local_name:
                    aliases.add(local_name)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != HOOK_REPO_LOADERS_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'repo_loaders':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_module_loader_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from hook-side stdlib text module loader."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != HOOK_REPO_LOADERS_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != HOOK_STDLIB_TEXT_MODULE_LOADER:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _is_text_module_loader_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
) -> bool:
    """Return whether one call resolves to the hook-side stdlib text module loader."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != HOOK_STDLIB_TEXT_MODULE_LOADER:
        return False
    return _attribute_chain(func.value) in module_aliases


def _call_mode_value(node: ast.Call) -> Optional[str]:
    """Return the literal mode argument for one file-open call when statically known."""
    func = node.func
    position = 1
    if isinstance(func, ast.Attribute) and str(func.attr or '').strip() == 'open':
        position = 0
    if len(node.args) > position and isinstance(node.args[position], ast.Constant):
        value = node.args[position].value
        if isinstance(value, str):
            return str(value)
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'mode':
            continue
        if not isinstance(keyword.value, ast.Constant):
            continue
        value = keyword.value.value
        if isinstance(value, str):
            return str(value)
    return None


def _call_keyword_names(node: ast.Call) -> Set[str]:
    """Return explicit keyword names for one call."""
    return {str(keyword.arg or '').strip() for keyword in node.keywords if keyword.arg}


def _is_text_handle_open_signature(node: ast.Call) -> bool:
    """Return whether one raw ``open``/``path.open`` call is text-mode oriented."""
    keyword_names = _call_keyword_names(node)
    if keyword_names & TEXT_HANDLE_OPEN_TEXT_KEYWORDS:
        return True
    mode = _call_mode_value(node)
    if mode is not None:
        return 'b' not in mode and '|' not in mode
    if len(node.args) >= 2 or 'mode' in keyword_names:
        return False
    return not ({'fileobj', 'opener'} & keyword_names)


def _direct_text_handle_open_issue_label(node: ast.AST) -> Optional[str]:
    """Return the issue label for one direct text-handle open call."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() != 'open':
            return None
        return DIRECT_TEXT_HANDLE_OPEN_ISSUE if _is_text_handle_open_signature(node) else None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'open':
        return None
    if _attribute_chain(func.value) in TEXT_HANDLE_OPEN_IGNORED_BASES:
        return None
    if not _is_text_handle_open_signature(node):
        return None
    return DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE


def _is_direct_line_read_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
) -> Optional[str]:
    """Return the issue label for one direct text line-read chain."""
    if not isinstance(node, ast.Call):
        return None
    if not isinstance(node.func, ast.Attribute):
        return None
    if str(node.func.attr or '').strip() != 'splitlines':
        return None
    inner = node.func.value
    if not isinstance(inner, ast.Call):
        return None
    func = inner.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() in function_aliases:
            return TEXT_LINE_READ_ISSUE
        return None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'read_text':
        return None
    base_name = _attribute_chain(func.value)
    if base_name in module_aliases:
        return TEXT_LINE_READ_ISSUE
    return PATH_LINE_READ_ISSUE


def _tainted_line_read_issue_label_for_source_expr(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
    tainted_names: Dict[str, str],
) -> Optional[str]:
    """Return the tainted line-read issue label for one file-backed text expression."""
    if isinstance(node, ast.Name):
        return tainted_names.get(str(node.id or '').strip())
    if isinstance(node, ast.Subscript):
        return _tainted_line_read_issue_label_for_source_expr(
            node.value,
            function_aliases=function_aliases,
            module_aliases=module_aliases,
            tainted_names=tainted_names,
        )
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() in function_aliases:
            return TEXT_LINE_READ_TAINT_ISSUE
        return None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'read_text':
        return None
    base_name = _attribute_chain(func.value)
    if base_name in module_aliases:
        return TEXT_LINE_READ_TAINT_ISSUE
    return PATH_LINE_READ_TAINT_ISSUE


class _TextLineReadVisitor(ast.NodeVisitor):
    """Collect file-backed text splitlines drift issues, including taint chains."""

    def __init__(
        self,
        *,
        rel_path: str,
        function_aliases: Set[str],
        module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._function_aliases = function_aliases
        self._module_aliases = module_aliases
        self._issues: List[str] = []
        self._tainted_name_scopes: List[Dict[str, str]] = [{}]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_tainted_names(self) -> Dict[str, str]:
        """Return the current tainted-name mapping."""
        return self._tainted_name_scopes[-1]

    def _push_scope(self) -> None:
        """Push one nested tainted-name scope."""
        self._tainted_name_scopes.append(dict(self._current_tainted_names()))

    def _pop_scope(self) -> None:
        """Pop one nested tainted-name scope."""
        self._tainted_name_scopes.pop()

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by file-backed text reads."""
        issue_label = _tainted_line_read_issue_label_for_source_expr(
            value,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
            tainted_names=self._current_tainted_names(),
        )
        if issue_label is None:
            return
        for target in targets:
            for name in _iter_target_names(target):
                self._current_tainted_names()[name] = issue_label

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:  # noqa: N802
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:  # noqa: N802
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        direct_issue_label = _is_direct_line_read_call(
            node,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
        )
        if direct_issue_label is not None:
            self._issues.append(f'{self._rel_path}:{node.lineno}: {direct_issue_label}')
            self.generic_visit(node)
            return
        if (
            isinstance(node.func, ast.Attribute)
            and str(node.func.attr or '').strip() == 'splitlines'
        ):
            issue_label = _tainted_line_read_issue_label_for_source_expr(
                node.func.value,
                function_aliases=self._function_aliases,
                module_aliases=self._module_aliases,
                tainted_names=self._current_tainted_names(),
            )
            if issue_label is not None:
                self._issues.append(f'{self._rel_path}:{node.lineno}: {issue_label}')
        self.generic_visit(node)


class _DirectTextIoVisitor(ast.NodeVisitor):
    """Collect direct text IO drift issues outside the canonical helper layer."""

    def __init__(
        self,
        *,
        rel_path: str,
        text_io_module_aliases: Set[str],
        loader_function_aliases: Set[str],
        loader_module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._text_io_module_aliases = text_io_module_aliases
        self._loader_function_aliases = loader_function_aliases
        self._loader_module_aliases = loader_module_aliases
        self._issues: List[str] = []
        self._loaded_module_scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_loaded_modules(self) -> Set[str]:
        """Return the current loaded canonical-module names."""
        return self._loaded_module_scopes[-1]

    def _push_scope(self) -> None:
        """Push one nested loaded-module scope."""
        self._loaded_module_scopes.append(set(self._current_loaded_modules()))

    def _pop_scope(self) -> None:
        """Pop one nested loaded-module scope."""
        self._loaded_module_scopes.pop()

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark names that resolve to the hook-side stdlib text module."""
        if not _is_text_module_loader_call(
            value,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return
        for target in targets:
            self._current_loaded_modules().update(_iter_target_names(target))

    def _is_canonical_text_module_expr(self, node: ast.AST) -> bool:
        """Return whether one expression resolves to the canonical text IO module."""
        if _is_text_module_loader_call(
            node,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return True
        base_name = _attribute_chain(node)
        if not base_name:
            return False
        return (
            base_name in self._text_io_module_aliases or base_name in self._current_loaded_modules()
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        func = node.func
        if isinstance(func, ast.Attribute) and not self._is_canonical_text_module_expr(func.value):
            attr_name = str(func.attr or '').strip()
            if attr_name == 'read_text':
                self._issues.append(f'{self._rel_path}:{node.lineno}: {DIRECT_TEXT_READ_ISSUE}')
            elif attr_name == 'write_text':
                self._issues.append(f'{self._rel_path}:{node.lineno}: {DIRECT_TEXT_WRITE_ISSUE}')
        self.generic_visit(node)


class _DirectTextHandleOpenVisitor(ast.NodeVisitor):
    """Collect direct text handle-open drift issues outside canonical helpers."""

    def __init__(self, *, rel_path: str) -> None:
        self._rel_path = rel_path
        self._issues: List[str] = []

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        issue_label = _direct_text_handle_open_issue_label(node)
        if issue_label is not None:
            self._issues.append(f'{self._rel_path}:{node.lineno}: {issue_label}')
        self.generic_visit(node)


def _call_uses_lossy_errors(node: ast.Call) -> bool:
    """Return whether one call passes the literal text error strategy ``replace``."""
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'errors':
            continue
        if isinstance(keyword.value, ast.Constant) and keyword.value.value == 'replace':
            return True
    return False


def _decode_call_uses_lossy_errors(node: ast.Call) -> bool:
    """Return whether one ``decode`` call uses the literal error strategy ``replace``."""
    if not isinstance(node.func, ast.Attribute):
        return False
    if str(node.func.attr or '').strip() != 'decode':
        return False
    if len(node.args) >= 2:
        value = node.args[1]
        if isinstance(value, ast.Constant) and value.value == 'replace':
            return True
    return _call_uses_lossy_errors(node)


class _LossyExternalTextVisitor(ast.NodeVisitor):
    """Collect direct lossy external-text decode issues outside the canonical helper layer."""

    def __init__(self, *, rel_path: str) -> None:
        self._rel_path = rel_path
        self._issues: List[str] = []

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if _decode_call_uses_lossy_errors(node):
            self._issues.append(f'{self._rel_path}:{node.lineno}: {LOSSY_BYTES_DECODE_ISSUE}')
            self.generic_visit(node)
            return
        if _call_uses_lossy_errors(node):
            self._issues.append(f'{self._rel_path}:{node.lineno}: {LOSSY_TEXT_ERRORS_ISSUE}')
        self.generic_visit(node)


def _is_test_boundary_source_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves from a test-side text/file boundary."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.Subscript):
        return _is_test_boundary_source_expr(node.value, tainted_names=tainted_names)
    if isinstance(node, ast.Attribute):
        return _attribute_chain(node) in TEST_BOUNDARY_ATTRIBUTE_CHAINS
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        attr_name = str(func.attr or '').strip()
        if attr_name in {'read_text', 'decode', 'getvalue'}:
            return True
        if attr_name == 'splitlines':
            return _is_test_boundary_source_expr(func.value, tainted_names=tainted_names)
        return False
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() == 'read_text'
    return False


def _is_json_load_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.loads."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'loads':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_dump_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.dump."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'dump':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_dumps_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.dumps."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'dumps':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_serialized_expr(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
    tainted_names: Set[str],
) -> bool:
    """Return whether one expression resolves from json.dumps serialization."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _is_json_serialized_expr(
            node.left,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
            tainted_names=tainted_names,
        ) or _is_json_serialized_expr(
            node.right,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
            tainted_names=tainted_names,
        )
    return _is_json_dumps_call(
        node,
        module_aliases=module_aliases,
        function_aliases=function_aliases,
    )


def _is_file_open_call(node: ast.AST) -> bool:
    """Return whether one call node opens a file handle."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in {'open', 'fdopen'}
    if isinstance(func, ast.Attribute):
        return str(func.attr or '').strip() in {'open', 'fdopen'}
    return False


def _json_dump_target_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the target file handle argument for one json.dump call."""
    if len(node.args) >= 2:
        return node.args[1]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'fp':
            return keyword.value
    return None


def _text_write_content_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the content argument for one di_effect_stdlib.io.text.write_text call."""
    if len(node.args) >= 2:
        return node.args[1]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'content':
            return keyword.value
    return None


def _text_write_path_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the path argument for one di_effect_stdlib.io.text.write_text call."""
    if node.args:
        return node.args[0]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'path':
            return keyword.value
    return None


class _JsonFileWriteVisitor(ast.NodeVisitor):
    """Collect repo-side direct JSON file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        module_aliases: Set[str],
        dump_function_aliases: Set[str],
        dumps_function_aliases: Set[str],
        text_write_function_aliases: Set[str],
        text_write_module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._module_aliases = module_aliases
        self._dump_function_aliases = dump_function_aliases
        self._dumps_function_aliases = dumps_function_aliases
        self._text_write_function_aliases = text_write_function_aliases
        self._text_write_module_aliases = text_write_module_aliases
        self._issues: List[str] = []
        self._serialized_name_scopes: List[Set[str]] = [set()]
        self._file_handle_scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_serialized_names(self) -> Set[str]:
        """Return the current serialized-text taint scope."""
        return self._serialized_name_scopes[-1]

    def _current_file_handles(self) -> Set[str]:
        """Return the current file-handle taint scope."""
        return self._file_handle_scopes[-1]

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by serialized text or file handles."""
        if _is_json_serialized_expr(
            value,
            module_aliases=self._module_aliases,
            function_aliases=self._dumps_function_aliases,
            tainted_names=self._current_serialized_names(),
        ):
            for target in targets:
                for name in _iter_target_names(target):
                    self._current_serialized_names().add(name)
        if not _is_file_open_call(value):
            return
        for target in targets:
            for name in _iter_target_names(target):
                self._current_file_handles().add(name)

    def _push_scope(self, *, extra_file_handles: Iterable[str] = ()) -> None:
        """Push one nested scope inheriting current taint state."""
        self._serialized_name_scopes.append(set(self._current_serialized_names()))
        handles = set(self._current_file_handles())
        handles.update(extra_file_handles)
        self._file_handle_scopes.append(handles)

    def _pop_scope(self) -> None:
        """Pop one nested taint scope."""
        self._serialized_name_scopes.pop()
        self._file_handle_scopes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_With(self, node: ast.With) -> None:  # noqa: N802
        extra_handles: Set[str] = set()
        for item in node.items:
            if item.optional_vars is None or not _is_file_open_call(item.context_expr):
                continue
            extra_handles.update(_iter_target_names(item.optional_vars))
        self._push_scope(extra_file_handles=extra_handles)
        for item in node.items:
            self.visit(item.context_expr)
            for keyword in (
                item.context_expr.keywords if isinstance(item.context_expr, ast.Call) else []
            ):
                self.visit(keyword.value)
        for statement in node.body:
            self.visit(statement)
        self._pop_scope()

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:  # noqa: N802
        extra_handles: Set[str] = set()
        for item in node.items:
            if item.optional_vars is None or not _is_file_open_call(item.context_expr):
                continue
            extra_handles.update(_iter_target_names(item.optional_vars))
        self._push_scope(extra_file_handles=extra_handles)
        for item in node.items:
            self.visit(item.context_expr)
            for keyword in (
                item.context_expr.keywords if isinstance(item.context_expr, ast.Call) else []
            ):
                self.visit(keyword.value)
        for statement in node.body:
            self.visit(statement)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        func = node.func
        if isinstance(func, ast.Attribute):
            attr_name = str(func.attr or '').strip()
            base_name = _attribute_chain(func.value)
            if attr_name == 'write_text':
                content_arg = (
                    _text_write_content_arg(node)
                    if base_name in self._text_write_module_aliases
                    else None
                )
                if content_arg is not None and _is_json_serialized_expr(
                    content_arg,
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                ):
                    self._issues.append(
                        '{0}:{1}: {2}'.format(
                            self._rel_path,
                            node.lineno,
                            JSON_TEXT_HELPER_WRITE_ISSUE,
                        )
                    )
                elif node.args and _is_json_serialized_expr(
                    node.args[0],
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                ):
                    self._issues.append(
                        '{0}:{1}: {2}'.format(
                            self._rel_path,
                            node.lineno,
                            JSON_WRITE_TEXT_ISSUE,
                        )
                    )
            if (
                attr_name == 'write'
                and node.args
                and base_name in self._current_file_handles()
                and _is_json_serialized_expr(
                    node.args[0],
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                )
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_HANDLE_WRITE_ISSUE,
                    )
                )
        if (
            isinstance(func, ast.Name)
            and str(func.id or '').strip() in self._text_write_function_aliases
        ):
            content_arg = _text_write_content_arg(node)
            if content_arg is not None and _is_json_serialized_expr(
                content_arg,
                module_aliases=self._module_aliases,
                function_aliases=self._dumps_function_aliases,
                tainted_names=self._current_serialized_names(),
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_TEXT_HELPER_WRITE_ISSUE,
                    )
                )
        if _is_json_dump_call(
            node,
            module_aliases=self._module_aliases,
            function_aliases=self._dump_function_aliases,
        ):
            target = _json_dump_target_arg(node)
            if (
                isinstance(target, ast.Name)
                and str(target.id or '').strip() in self._current_file_handles()
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_DUMP_ISSUE,
                    )
                )
        self.generic_visit(node)


def _contains_toml_path_literal(node: ast.AST) -> bool:
    """Return whether one expression contains a TOML path literal."""
    for child in ast.walk(node):
        if not isinstance(child, ast.Constant) or not isinstance(child.value, str):
            continue
        value = str(child.value).strip()
        if value.endswith('.toml'):
            return True
    return False


def _is_toml_path_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves to a TOML file path."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    return _contains_toml_path_literal(node)


def _iter_target_names(target: ast.AST) -> Iterable[str]:
    """Yield simple assignment target names."""
    if isinstance(target, ast.Name):
        name = str(target.id or '').strip()
        if name:
            yield name
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            yield from _iter_target_names(item)


class _TomlFileWriteVisitor(ast.NodeVisitor):
    """Collect direct TOML file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        source_lines: list[str],
||||||| cdf0a5b61
=======
from typing import Set

from typing_extensions import Protocol

from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.toml_parser_usage import collect_direct_toml_parser_usage_issues

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Mapping helper usage'
PYTHON_SCAN_ROOTS = (
    Path('packages'),
    Path('scripts'),
    Path('tools'),
)
EXAMPLE_PYTHON_SCAN_ROOTS = (Path('examples'),)
GITHOOK_PYTHON_SCAN_ROOTS = (Path('.githooks'),)
REPO_PYTHON_SCAN_ROOTS = PYTHON_SCAN_ROOTS + EXAMPLE_PYTHON_SCAN_ROOTS + GITHOOK_PYTHON_SCAN_ROOTS
TEST_PYTHON_SCAN_ROOTS = (Path('tests'),)
JSON_FILE_WRITE_SCAN_ROOTS = REPO_PYTHON_SCAN_ROOTS + TEST_PYTHON_SCAN_ROOTS
DIRECT_TOML_PARSER_ALLOWED_PATHS = {
    Path('packages/di-effect-compat/src/di_effect_compat/toml.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py'),
}
DIRECT_LINE_READ_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
}
DIRECT_TEXT_IO_ALLOWED_PATHS: Set[Path] = set()
# The sole non-canonical text-handle boundary outside stdlib text.py is hook bootstrap.
DIRECT_TEXT_HANDLE_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('.githooks/_repo_env.py'),
}
LOAD_TOML_FILE_ALLOWED_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/registry.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/config/files.py'),
    Path('scripts/checks/check_resource_schema.py'),
    Path('scripts/generate/generate_resource_registry.py'),
    Path('scripts/generate/resource_tool.py'),
    Path('scripts/run/run_changed_tests.py'),
    Path('tools/data_map/scripts/generate_snapshot.py'),
}
LOAD_JSON_FILE_ALLOWED_PATHS: Set[Path] = set()
LOADERS_FILE_MODULE = 'di_effect_stdlib.config.loaders.files'
LOADERS_PACKAGE = 'di_effect_stdlib.config.loaders'
CONFIG_PACKAGE = 'di_effect_stdlib.config'
TEXT_IO_MODULE = 'di_effect_stdlib.io.text'
WORKFLOW_JSONIO_MODULE = 'di_effect_tooling.workflow.jsonio'
WORKFLOW_PACKAGE = 'di_effect_tooling.workflow'
HOOK_REPO_LOADERS_MODULE = '_hook.repo_loaders'
HOOK_REPO_LOADERS_PACKAGE = '_hook'
HOOK_STDLIB_TEXT_MODULE_LOADER = 'load_stdlib_text_module'
TEST_JSON_MODULE = 'json'
TEST_TOML_MODULE = 'tomllib'
TEST_COMPAT_TOML_MODULE = 'di_effect_compat.toml'
TEST_BOUNDARY_ATTRIBUTE_CHAINS = frozenset(
    {
        'captured.err',
        'captured.out',
        'result.output',
    }
)
DIRECT_TOML_WRITE_ALLOW_MARKERS = (
    'allow_direct_toml_write',
    'Intentionally invalid TOML',
)
CANONICAL_PRIVATE_WRITER_HELPERS = frozenset(
    {
        'append_jsonl_document',
        'append_jsonl_mapping',
        'write_json_document',
        'write_json_mapping',
        'write_toml_mapping',
        'write_toml_text',
    }
)
HELPER_HINT = (
    'replace direct TOML parsing with '
    'di_effect_stdlib.config.loaders.files.parse_toml_mapping, '
    'di_effect_stdlib.config.loaders.files.load_toml_mapping, or '
    'di_effect_stdlib.config.loaders.files.load_optional_toml_mapping; '
    'replace TOML file writes with '
    'di_effect_stdlib.config.loaders.files.write_toml_mapping, or use '
    'di_effect_stdlib.config.loaders.files.write_toml_text when preserving '
    'curated TOML comments/layout; '
    'replace JSON mapping loads with '
    'di_effect_stdlib.config.loaders.files.parse_json_mapping, '
    'di_effect_stdlib.config.loaders.files.load_json_mapping, or '
    'di_effect_stdlib.config.loaders.files.load_optional_json_mapping; '
    'replace general JSON document loads with '
    'di_effect_stdlib.config.loaders.files.parse_json_document or '
    'di_effect_stdlib.config.loaders.files.load_json_document; '
    'replace JSON file writes with '
    'di_effect_stdlib.config.loaders.files.write_json_document or '
    'di_effect_stdlib.config.loaders.files.write_json_mapping; '
    'replace JSONL appends with '
    'di_effect_stdlib.config.loaders.files.append_jsonl_document or '
    'di_effect_stdlib.config.loaders.files.append_jsonl_mapping; '
    'replace JSONL file loads with '
    'di_effect_stdlib.config.loaders.files.parse_jsonl_documents, '
    'di_effect_stdlib.config.loaders.files.parse_jsonl_mappings, '
    'di_effect_stdlib.config.loaders.files.load_jsonl_documents, '
    'di_effect_stdlib.config.loaders.files.load_jsonl_mappings, or '
    'di_effect_stdlib.config.loaders.files.load_optional_jsonl_mappings; '
    'in tests, parse TOML boundary text and files through '
    'di_effect_stdlib.config.loaders.files.parse_toml_mapping or '
    'di_effect_stdlib.config.loaders.files.load_toml_mapping; '
    'do not parse JSON files through json.loads(path.read_text(...)) or '
    'json.loads(read_text(...)); do not parse JSONL files through json.loads(...splitlines()); '
    'do not route fixed JSON mapping loads through retired '
    'di_effect_tooling.workflow.jsonio.load_json_object; '
    'in tests, parse JSON boundary text and files through tests._json helpers '
    '(parse_json_document_text, parse_json_mapping_text, load_json_document_file, '
    'load_json_mapping_file, or load_jsonl_documents); '
    'in tests, write JSON and JSONL fixtures through tests._json helpers '
    '(write_json_document_file, write_json_mapping_file, write_json_text_file, '
    'write_jsonl_documents_file, or write_jsonl_text_file); '
    'do not introduce trivial private wrapper functions around canonical '
    'JSON/JSONL/TOML writer helpers; '
    'replace direct path.read_text(...) with di_effect_stdlib.io.text.read_text; '
    'replace direct path.write_text(...) with di_effect_stdlib.io.text.write_text; '
    'replace direct text handle opens via open(...) or path.open(...) with '
    'di_effect_stdlib.io.text.open_text; in git hooks, use '
    'load_stdlib_text_module().open_text; '
    'replace direct read_text(...).splitlines() or path.read_text(...).splitlines() '
    'with di_effect_stdlib.io.text.read_lines, or use '
    'di_effect_stdlib.io.text.read_text_lines when both whole-text and line views '
    'are required; '
    'reserve di_effect_stdlib.config.loaders.files.load_toml_file for generic '
    'format-dispatch surfaces only, and do not use retired '
    'di_effect_stdlib.config.loaders.files.load_json_file; '
    'replace direct bytes.decode(..., errors="replace") with '
    'di_effect_tooling.process.commands.decode_external_text; '
    'replace direct text-boundary calls that pass errors="replace" with '
    'di_effect_tooling.process.commands.EXTERNAL_TEXT_ERRORS or the '
    'canonical decode_external_text helper'
)
GENERIC_MAPPING_HELPERS = (
    ('load_toml_file', 'fixed TOML mapping reader', LOAD_TOML_FILE_ALLOWED_PATHS),
    ('load_json_file', 'fixed JSON mapping reader', LOAD_JSON_FILE_ALLOWED_PATHS),
)
JSON_WRITE_TEXT_ISSUE = 'direct JSON file write via path.write_text(json.dumps(...))'
JSON_TEXT_HELPER_WRITE_ISSUE = 'direct JSON file write via write_text(json.dumps(...))'
JSON_HANDLE_WRITE_ISSUE = 'direct JSON file write via handle.write(json.dumps(...))'
JSON_DUMP_ISSUE = 'direct JSON file write via json.dump(...)'
TOML_WRITE_TEXT_ISSUE = 'direct TOML file write via path.write_text(...)'
TOML_TEXT_HELPER_WRITE_ISSUE = 'direct TOML file write via write_text(...)'
DIRECT_TEXT_READ_ISSUE = 'direct text file read via path.read_text(...)'
DIRECT_TEXT_WRITE_ISSUE = 'direct text file write via path.write_text(...)'
DIRECT_TEXT_HANDLE_OPEN_ISSUE = 'direct text file handle open via open(...)'
DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE = 'direct text file handle open via path.open(...)'
TEXT_LINE_READ_ISSUE = 'direct line read via read_text(...).splitlines()'
PATH_LINE_READ_ISSUE = 'direct line read via path.read_text(...).splitlines()'
TEXT_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from read_text(...)'
PATH_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from path.read_text(...)'
TEXT_HANDLE_OPEN_TEXT_KEYWORDS = frozenset({'encoding', 'errors', 'newline'})
TEXT_HANDLE_OPEN_IGNORED_BASES = frozenset(
    {'bz2', 'gzip', 'io', 'lzma', 'os', 'tarfile', 'zipfile'}
)
LOSSY_TEXT_ERRORS_ISSUE = 'direct text-boundary call with errors="replace"'
LOSSY_BYTES_DECODE_ISSUE = 'direct bytes decode via value.decode(..., errors="replace")'


def _iter_python_paths(root: Path, rel_roots: Iterable[Path]) -> Iterable[Path]:
    """Yield Python files under the configured scan roots without duplicates."""
    seen: Set[Path] = set()
    for rel_root in rel_roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for path in _iter_python_module_paths(
            base,
            include_extensionless_python=rel_root in GITHOOK_PYTHON_SCAN_ROOTS,
        ):
            rel_path = path.relative_to(root)
            if rel_path in seen:
                continue
            seen.add(rel_path)
            yield path


def _iter_python_module_paths(
    base: Path,
    *,
    include_extensionless_python: bool = False,
) -> Iterable[Path]:
    """Yield Python modules under one base directory."""
    yield from sorted(base.rglob('*.py'))
    if not include_extensionless_python:
        return
    for path in sorted(base.rglob('*')):
        if not path.is_file() or path.suffix:
            continue
        if _has_python_shebang(path):
            yield path


def _has_python_shebang(path: Path) -> bool:
    """Return whether one file starts with a Python shebang."""
    try:
        with open_text(path, encoding='utf-8') as handle:
            first_line = handle.readline()
    except OSError:
        return False
    shebang = str(first_line or '').strip().lower()
    return shebang.startswith('#!') and 'python' in shebang


def _read_python_source(path: Path) -> str:
    """Read one Python source file as canonical UTF-8 text."""
    return read_text(path, encoding='utf-8')


def _iter_disallowed_loader_wildcard_import_issues(tree: ast.AST, rel_path: str) -> Iterable[str]:
    """Yield wildcard-import issues from the canonical loaders module."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            if str(alias.name or '').strip() != '*':
                continue
            yield ('{0}:{1}: wildcard import from {2} hides generic mapping helper usage').format(
                rel_path, node.lineno, module_name
            )


def _iter_disallowed_generic_helper_import_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    helper_name: str,
    issue_subject: str,
) -> Iterable[str]:
    """Yield direct generic-helper import issues for one helper name."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != helper_name:
                continue
            yield ('{0}:{1}: {2} imports generic {3} helper').format(
                rel_path, node.lineno, issue_subject, helper_name
            )


def _mapping_loader_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose mapping helper attributes."""
    aliases: Set[str] = {LOADERS_FILE_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == LOADERS_FILE_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == LOADERS_PACKAGE and local_name:
                    aliases.add('{0}.files'.format(local_name))
                    continue
                if module_name == CONFIG_PACKAGE and local_name:
                    aliases.add('{0}.loaders.files'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name == LOADERS_PACKAGE:
            for alias in node.names:
                imported_name = str(alias.name or '').strip()
                if imported_name != 'files':
                    continue
                local_name = str(alias.asname or alias.name or '').strip()
                if local_name:
                    aliases.add(local_name)
            continue
        if module_name != CONFIG_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'loaders':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add('{0}.files'.format(local_name))
    return aliases


def _mapping_loader_function_aliases(
    tree: ast.AST,
    *,
    helper_names: Set[str],
) -> Dict[str, str]:
    """Return direct function aliases imported from the canonical loaders module."""
    aliases: Dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != LOADERS_FILE_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name not in helper_names:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases[local_name] = imported_name
    return aliases


def _workflow_jsonio_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose workflow jsonio helper attributes."""
    aliases: Set[str] = {WORKFLOW_JSONIO_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == WORKFLOW_JSONIO_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == WORKFLOW_PACKAGE and local_name:
                    aliases.add('{0}.jsonio'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != WORKFLOW_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'jsonio':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _attribute_chain(node: ast.AST) -> str:
    """Return the dotted attribute chain for ``ast.Name``/``ast.Attribute`` nodes."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip()
    if not isinstance(node, ast.Attribute):
        return ''
    prefix = _attribute_chain(node.value)
    if not prefix:
        return str(node.attr or '').strip()
    return '{0}.{1}'.format(prefix, node.attr)


def _function_body_without_docstring(node: ast.AST) -> List[ast.stmt]:
    """Return function body statements without one leading docstring literal."""
    if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
        return []
    body = list(node.body)
    if not body:
        return body
    first = body[0]
    if not isinstance(first, ast.Expr):
        return body
    value = first.value
    if not isinstance(value, ast.Constant) or not isinstance(value.value, str):
        return body
    return body[1:]


def _canonical_private_writer_helper_name(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Dict[str, str],
) -> Optional[str]:
    """Return canonical helper name when one call resolves to a writer helper."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        return function_aliases.get(str(func.id or '').strip())
    if not isinstance(func, ast.Attribute):
        return None
    helper_name = str(func.attr or '').strip()
    if helper_name not in CANONICAL_PRIVATE_WRITER_HELPERS:
        return None
    if _attribute_chain(func.value) not in module_aliases:
        return None
    return helper_name


def _iter_disallowed_workflow_jsonio_helper_import_issues(
    tree: ast.AST,
    rel_path: str,
) -> Iterable[str]:
    """Yield import issues for the retired workflow json object helper."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != WORKFLOW_JSONIO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'load_json_object':
                continue
            yield (
                '{0}:{1}: fixed JSON mapping reader imports retired '
                'workflow jsonio load_json_object helper'
            ).format(rel_path, node.lineno)


def _iter_disallowed_workflow_jsonio_helper_call_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    module_aliases: Set[str],
) -> Iterable[str]:
    """Yield attribute-call issues for the retired workflow json object helper."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if str(func.attr or '').strip() != 'load_json_object':
            continue
        base_chain = _attribute_chain(func.value)
        if base_chain not in module_aliases:
            continue
        yield (
            '{0}:{1}: fixed JSON mapping reader uses retired '
            'workflow jsonio load_json_object helper'
        ).format(rel_path, node.lineno)


def _iter_disallowed_generic_helper_call_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    helper_name: str,
    issue_subject: str,
    module_aliases: Set[str],
) -> Iterable[str]:
    """Yield generic-helper attribute-call issues for one helper name."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if str(func.attr or '').strip() != helper_name:
            continue
        base_chain = _attribute_chain(func.value)
        if base_chain not in module_aliases:
            continue
        yield ('{0}:{1}: {2} uses generic {3} helper').format(
            rel_path, node.lineno, issue_subject, helper_name
        )


def _iter_trivial_private_writer_wrapper_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    module_aliases: Set[str],
    function_aliases: Dict[str, str],
) -> Iterable[str]:
    """Yield issues for private writer wrappers that only forward to canonical helpers."""
    for node in ast.walk(tree):
        if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            continue
        if not str(node.name or '').strip().startswith('_'):
            continue
        body = _function_body_without_docstring(node)
        if len(body) != 1:
            continue
        statement = body[0]
        if isinstance(statement, (ast.Expr, ast.Return)):
            call = statement.value
        else:
            continue
        helper_name = _canonical_private_writer_helper_name(
            call,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
        )
        if helper_name is None:
            continue
        yield ('{0}:{1}: trivial private writer wrapper around canonical helper {2}').format(
            rel_path, node.lineno, helper_name
        )


def _collect_direct_toml_parser_issues(root: Path) -> List[str]:
    """Collect repo-wide direct TOML-parser usage issues outside the canonical layer."""
    return collect_direct_toml_parser_usage_issues(
        root,
        target_paths=_iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS),
        allowed_paths=DIRECT_TOML_PARSER_ALLOWED_PATHS,
    )


def _is_file_read_boundary_source_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves from a repo-side text-file read."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.Subscript):
        return _is_file_read_boundary_source_expr(node.value, tainted_names=tainted_names)
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        attr_name = str(func.attr or '').strip()
        if attr_name == 'read_text':
            return True
        if attr_name == 'splitlines':
            return _is_file_read_boundary_source_expr(func.value, tainted_names=tainted_names)
        return False
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() == 'read_text'
    return False


def _collect_generic_helper_issues(root: Path) -> List[str]:
    """Collect repo-wide generic mapping-helper drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        issues.extend(_iter_disallowed_loader_wildcard_import_issues(tree, rel_path_text))
        module_aliases = _mapping_loader_module_aliases(tree)
        workflow_jsonio_aliases = _workflow_jsonio_module_aliases(tree)
        for helper_name, issue_subject, allowed_paths in GENERIC_MAPPING_HELPERS:
            if rel_path in allowed_paths:
                continue
            issues.extend(
                _iter_disallowed_generic_helper_import_issues(
                    tree,
                    rel_path_text,
                    helper_name=helper_name,
                    issue_subject=issue_subject,
                )
            )
            issues.extend(
                _iter_disallowed_generic_helper_call_issues(
                    tree,
                    rel_path_text,
                    helper_name=helper_name,
                    issue_subject=issue_subject,
                    module_aliases=module_aliases,
                )
            )
        issues.extend(
            _iter_disallowed_workflow_jsonio_helper_import_issues(
                tree,
                rel_path_text,
            )
        )
        issues.extend(
            _iter_disallowed_workflow_jsonio_helper_call_issues(
                tree,
                rel_path_text,
                module_aliases=workflow_jsonio_aliases,
            )
        )
        issues.extend(
            _iter_trivial_private_writer_wrapper_issues(
                tree,
                rel_path_text,
                module_aliases=module_aliases,
                function_aliases=_mapping_loader_function_aliases(
                    tree,
                    helper_names=set(CANONICAL_PRIVATE_WRITER_HELPERS),
                ),
            )
        )
    return issues


def _json_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose json.loads."""
    aliases: Set[str] = {TEST_JSON_MODULE}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            module_name = str(alias.name or '').strip()
            if module_name != TEST_JSON_MODULE:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_load_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.loads."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'loads':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_dump_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.dump."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'dump':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _json_dumps_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from json.dumps."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_JSON_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'dumps':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_write_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from di_effect_stdlib.io.text.write_text."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEXT_IO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'write_text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_read_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from di_effect_stdlib.io.text.read_text."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEXT_IO_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'read_text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_io_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose di_effect_stdlib.io.text helpers."""
    aliases: Set[str] = {TEXT_IO_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == TEXT_IO_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == 'di_effect_stdlib.io' and local_name:
                    aliases.add('{0}.text'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != 'di_effect_stdlib.io':
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'text':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _hook_repo_loaders_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose hook-side repo loader helpers."""
    aliases: Set[str] = {HOOK_REPO_LOADERS_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or '').strip()
                if module_name == HOOK_REPO_LOADERS_MODULE and local_name:
                    aliases.add(local_name)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != HOOK_REPO_LOADERS_PACKAGE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'repo_loaders':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _text_module_loader_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from hook-side stdlib text module loader."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != HOOK_REPO_LOADERS_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != HOOK_STDLIB_TEXT_MODULE_LOADER:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _is_text_module_loader_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
) -> bool:
    """Return whether one call resolves to the hook-side stdlib text module loader."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != HOOK_STDLIB_TEXT_MODULE_LOADER:
        return False
    return _attribute_chain(func.value) in module_aliases


def _call_mode_value(node: ast.Call) -> Optional[str]:
    """Return the literal mode argument for one file-open call when statically known."""
    func = node.func
    position = 1
    if isinstance(func, ast.Attribute) and str(func.attr or '').strip() == 'open':
        position = 0
    if len(node.args) > position and isinstance(node.args[position], ast.Constant):
        value = node.args[position].value
        if isinstance(value, str):
            return str(value)
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'mode':
            continue
        if not isinstance(keyword.value, ast.Constant):
            continue
        value = keyword.value.value
        if isinstance(value, str):
            return str(value)
    return None


def _call_keyword_names(node: ast.Call) -> Set[str]:
    """Return explicit keyword names for one call."""
    return {str(keyword.arg or '').strip() for keyword in node.keywords if keyword.arg}


def _is_text_handle_open_signature(node: ast.Call) -> bool:
    """Return whether one raw ``open``/``path.open`` call is text-mode oriented."""
    keyword_names = _call_keyword_names(node)
    if keyword_names & TEXT_HANDLE_OPEN_TEXT_KEYWORDS:
        return True
    mode = _call_mode_value(node)
    if mode is not None:
        return 'b' not in mode and '|' not in mode
    if len(node.args) >= 2 or 'mode' in keyword_names:
        return False
    return not ({'fileobj', 'opener'} & keyword_names)


def _direct_text_handle_open_issue_label(node: ast.AST) -> Optional[str]:
    """Return the issue label for one direct text-handle open call."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() != 'open':
            return None
        return DIRECT_TEXT_HANDLE_OPEN_ISSUE if _is_text_handle_open_signature(node) else None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'open':
        return None
    if _attribute_chain(func.value) in TEXT_HANDLE_OPEN_IGNORED_BASES:
        return None
    if not _is_text_handle_open_signature(node):
        return None
    return DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE


def _is_direct_line_read_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
) -> Optional[str]:
    """Return the issue label for one direct text line-read chain."""
    if not isinstance(node, ast.Call):
        return None
    if not isinstance(node.func, ast.Attribute):
        return None
    if str(node.func.attr or '').strip() != 'splitlines':
        return None
    inner = node.func.value
    if not isinstance(inner, ast.Call):
        return None
    func = inner.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() in function_aliases:
            return TEXT_LINE_READ_ISSUE
        return None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'read_text':
        return None
    base_name = _attribute_chain(func.value)
    if base_name in module_aliases:
        return TEXT_LINE_READ_ISSUE
    return PATH_LINE_READ_ISSUE


def _tainted_line_read_issue_label_for_source_expr(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
    tainted_names: Dict[str, str],
) -> Optional[str]:
    """Return the tainted line-read issue label for one file-backed text expression."""
    if isinstance(node, ast.Name):
        return tainted_names.get(str(node.id or '').strip())
    if isinstance(node, ast.Subscript):
        return _tainted_line_read_issue_label_for_source_expr(
            node.value,
            function_aliases=function_aliases,
            module_aliases=module_aliases,
            tainted_names=tainted_names,
        )
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() in function_aliases:
            return TEXT_LINE_READ_TAINT_ISSUE
        return None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'read_text':
        return None
    base_name = _attribute_chain(func.value)
    if base_name in module_aliases:
        return TEXT_LINE_READ_TAINT_ISSUE
    return PATH_LINE_READ_TAINT_ISSUE


class _TextLineReadVisitor(ast.NodeVisitor):
    """Collect file-backed text splitlines drift issues, including taint chains."""

    def __init__(
        self,
        *,
        rel_path: str,
        function_aliases: Set[str],
        module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._function_aliases = function_aliases
        self._module_aliases = module_aliases
        self._issues: List[str] = []
        self._tainted_name_scopes: List[Dict[str, str]] = [{}]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_tainted_names(self) -> Dict[str, str]:
        """Return the current tainted-name mapping."""
        return self._tainted_name_scopes[-1]

    def _push_scope(self) -> None:
        """Push one nested tainted-name scope."""
        self._tainted_name_scopes.append(dict(self._current_tainted_names()))

    def _pop_scope(self) -> None:
        """Pop one nested tainted-name scope."""
        self._tainted_name_scopes.pop()

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by file-backed text reads."""
        issue_label = _tainted_line_read_issue_label_for_source_expr(
            value,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
            tainted_names=self._current_tainted_names(),
        )
        if issue_label is None:
            return
        for target in targets:
            for name in _iter_target_names(target):
                self._current_tainted_names()[name] = issue_label

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:  # noqa: N802
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:  # noqa: N802
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        direct_issue_label = _is_direct_line_read_call(
            node,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
        )
        if direct_issue_label is not None:
            self._issues.append(f'{self._rel_path}:{node.lineno}: {direct_issue_label}')
            self.generic_visit(node)
            return
        if (
            isinstance(node.func, ast.Attribute)
            and str(node.func.attr or '').strip() == 'splitlines'
        ):
            issue_label = _tainted_line_read_issue_label_for_source_expr(
                node.func.value,
                function_aliases=self._function_aliases,
                module_aliases=self._module_aliases,
                tainted_names=self._current_tainted_names(),
            )
            if issue_label is not None:
                self._issues.append(f'{self._rel_path}:{node.lineno}: {issue_label}')
        self.generic_visit(node)


class _DirectTextIoVisitor(ast.NodeVisitor):
    """Collect direct text IO drift issues outside the canonical helper layer."""

    def __init__(
        self,
        *,
        rel_path: str,
        text_io_module_aliases: Set[str],
        loader_function_aliases: Set[str],
        loader_module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._text_io_module_aliases = text_io_module_aliases
        self._loader_function_aliases = loader_function_aliases
        self._loader_module_aliases = loader_module_aliases
        self._issues: List[str] = []
        self._loaded_module_scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_loaded_modules(self) -> Set[str]:
        """Return the current loaded canonical-module names."""
        return self._loaded_module_scopes[-1]

    def _push_scope(self) -> None:
        """Push one nested loaded-module scope."""
        self._loaded_module_scopes.append(set(self._current_loaded_modules()))

    def _pop_scope(self) -> None:
        """Pop one nested loaded-module scope."""
        self._loaded_module_scopes.pop()

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark names that resolve to the hook-side stdlib text module."""
        if not _is_text_module_loader_call(
            value,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return
        for target in targets:
            self._current_loaded_modules().update(_iter_target_names(target))

    def _is_canonical_text_module_expr(self, node: ast.AST) -> bool:
        """Return whether one expression resolves to the canonical text IO module."""
        if _is_text_module_loader_call(
            node,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return True
        base_name = _attribute_chain(node)
        if not base_name:
            return False
        return (
            base_name in self._text_io_module_aliases or base_name in self._current_loaded_modules()
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        func = node.func
        if isinstance(func, ast.Attribute) and not self._is_canonical_text_module_expr(func.value):
            attr_name = str(func.attr or '').strip()
            if attr_name == 'read_text':
                self._issues.append(f'{self._rel_path}:{node.lineno}: {DIRECT_TEXT_READ_ISSUE}')
            elif attr_name == 'write_text':
                self._issues.append(f'{self._rel_path}:{node.lineno}: {DIRECT_TEXT_WRITE_ISSUE}')
        self.generic_visit(node)


class _DirectTextHandleOpenVisitor(ast.NodeVisitor):
    """Collect direct text handle-open drift issues outside canonical helpers."""

    def __init__(self, *, rel_path: str) -> None:
        self._rel_path = rel_path
        self._issues: List[str] = []

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        issue_label = _direct_text_handle_open_issue_label(node)
        if issue_label is not None:
            self._issues.append(f'{self._rel_path}:{node.lineno}: {issue_label}')
        self.generic_visit(node)


def _call_uses_lossy_errors(node: ast.Call) -> bool:
    """Return whether one call passes the literal text error strategy ``replace``."""
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'errors':
            continue
        if isinstance(keyword.value, ast.Constant) and keyword.value.value == 'replace':
            return True
    return False


def _decode_call_uses_lossy_errors(node: ast.Call) -> bool:
    """Return whether one ``decode`` call uses the literal error strategy ``replace``."""
    if not isinstance(node.func, ast.Attribute):
        return False
    if str(node.func.attr or '').strip() != 'decode':
        return False
    if len(node.args) >= 2:
        value = node.args[1]
        if isinstance(value, ast.Constant) and value.value == 'replace':
            return True
    return _call_uses_lossy_errors(node)


class _LossyExternalTextVisitor(ast.NodeVisitor):
    """Collect direct lossy external-text decode issues outside the canonical helper layer."""

    def __init__(self, *, rel_path: str) -> None:
        self._rel_path = rel_path
        self._issues: List[str] = []

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if _decode_call_uses_lossy_errors(node):
            self._issues.append(f'{self._rel_path}:{node.lineno}: {LOSSY_BYTES_DECODE_ISSUE}')
            self.generic_visit(node)
            return
        if _call_uses_lossy_errors(node):
            self._issues.append(f'{self._rel_path}:{node.lineno}: {LOSSY_TEXT_ERRORS_ISSUE}')
        self.generic_visit(node)


def _is_test_boundary_source_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves from a test-side text/file boundary."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.Subscript):
        return _is_test_boundary_source_expr(node.value, tainted_names=tainted_names)
    if isinstance(node, ast.Attribute):
        return _attribute_chain(node) in TEST_BOUNDARY_ATTRIBUTE_CHAINS
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        attr_name = str(func.attr or '').strip()
        if attr_name in {'read_text', 'decode', 'getvalue'}:
            return True
        if attr_name == 'splitlines':
            return _is_test_boundary_source_expr(func.value, tainted_names=tainted_names)
        return False
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() == 'read_text'
    return False


def _is_json_load_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.loads."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'loads':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_dump_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.dump."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'dump':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_dumps_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to json.dumps."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'dumps':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _is_json_serialized_expr(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
    tainted_names: Set[str],
) -> bool:
    """Return whether one expression resolves from json.dumps serialization."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _is_json_serialized_expr(
            node.left,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
            tainted_names=tainted_names,
        ) or _is_json_serialized_expr(
            node.right,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
            tainted_names=tainted_names,
        )
    return _is_json_dumps_call(
        node,
        module_aliases=module_aliases,
        function_aliases=function_aliases,
    )


def _is_file_open_call(node: ast.AST) -> bool:
    """Return whether one call node opens a file handle."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in {'open', 'fdopen'}
    if isinstance(func, ast.Attribute):
        return str(func.attr or '').strip() in {'open', 'fdopen'}
    return False


def _json_dump_target_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the target file handle argument for one json.dump call."""
    if len(node.args) >= 2:
        return node.args[1]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'fp':
            return keyword.value
    return None


def _text_write_content_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the content argument for one di_effect_stdlib.io.text.write_text call."""
    if len(node.args) >= 2:
        return node.args[1]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'content':
            return keyword.value
    return None


def _text_write_path_arg(node: ast.Call) -> Optional[ast.AST]:
    """Return the path argument for one di_effect_stdlib.io.text.write_text call."""
    if node.args:
        return node.args[0]
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() == 'path':
            return keyword.value
    return None


class _JsonFileWriteVisitor(ast.NodeVisitor):
    """Collect repo-side direct JSON file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        module_aliases: Set[str],
        dump_function_aliases: Set[str],
        dumps_function_aliases: Set[str],
        text_write_function_aliases: Set[str],
        text_write_module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._module_aliases = module_aliases
        self._dump_function_aliases = dump_function_aliases
        self._dumps_function_aliases = dumps_function_aliases
        self._text_write_function_aliases = text_write_function_aliases
        self._text_write_module_aliases = text_write_module_aliases
        self._issues: List[str] = []
        self._serialized_name_scopes: List[Set[str]] = [set()]
        self._file_handle_scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_serialized_names(self) -> Set[str]:
        """Return the current serialized-text taint scope."""
        return self._serialized_name_scopes[-1]

    def _current_file_handles(self) -> Set[str]:
        """Return the current file-handle taint scope."""
        return self._file_handle_scopes[-1]

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by serialized text or file handles."""
        if _is_json_serialized_expr(
            value,
            module_aliases=self._module_aliases,
            function_aliases=self._dumps_function_aliases,
            tainted_names=self._current_serialized_names(),
        ):
            for target in targets:
                for name in _iter_target_names(target):
                    self._current_serialized_names().add(name)
        if not _is_file_open_call(value):
            return
        for target in targets:
            for name in _iter_target_names(target):
                self._current_file_handles().add(name)

    def _push_scope(self, *, extra_file_handles: Iterable[str] = ()) -> None:
        """Push one nested scope inheriting current taint state."""
        self._serialized_name_scopes.append(set(self._current_serialized_names()))
        handles = set(self._current_file_handles())
        handles.update(extra_file_handles)
        self._file_handle_scopes.append(handles)

    def _pop_scope(self) -> None:
        """Pop one nested taint scope."""
        self._serialized_name_scopes.pop()
        self._file_handle_scopes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_With(self, node: ast.With) -> None:  # noqa: N802
        extra_handles: Set[str] = set()
        for item in node.items:
            if item.optional_vars is None or not _is_file_open_call(item.context_expr):
                continue
            extra_handles.update(_iter_target_names(item.optional_vars))
        self._push_scope(extra_file_handles=extra_handles)
        for item in node.items:
            self.visit(item.context_expr)
            for keyword in (
                item.context_expr.keywords if isinstance(item.context_expr, ast.Call) else []
            ):
                self.visit(keyword.value)
        for statement in node.body:
            self.visit(statement)
        self._pop_scope()

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:  # noqa: N802
        extra_handles: Set[str] = set()
        for item in node.items:
            if item.optional_vars is None or not _is_file_open_call(item.context_expr):
                continue
            extra_handles.update(_iter_target_names(item.optional_vars))
        self._push_scope(extra_file_handles=extra_handles)
        for item in node.items:
            self.visit(item.context_expr)
            for keyword in (
                item.context_expr.keywords if isinstance(item.context_expr, ast.Call) else []
            ):
                self.visit(keyword.value)
        for statement in node.body:
            self.visit(statement)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        func = node.func
        if isinstance(func, ast.Attribute):
            attr_name = str(func.attr or '').strip()
            base_name = _attribute_chain(func.value)
            if attr_name == 'write_text':
                content_arg = (
                    _text_write_content_arg(node)
                    if base_name in self._text_write_module_aliases
                    else None
                )
                if content_arg is not None and _is_json_serialized_expr(
                    content_arg,
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                ):
                    self._issues.append(
                        '{0}:{1}: {2}'.format(
                            self._rel_path,
                            node.lineno,
                            JSON_TEXT_HELPER_WRITE_ISSUE,
                        )
                    )
                elif node.args and _is_json_serialized_expr(
                    node.args[0],
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                ):
                    self._issues.append(
                        '{0}:{1}: {2}'.format(
                            self._rel_path,
                            node.lineno,
                            JSON_WRITE_TEXT_ISSUE,
                        )
                    )
            if (
                attr_name == 'write'
                and node.args
                and base_name in self._current_file_handles()
                and _is_json_serialized_expr(
                    node.args[0],
                    module_aliases=self._module_aliases,
                    function_aliases=self._dumps_function_aliases,
                    tainted_names=self._current_serialized_names(),
                )
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_HANDLE_WRITE_ISSUE,
                    )
                )
        if (
            isinstance(func, ast.Name)
            and str(func.id or '').strip() in self._text_write_function_aliases
        ):
            content_arg = _text_write_content_arg(node)
            if content_arg is not None and _is_json_serialized_expr(
                content_arg,
                module_aliases=self._module_aliases,
                function_aliases=self._dumps_function_aliases,
                tainted_names=self._current_serialized_names(),
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_TEXT_HELPER_WRITE_ISSUE,
                    )
                )
        if _is_json_dump_call(
            node,
            module_aliases=self._module_aliases,
            function_aliases=self._dump_function_aliases,
        ):
            target = _json_dump_target_arg(node)
            if (
                isinstance(target, ast.Name)
                and str(target.id or '').strip() in self._current_file_handles()
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        JSON_DUMP_ISSUE,
                    )
                )
        self.generic_visit(node)


def _contains_toml_path_literal(node: ast.AST) -> bool:
    """Return whether one expression contains a TOML path literal."""
    for child in ast.walk(node):
        if not isinstance(child, ast.Constant) or not isinstance(child.value, str):
            continue
        value = str(child.value).strip()
        if value.endswith('.toml'):
            return True
    return False


def _is_toml_path_expr(node: ast.AST, *, tainted_names: Set[str]) -> bool:
    """Return whether one expression resolves to a TOML file path."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    return _contains_toml_path_literal(node)


def _iter_target_names(target: ast.AST) -> Iterable[str]:
    """Yield simple assignment target names."""
    if isinstance(target, ast.Name):
        name = str(target.id or '').strip()
        if name:
            yield name
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            yield from _iter_target_names(item)


class _TomlFileWriteVisitor(ast.NodeVisitor):
    """Collect direct TOML file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        source_lines: List[str],
>>>>>>> dev
        text_write_function_aliases: Set[str],
        text_write_module_aliases: Set[str],
    ) -> None:
        self._rel_path = rel_path
        self._source_lines = source_lines
        self._text_write_function_aliases = text_write_function_aliases
        self._text_write_module_aliases = text_write_module_aliases
        self._issues: List[str] = []
        self._toml_path_scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_toml_paths(self) -> Set[str]:
        """Return the current TOML-path taint scope."""
        return self._toml_path_scopes[-1]

    def _push_scope(self) -> None:
        """Push one nested TOML-path taint scope."""
        self._toml_path_scopes.append(set(self._current_toml_paths()))

    def _pop_scope(self) -> None:
        """Pop one nested TOML-path taint scope."""
        self._toml_path_scopes.pop()

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by TOML path expressions."""
        if not _is_toml_path_expr(value, tainted_names=self._current_toml_paths()):
            return
        for target in targets:
            self._current_toml_paths().update(_iter_target_names(target))

    def _is_allowed(self, lineno: int) -> bool:
        """Return whether one direct TOML write is explicitly allowed."""
        start = max(0, lineno - 3)
        window = '\n'.join(self._source_lines[start:lineno])
        return any(marker in window for marker in DIRECT_TOML_WRITE_ALLOW_MARKERS)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._push_scope()
        self.generic_visit(node)
        self._pop_scope()

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if self._is_allowed(node.lineno):
            self.generic_visit(node)
            return
        func = node.func
        if isinstance(func, ast.Attribute):
            attr_name = str(func.attr or '').strip()
            base_name = _attribute_chain(func.value)
            if attr_name == 'write_text' and base_name in self._text_write_module_aliases:
                path_arg = _text_write_path_arg(node)
                if path_arg is not None and _is_toml_path_expr(
                    path_arg,
                    tainted_names=self._current_toml_paths(),
                ):
                    self._issues.append(
                        '{0}:{1}: {2}'.format(
                            self._rel_path,
                            node.lineno,
                            TOML_TEXT_HELPER_WRITE_ISSUE,
                        )
                    )
            elif attr_name == 'write_text' and _is_toml_path_expr(
                func.value,
                tainted_names=self._current_toml_paths(),
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        TOML_WRITE_TEXT_ISSUE,
                    )
                )
        if (
            isinstance(func, ast.Name)
            and str(func.id or '').strip() in self._text_write_function_aliases
        ):
            path_arg = _text_write_path_arg(node)
            if path_arg is not None and _is_toml_path_expr(
                path_arg,
                tainted_names=self._current_toml_paths(),
            ):
                self._issues.append(
                    '{0}:{1}: {2}'.format(
                        self._rel_path,
                        node.lineno,
                        TOML_TEXT_HELPER_WRITE_ISSUE,
                    )
                )
        self.generic_visit(node)


class _BoundaryCallMatcher(Protocol):
    """Protocol for one boundary parser call matcher."""

    def __call__(
        self,
        node: ast.AST,
        *,
        module_aliases: Set[str],
        function_aliases: Set[str],
    ) -> bool: ...


class _BoundarySourceMatcher(Protocol):
    """Protocol for one boundary source matcher."""

    def __call__(self, node: ast.AST, *, tainted_names: Set[str]) -> bool: ...


class _BoundaryParseVisitor(ast.NodeVisitor):
    """Collect direct parser usage over one configured boundary family."""

    def __init__(
        self,
        *,
        rel_path: str,
        module_aliases: Set[str],
        function_aliases: Set[str],
        issue_label: str,
        call_matcher: _BoundaryCallMatcher,
        source_matcher: _BoundarySourceMatcher,
    ) -> None:
        self._rel_path = rel_path
        self._module_aliases = module_aliases
        self._function_aliases = function_aliases
        self._issue_label = issue_label
        self._call_matcher = call_matcher
        self._source_matcher = source_matcher
        self._issues: List[str] = []
        self._scopes: List[Set[str]] = [set()]

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _current_scope(self) -> Set[str]:
        """Return current tainted-name scope."""
        return self._scopes[-1]

    def _mark_targets_from_expr(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark simple assignment targets when value comes from a boundary source."""
        if not self._source_matcher(value, tainted_names=self._current_scope()):
            return
        scope = self._current_scope()
        for target in targets:
            for name in _iter_target_names(target):
                scope.add(name)

    def _with_new_scope(self, node: ast.AST) -> None:
        """Visit one nested scope with inherited taint context."""
        self._scopes.append(set(self._current_scope()))
        self.generic_visit(node)
        self._scopes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._with_new_scope(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._with_new_scope(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._with_new_scope(node)

    def visit_Assign(self, node: ast.Assign) -> None:  # noqa: N802
        self._mark_targets_from_expr(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:  # noqa: N802
        if node.value is not None:
            self._mark_targets_from_expr((node.target,), node.value)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:  # noqa: N802
        self._mark_targets_from_expr((node.target,), node.iter)
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:  # noqa: N802
        self._mark_targets_from_expr((node.target,), node.iter)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if (
            self._call_matcher(
                node,
                module_aliases=self._module_aliases,
                function_aliases=self._function_aliases,
            )
            and node.args
            and self._source_matcher(node.args[0], tainted_names=self._current_scope())
        ):
            self._issues.append(
                '{0}:{1}: {2}'.format(
                    self._rel_path,
                    node.lineno,
                    self._issue_label,
                )
            )
        self.generic_visit(node)


def _collect_boundary_parse_issues(
    root: Path,
    *,
    rel_roots: Iterable[Path],
    module_aliases_resolver,
    function_aliases_resolver,
    issue_label: str,
    call_matcher: _BoundaryCallMatcher,
    source_matcher: _BoundarySourceMatcher,
) -> List[str]:
    """Collect boundary parsing drift issues for one parser family."""
    issues: List[str] = []
    for path in _iter_python_paths(root, rel_roots):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _BoundaryParseVisitor(
            rel_path=rel_path_text,
            module_aliases=module_aliases_resolver(tree),
            function_aliases=function_aliases_resolver(tree),
            issue_label=issue_label,
            call_matcher=call_matcher,
            source_matcher=source_matcher,
        )
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_repo_json_file_boundary_issues(root: Path) -> List[str]:
    """Collect repo-side JSON file boundary parsing drift issues."""
    return _collect_boundary_parse_issues(
        root,
        rel_roots=REPO_PYTHON_SCAN_ROOTS,
        module_aliases_resolver=_json_module_aliases,
        function_aliases_resolver=_json_load_function_aliases,
        issue_label='direct JSON file parse via json.loads(...)',
        call_matcher=_is_json_load_call,
        source_matcher=_is_file_read_boundary_source_expr,
    )


def _collect_repo_text_line_read_issues(root: Path) -> List[str]:
    """Collect repo-side direct text line-read drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        if rel_path in DIRECT_LINE_READ_ALLOWED_PATHS:
            continue
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _TextLineReadVisitor(
            rel_path=rel_path_text,
            function_aliases=_text_read_function_aliases(tree),
            module_aliases=_text_io_module_aliases(tree),
        )
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_repo_direct_text_io_issues(root: Path) -> List[str]:
    """Collect repo-side direct text read/write drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        if rel_path in DIRECT_TEXT_IO_ALLOWED_PATHS:
            continue
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _DirectTextIoVisitor(
            rel_path=rel_path_text,
            text_io_module_aliases=_text_io_module_aliases(tree),
            loader_function_aliases=_text_module_loader_function_aliases(tree),
            loader_module_aliases=_hook_repo_loaders_module_aliases(tree),
        )
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_repo_direct_text_handle_open_issues(root: Path) -> List[str]:
    """Collect repo-side direct text handle-open drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        if rel_path in DIRECT_TEXT_HANDLE_ALLOWED_PATHS:
            continue
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _DirectTextHandleOpenVisitor(rel_path=rel_path_text)
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_repo_lossy_external_text_issues(root: Path) -> List[str]:
    """Collect repo-side direct lossy external-text decode drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _LossyExternalTextVisitor(rel_path=rel_path_text)
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_repo_json_file_write_issues(root: Path) -> List[str]:
    """Collect direct JSON file write drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, JSON_FILE_WRITE_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(_read_python_source(path), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _JsonFileWriteVisitor(
            rel_path=rel_path_text,
            module_aliases=_json_module_aliases(tree),
            dump_function_aliases=_json_dump_function_aliases(tree),
            dumps_function_aliases=_json_dumps_function_aliases(tree),
            text_write_function_aliases=_text_write_function_aliases(tree),
            text_write_module_aliases=_text_io_module_aliases(tree),
        )
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_toml_file_write_issues(root: Path) -> List[str]:
    """Collect direct TOML file write drift issues."""
    issues: List[str] = []
    for path in _iter_python_paths(root, REPO_PYTHON_SCAN_ROOTS + TEST_PYTHON_SCAN_ROOTS):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            source = _read_python_source(path)
            tree = ast.parse(source, filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        visitor = _TomlFileWriteVisitor(
            rel_path=rel_path_text,
            source_lines=source.splitlines(),
            text_write_function_aliases=_text_write_function_aliases(tree),
            text_write_module_aliases=_text_io_module_aliases(tree),
        )
        visitor.visit(tree)
        issues.extend(visitor.issues)
    return issues


def _collect_test_json_boundary_issues(root: Path) -> List[str]:
    """Collect test-side JSON boundary parsing drift issues."""
    return _collect_boundary_parse_issues(
        root,
        rel_roots=TEST_PYTHON_SCAN_ROOTS,
        module_aliases_resolver=_json_module_aliases,
        function_aliases_resolver=_json_load_function_aliases,
        issue_label='test JSON boundary parse via json.loads(...)',
        call_matcher=_is_json_load_call,
        source_matcher=_is_test_boundary_source_expr,
    )


def _toml_module_aliases(tree: ast.AST) -> Set[str]:
    """Return module aliases that can expose tomllib.loads."""
    aliases: Set[str] = {TEST_TOML_MODULE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                local_name = str(alias.asname or alias.name or '').strip()
                if module_name == TEST_TOML_MODULE and local_name:
                    aliases.add(local_name)
                    continue
                if module_name == TEST_COMPAT_TOML_MODULE and local_name:
                    aliases.add('{0}.tomllib'.format(local_name))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name != TEST_COMPAT_TOML_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'tomllib':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _toml_load_function_aliases(tree: ast.AST) -> Set[str]:
    """Return direct function aliases imported from tomllib.loads."""
    aliases: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != TEST_TOML_MODULE:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name != 'loads':
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(local_name)
    return aliases


def _is_toml_load_call(
    node: ast.AST,
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> bool:
    """Return whether one call node resolves to tomllib.loads."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != 'loads':
        return False
    base_name = _attribute_chain(func.value)
    return base_name in module_aliases


def _collect_test_toml_boundary_issues(root: Path) -> List[str]:
    """Collect test-side TOML boundary parsing drift issues."""
    return _collect_boundary_parse_issues(
        root,
        rel_roots=TEST_PYTHON_SCAN_ROOTS,
        module_aliases_resolver=_toml_module_aliases,
        function_aliases_resolver=_toml_load_function_aliases,
        issue_label='test TOML boundary parse via tomllib.loads(...)',
        call_matcher=_is_toml_load_call,
        source_matcher=_is_test_boundary_source_expr,
    )


def _collect_issues(root: Path) -> List[str]:
    """Collect direct-parser, direct-write, and generic-helper drift issues."""
    issues = _collect_direct_toml_parser_issues(root)
    issues.extend(_collect_repo_direct_text_io_issues(root))
    issues.extend(_collect_repo_direct_text_handle_open_issues(root))
    issues.extend(_collect_repo_lossy_external_text_issues(root))
    issues.extend(_collect_repo_text_line_read_issues(root))
    issues.extend(_collect_repo_json_file_boundary_issues(root))
    issues.extend(_collect_repo_json_file_write_issues(root))
    issues.extend(_collect_toml_file_write_issues(root))
    issues.extend(_collect_generic_helper_issues(root))
    issues.extend(_collect_test_json_boundary_issues(root))
    issues.extend(_collect_test_toml_boundary_issues(root))
    return issues


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint=HELPER_HINT,
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Convergence-shape category detection.

Responsibility: classify one parsed Python module into structural convergence categories.
Usage: import from convergence shape snapshot collection.
Boundary: AST category predicates only; snapshot, budget, and reporting stay in shape.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import FrozenSet
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.categories.cli_contracts import (
    cli_contract_copy_category_records,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.categories.entrypoint_wrappers import (
    entrypoint_wrapper_category_records,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.categories.issue_outcomes import (
    issue_outcome_category_records,
)
from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr

# ============================================================================
# Types and Constants
# ============================================================================

_CACHE_PROTOCOL_TOKENS = (
    'resolve_cache_enabled',
    'resolve_cache_path',
    'load_cache_entries',
    'save_cache_entries',
)
_CACHE_PROTOCOL_OWNER_SUFFIXES = (
    '/cli/runtime_support/cache.py',
    '/workflow/caching/scoped_batch_cache.py',
)
_SCOPED_BATCH_CACHE_OWNER_SUFFIX = '/workflow/caching/scoped_batch_cache.py'
_SCOPED_BATCH_CACHE_LIFECYCLE_IMPORTS = ('run_cached_batches', 'update_batch_cache_entries')
_PREFLIGHT_CACHE_BINDING_CALL = 'PreflightCacheBindingSpec'
_PREFLIGHT_CACHE_BINDING_OWNER_SUFFIXES = (
    '/repo/policy/runtime/preflight/cache_hits/model.py',
    '/tests/unit/di_effect_tooling/repo/policy/runtime/preflight_cache.py',
    'tests/unit/di_effect_tooling/repo/policy/runtime/preflight_cache.py',
)
_CHANGED_SCOPE_LIFECYCLE_TOKENS = ('emit_check_error', 'emit_check_usage')
_NO_ARG_LIFECYCLE_HANDLE_IMPORT = 'handle_no_arg_check_cli'
_NO_ARG_LIFECYCLE_OWNER_SUFFIXES = (
    '/cli/reporting/checks/command_lifecycle.py',
    '/cli/reporting/checks/root_issue_check.py',
)
_COMPACT_INTEGER_PARSER_IMPORT = 'parse_integer_option_values'
_CHANGED_SCOPE_PARSER_IMPORT = 'parse_changed_scope_cli_args'
# fmt: off
_FINGERPRINT_ISSUE_RESULT_IMPORTS = ('run_fingerprint_issue_check_result', '_run_fingerprint_issue_check_result')
_FINGERPRINT_CACHE_LIFECYCLE_IMPORTS = ('resolve_fingerprint_cache_state', 'save_cache_fingerprint')
_SCOPED_ISSUE_RESULT_REPORT_IMPORT = 'emit_scoped_issue_check_result'
_SCOPED_ISSUE_RESULT_OWNER_SUFFIX = '/repo/policy/checks/results.py'
_SCOPED_ISSUE_RESULT_FIELDS = frozenset(('scope_paths', 'issues', 'scope_notice'))
_STATUS_CHECK_RESULT_REPORT_IMPORT = 'emit_status_check_result'
_ISSUE_CHECK_OUTCOME_IMPORT = 'emit_issue_check_outcome'
_ISSUE_CHECK_EVALUATION_OWNER_SUFFIX = '/cli/reporting/checks/result/issues.py'
_POLICY_CATALOG_COMMAND_BUILDER_IMPORTS = frozenset(('build_command_plane_module_command', 'build_command_plane_tool_command', 'build_required_command_plane_tool_command'))
_COMMAND_PLANE_OPTIONAL_BUILDER_IMPORTS = frozenset(('build_command_plane_module_command', 'build_command_plane_tool_command'))
_COMMAND_PLANE_REQUIRED_LOOKUP_OWNER_SUFFIXES = (
    '/repo/runtime/command_plane_registry/execution/commands.py',
)
_COMMAND_PLANE_REGISTRATION_FAILURE_WORDS = ('registered', 'on', 'the', 'command', 'plane')
_ARTIFACT_SYNC_OWNER_SUFFIX = '/repo/runtime/artifacts/sync.py'
_ARTIFACT_TEXT_READ_IMPORTS = frozenset(('read_text', 'read_text_optional'))
_ARTIFACT_SYNC_STATUS_TOKENS = ('out of date', 'up to date')
_ARTIFACT_SYNC_SINGLE_PROJECTION_CALLS = frozenset(
    ('collect_mismatched_artifact_projections', 'write_artifact_projections')
)
_SHAPE_NORMALIZER_OWNER_SUFFIXES = ('/runtime/shape.py', '/repo/runtime/profile_defaults/sources.py')
_SHAPE_NORMALIZER_HELPER_NAMES = frozenset(('_mapping_rows', '_object_dict', '_object_mapping', '_optional_profile_bool', '_optional_profile_int', '_optional_profile_text', '_optional_text', '_required_profile_bool', '_source_rows', 'optional_profile_bool', 'optional_profile_int', 'optional_profile_text', 'optional_text', 'required_profile_bool'))
_CACHE_PROTOCOL_COPY_THRESHOLD = 3
_TEST_RUN_OPTION_OWNER_SUFFIX = '/di_effect_tooling/tests/run_args.py'
_TEST_RUN_OPTION_ROOT = '/di_effect_tooling/tests/'
_TEST_RUN_OPTION_FLAGS = frozenset(('--pytest-args', '--verbose-output', '--skip-registry-sync', '--allure', '--allure-results-dir', '--allure-report-dir', '--allure-single-file', '--report-dir', '--report-name', '--reports-dir', '--no-report', '--no-coverage', '--coverage-json', '--coverage-xml', '--cov-fail-under', '--cov-epsilon', '--no-cov-fail', '--junit-xml', '--workers', '--maxfail', '--durations', '--fast', '--kernel-convergence-close-first', '--env-file', '--no-env-file', '--basetemp'))
_CLI_CONTRACT_TEXT_TOKENS = ('--archive-root', '--base', '--base-ref', '--cache-path', '--cache/--no-cache', '--changed-only', '--changed-only/--all', '--changed-only/--full-scope', '--check', '--dry-run', '--env-file', '--events-path', '--expected-primary-branch', '--evidence-dir', '--evidence-tag', '--head', '--json', '--json-lines', '--no-env-file', '--path', '--quiet', '--quiet/--verbose', '--report-path', '--strict', '--temporal-jobs')
_ENTRYPOINT_WRAPPER_TEXT_TOKENS = (
    'CLI_CHECK',
    'run_app',
    'run_typer_app',
    'sys.argv',
    'typer_app_main',
)
_ARTIFACT_SYNC_TEXT_TOKENS = ('collect_mismatched_artifact_projections', 'out of date', 'up to date', 'write_artifact_projections', 'write_text_path')
_GENERATED_DOCSTRING_BOILERPLATE_OWNER_SUFFIX = '/repo/policy/checks/surfaces/governance/convergence/shape_categories.py'
_GENERATED_DOCSTRING_BOILERPLATE_TOKENS = ('Value for `', 'Computed result.', 'Raised when validation or execution fails')
_GENERATED_ATTRIBUTE_DOCSTRING_TOKENS = ('\n    Attributes:\n', 'Stored ')
_STRUCTURED_DOCSTRING_SECTION_OWNER_SUFFIX = '/repo/policy/checks/surfaces/governance/convergence/shape_categories.py'
_STRUCTURED_DOCSTRING_SECTION_TOKENS = ('\n    Args:\n', '\n    Returns:\n', '\n    Raises:\n', '\n    Yields:\n', '\n    Attributes:\n')
_ENTRYPOINT_SCRIPT_PATH_CALLS = frozenset(
    ('prepare_callback_args', 'run_local_prepared_command', 'run_prepared_command')
)
_ENTRYPOINT_SCRIPT_PATH_OWNER_SUFFIX = '/cli/runtime_support/command.py'
_BOOTSTRAP_REPO_PATH_OWNER_SUFFIX = '/repo/runtime/entrypoints/bootstrap.py'
_DIRECT_CHECK_REPORT_OWNER_SUFFIX = '/cli/reporting/checks/report.py'
_DIRECT_STRUCTURED_REPORT_OWNER_SUFFIXES = (
    '/cli/reporting/checks/report.py',
    '/cli/reporting/structured.py',
)
_DIRECT_CHECK_REPORT_SCAN_MARKERS = (
    '/repo/policy/checks/cli/',
    '/repo/runtime/checks/cli/',
    '/docs/content/',
    '/docs/governance/',
    '/docs/quality/',
)
_IMPORT_COPY_RULES = (
    ('scoped_batch_cache_lifecycle_copies', _SCOPED_BATCH_CACHE_LIFECYCLE_IMPORTS, 'di_effect_tooling.workflow.caching.scoped_batch_cache', _SCOPED_BATCH_CACHE_LIFECYCLE_IMPORTS, (_SCOPED_BATCH_CACHE_OWNER_SUFFIX,)),
    ('compact_integer_parser_copies', (_COMPACT_INTEGER_PARSER_IMPORT,), 'di_effect_tooling.cli.runtime_support.parsing.arguments', (_COMPACT_INTEGER_PARSER_IMPORT,), ('/cli/runtime_support/parsing/arguments.py',)),
    ('direct_no_arg_lifecycle_handle_copies', (_NO_ARG_LIFECYCLE_HANDLE_IMPORT,), 'di_effect_tooling.cli.reporting.checks.command_lifecycle', (_NO_ARG_LIFECYCLE_HANDLE_IMPORT,), _NO_ARG_LIFECYCLE_OWNER_SUFFIXES),
    ('fingerprint_issue_result_copies', _FINGERPRINT_ISSUE_RESULT_IMPORTS, 'di_effect_tooling.cli.reporting.checks.result.cache', _FINGERPRINT_ISSUE_RESULT_IMPORTS, ('/cli/reporting/checks/result/cache.py',)),
    ('fingerprint_cache_lifecycle_copies', _FINGERPRINT_CACHE_LIFECYCLE_IMPORTS, 'di_effect_tooling.cli.runtime_support.cache', _FINGERPRINT_CACHE_LIFECYCLE_IMPORTS, ('/cli/runtime_support/cache.py', '/cli/reporting/checks/result/cache.py')),
    ('scoped_issue_result_cli_copies', (_SCOPED_ISSUE_RESULT_REPORT_IMPORT,), 'di_effect_tooling.cli.reporting.checks.result.issues', (_SCOPED_ISSUE_RESULT_REPORT_IMPORT,), ('/cli/reporting/checks/root_issue_check.py', '/cli/reporting/checks/result/issues.py')),
    ('status_check_result_cli_copies', (_STATUS_CHECK_RESULT_REPORT_IMPORT,), 'di_effect_tooling.cli.reporting.checks.result.status', (_STATUS_CHECK_RESULT_REPORT_IMPORT,), ('/cli/reporting/checks/result/status.py',)),
)
_CALL_COPY_RULES = (
    ('manual_preflight_cache_binding_copies', (_PREFLIGHT_CACHE_BINDING_CALL,), (_PREFLIGHT_CACHE_BINDING_CALL,), _PREFLIGHT_CACHE_BINDING_OWNER_SUFFIXES),
    ('direct_issue_check_evaluation_copies', ('IssueCheck',), ('IssueCheck',), (_ISSUE_CHECK_EVALUATION_OWNER_SUFFIX, '/di_effect_core/test_diagnostic_checks.py')),
    ('direct_container_plan_calls', ('run_container_plan',), ('run_container_plan',), ('/tools/runtime/container/plan.py', '/tools/runtime/container/test_plan.py')),
)

# fmt: on

# ============================================================================
# Public API
# ============================================================================


def module_shape_categories(rel: str, tree: ast.Module, text: str = '') -> Tuple[str, ...]:
    """Return structural shape categories detected in one parsed module."""
    detected = (
        (
            'simple_namespace_files',
            _source_has_any(text, ('SimpleNamespace',)) and _imports_simple_namespace(tree),
        ),
        (
            'local_parse_args',
            _source_has_any(text, ('parse_args',)) and _has_local_parse_args(tree),
        ),
        (
            'cache_protocol_copies',
            _source_has_any(text, _CACHE_PROTOCOL_TOKENS) and _has_cache_protocol_copy(rel, tree),
        ),
        *_import_copy_category_records(rel, tree, text),
        *_call_copy_category_records(rel, tree, text),
        *(
            cli_contract_copy_category_records(rel, tree)
            if _source_has_any(text, _CLI_CONTRACT_TEXT_TOKENS)
            else ()
        ),
        (
            'changed_scope_lifecycle_copies',
            _source_has_any(text, (_CHANGED_SCOPE_PARSER_IMPORT, *_CHANGED_SCOPE_LIFECYCLE_TOKENS))
            and _has_changed_scope_lifecycle_copy(rel, tree),
        ),
        (
            'local_scoped_issue_result_copies',
            _source_has_any(text, tuple(_SCOPED_ISSUE_RESULT_FIELDS))
            and _has_local_scoped_issue_result_copy(rel, tree),
        ),
        *(
            issue_outcome_category_records(rel, tree)
            if _source_has_any(text, (_ISSUE_CHECK_OUTCOME_IMPORT,))
            else ()
        ),
        *(
            entrypoint_wrapper_category_records(rel, tree)
            if _source_has_any(text, _ENTRYPOINT_WRAPPER_TEXT_TOKENS)
            else ()
        ),
        (
            'test_run_option_declaration_copies',
            _source_has_any(text, _TEST_RUN_OPTION_FLAGS)
            and _has_test_run_option_declaration_copy(rel, tree),
        ),
        (
            'policy_catalog_command_builder_copies',
            _source_has_any(text, tuple(_POLICY_CATALOG_COMMAND_BUILDER_IMPORTS))
            and _has_policy_catalog_command_builder_copy(rel, tree),
        ),
        (
            'command_plane_required_lookup_copies',
            _source_has_any(text, tuple(_COMMAND_PLANE_OPTIONAL_BUILDER_IMPORTS))
            and _has_command_plane_required_lookup_copy(rel, tree),
        ),
        (
            'artifact_sync_lifecycle_copies',
            _source_has_any(text, _ARTIFACT_SYNC_TEXT_TOKENS)
            and _has_artifact_sync_lifecycle_copy(rel, tree),
        ),
        (
            'local_shape_normalizer_copies',
            _source_has_any(text, tuple(_SHAPE_NORMALIZER_HELPER_NAMES))
            and _has_local_shape_normalizer_copy(rel, tree),
        ),
        (
            'lazy_policy_attribute_annotation_copies',
            'ATTRIBUTE_NAMES' in text and _has_lazy_policy_attribute_annotation_copy(tree),
        ),
        (
            'generated_docstring_boilerplate_copies',
            _has_generated_docstring_boilerplate(rel, text),
        ),
        (
            'structured_docstring_section_copies',
            _has_structured_docstring_section(rel, text),
        ),
        (
            'explicit_entrypoint_script_path_copies',
            _source_has_any(text, ('script_path=Path(__file__)', 'script_path = Path(__file__)'))
            and _has_explicit_entrypoint_script_path_copy(rel, tree),
        ),
        (
            'explicit_bootstrap_repo_path_copies',
            _source_has_any(text, ('bootstrap_repo_paths(Path(__file__))',))
            and _has_explicit_bootstrap_repo_path_copy(rel, tree),
        ),
        (
            'direct_check_report_emission_copies',
            _source_has_any(text, ('emit_report',))
            and _has_direct_check_report_emission_copy(rel, tree),
        ),
        (
            'direct_structured_report_emission_copies',
            _source_has_any(text, ('emit_report', 'render_report_payload'))
            and _has_direct_structured_report_emission_copy(rel, tree),
        ),
        ('export_noise_files', _has_export_noise(rel, tree)),
    )
    return tuple(category for category, present in detected if present)


# ============================================================================
# Private Helpers
# ============================================================================


def _source_has_any(source: str, tokens: Iterable[str]) -> bool:
    if not source:
        return True
    return any(token in source for token in tokens)


def _has_generated_docstring_boilerplate(rel: str, text: str) -> bool:
    if rel.endswith(_GENERATED_DOCSTRING_BOILERPLATE_OWNER_SUFFIX):
        return False
    if not text.strip():
        return False
    return _source_has_any(text, _GENERATED_DOCSTRING_BOILERPLATE_TOKENS) or all(
        token in text for token in _GENERATED_ATTRIBUTE_DOCSTRING_TOKENS
    )


def _has_structured_docstring_section(rel: str, text: str) -> bool:
    if rel.endswith(_STRUCTURED_DOCSTRING_SECTION_OWNER_SUFFIX):
        return False
    if not text.strip():
        return False
    if _has_generated_docstring_boilerplate(rel, text):
        return False
    return _source_has_any(text, _STRUCTURED_DOCSTRING_SECTION_TOKENS)


def _has_explicit_entrypoint_script_path_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_ENTRYPOINT_SCRIPT_PATH_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node.func) not in _ENTRYPOINT_SCRIPT_PATH_CALLS:
            continue
        if any(
            keyword.arg == 'script_path' and _is_path_file_expr(keyword.value)
            for keyword in node.keywords
        ):
            return True
    return False


def _has_explicit_bootstrap_repo_path_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_BOOTSTRAP_REPO_PATH_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or _call_name(node.func) != 'bootstrap_repo_paths':
            continue
        if node.args and _is_path_file_expr(node.args[0]):
            return True
    return False


def _has_direct_check_report_emission_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_DIRECT_CHECK_REPORT_OWNER_SUFFIX):
        return False
    if not any(marker in rel for marker in _DIRECT_CHECK_REPORT_SCAN_MARKERS):
        return False
    return _imports_any(tree, 'di_effect_tooling.cli.reporting.output', ('emit_report',))


def _has_direct_structured_report_emission_copy(rel: str, tree: ast.AST) -> bool:
    if _rel_ends_any(rel, _DIRECT_STRUCTURED_REPORT_OWNER_SUFFIXES):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or _call_name(node.func) != 'emit_report':
            continue
        if (
            node.args
            and isinstance(node.args[0], ast.Call)
            and _call_name(node.args[0].func) == 'render_report_payload'
        ):
            return True
    return False


def _is_path_file_expr(node: ast.AST) -> bool:
    if isinstance(node, ast.Call) and _call_name(node.func) == 'Path':
        return bool(node.args) and _name(node.args[0]) == '__file__'
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr == 'resolve' and _is_path_file_expr(node.func.value)
    return False


def _name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    return None


def _imports_simple_namespace(tree: ast.AST) -> bool:
    return _imports_any(tree, 'types', ('SimpleNamespace',))


def _has_local_parse_args(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in {'_parse_args', 'parse_args'}:
            return True
    return False


def _has_cache_protocol_copy(rel: str, tree: ast.AST) -> bool:
    if _rel_ends_any(rel, _CACHE_PROTOCOL_OWNER_SUFFIXES):
        return False
    imports = _imported_names_from(tree, 'di_effect_tooling.cli.runtime_support.cache')
    hits = len(imports.intersection(_CACHE_PROTOCOL_TOKENS))
    return hits >= _CACHE_PROTOCOL_COPY_THRESHOLD


def _import_copy_category_records(
    rel: str,
    tree: ast.AST,
    text: str,
) -> Tuple[Tuple[str, bool], ...]:
    return tuple(
        (
            category,
            _source_has_any(text, tokens)
            and not _rel_ends_any(rel, owner_suffixes)
            and _imports_any(tree, module, imports),
        )
        for category, tokens, module, imports, owner_suffixes in _IMPORT_COPY_RULES
    )


def _call_copy_category_records(
    rel: str,
    tree: ast.AST,
    text: str,
) -> Tuple[Tuple[str, bool], ...]:
    calls = _called_names(tree)
    return tuple(
        (
            category,
            _source_has_any(text, tokens)
            and not _rel_ends_any(rel, owner_suffixes)
            and bool(calls.intersection(names)),
        )
        for category, tokens, names, owner_suffixes in _CALL_COPY_RULES
    )


def _has_changed_scope_lifecycle_copy(rel: str, tree: ast.AST) -> bool:
    if _rel_ends_any(
        rel,
        (
            '/cli/reporting/checks/root_issue_check.py',
            '/cli/reporting/checks/command_lifecycle.py',
            '/cli/reporting/checks/lifecycle/changed_scope.py',
            '/cli/reporting/checks/status.py',
            '/cli/runtime_support/parsing/arguments.py',
        ),
    ):
        return False
    parser_imported = _imports_any(
        tree,
        'di_effect_tooling.cli.runtime_support.parsing.arguments',
        (_CHANGED_SCOPE_PARSER_IMPORT,),
    )
    report_imports = _imported_names_from(
        tree,
        'di_effect_tooling.cli.reporting.checks.report',
    )
    return parser_imported or set(_CHANGED_SCOPE_LIFECYCLE_TOKENS).issubset(report_imports)


def _has_local_scoped_issue_result_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_SCOPED_ISSUE_RESULT_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        fields = {
            item.target.id
            for item in node.body
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
        }
        if _SCOPED_ISSUE_RESULT_FIELDS.issubset(fields):
            return True
    return False


def _has_test_run_option_declaration_copy(rel: str, tree: ast.AST) -> bool:
    if not _is_test_run_option_scan_target(rel):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _TEST_RUN_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_policy_catalog_command_builder_copy(rel: str, tree: ast.AST) -> bool:
    if rel.startswith('tests/'):
        return False
    if '/repo/policy/catalog/' not in rel:
        return False
    if rel.endswith('/repo/policy/catalog/registry/steps.py'):
        return False
    return _imports_any(
        tree,
        'di_effect_tooling.repo.runtime.command_plane_registry.execution.commands',
        _POLICY_CATALOG_COMMAND_BUILDER_IMPORTS,
    )


def _has_command_plane_required_lookup_copy(rel: str, tree: ast.AST) -> bool:
    if any(rel.endswith(suffix) for suffix in _COMMAND_PLANE_REQUIRED_LOOKUP_OWNER_SUFFIXES):
        return False
    if not _imports_command_plane_optional_builder(tree):
        return False
    return _has_non_optional_command_plane_registration_failure(tree)


def _has_artifact_sync_lifecycle_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_ARTIFACT_SYNC_OWNER_SUFFIX):
        return False
    if _has_single_projection_artifact_sync_call(tree):
        return True
    imported_text_reader = False
    imported_text_writer = False
    status_literal = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module == 'di_effect_stdlib.io.text':
                imported_text_reader = imported_text_reader or any(
                    alias.name in _ARTIFACT_TEXT_READ_IMPORTS for alias in node.names
                )
            if node.module == 'di_effect_tooling.repo.runtime.artifacts.writing.text':
                imported_text_writer = imported_text_writer or any(
                    alias.name == 'write_text_path' for alias in node.names
                )
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value.lower()
            status_literal = status_literal or any(
                token in value for token in _ARTIFACT_SYNC_STATUS_TOKENS
            )
    return imported_text_reader and imported_text_writer and status_literal


def _has_single_projection_artifact_sync_call(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node.func) not in _ARTIFACT_SYNC_SINGLE_PROJECTION_CALLS:
            continue
        if node.args and isinstance(node.args[0], ast.List) and len(node.args[0].elts) == 1:
            return True
    return False


def _has_local_shape_normalizer_copy(rel: str, tree: ast.AST) -> bool:
    if any(rel.endswith(suffix) for suffix in _SHAPE_NORMALIZER_OWNER_SUFFIXES):
        return False
    return any(
        isinstance(node, ast.FunctionDef) and node.name in _SHAPE_NORMALIZER_HELPER_NAMES
        for node in ast.walk(tree)
    )


def _has_lazy_policy_attribute_annotation_copy(tree: ast.Module) -> bool:
    lazy_names = {
        name
        for node in tree.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name) and 'ATTRIBUTE_NAMES' in target.id
        for name in _string_sequence_values(node.value)
    }
    return any(
        isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id in lazy_names
        for node in tree.body
    )


def _string_sequence_values(node: ast.AST) -> Tuple[str, ...]:
    if not isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return ()
    return tuple(value for item in node.elts for value in (_string_constant(item),) if value)


def _imports_command_plane_optional_builder(tree: ast.AST) -> bool:
    return _imports_any(
        tree,
        'di_effect_tooling.repo.runtime.command_plane_registry.execution.commands',
        _COMMAND_PLANE_OPTIONAL_BUILDER_IMPORTS,
    )


def _imports_any(tree: ast.AST, module: str, names: Iterable[str]) -> bool:
    return bool(_imported_names_from(tree, module).intersection(names))


def _rel_ends_any(rel: str, suffixes: Iterable[str]) -> bool:
    return any(rel.endswith(suffix) for suffix in suffixes)


def _imported_names_from(tree: ast.AST, module: str) -> FrozenSet[str]:
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == module:
            imports.update(alias.name for alias in node.names)
    return frozenset(imports)


def _call_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _called_names(tree: ast.AST) -> FrozenSet[str]:
    return frozenset(
        name
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        for name in (_call_name(node.func),)
        if name is not None
    )


def _has_non_optional_command_plane_registration_failure(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        value = node.value.lower()
        if ' '.join(_COMMAND_PLANE_REGISTRATION_FAILURE_WORDS) not in value:
            continue
        if 'optional' not in value:
            return True
    return False


def _is_test_run_option_scan_target(rel: str) -> bool:
    return _TEST_RUN_OPTION_ROOT in rel and not rel.endswith(_TEST_RUN_OPTION_OWNER_SUFFIX)


def _is_typer_option_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr == 'Option'
    return isinstance(func, ast.Name) and func.id == 'Option'


def _string_constant(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _has_export_noise(rel: str, tree: ast.Module) -> bool:
    if _has_dunder_all_assignment(tree):
        return True
    if not rel.endswith('/__init__.py'):
        return False
    body = list(tree.body)
    if body and is_docstring_expr(body[0]):
        body = body[1:]
    if not body:
        return False
    return any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in body)


def _has_dunder_all_assignment(tree: ast.Module) -> bool:
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
        if any(isinstance(target, ast.Name) and target.id == '__all__' for target in targets):
            return True
    return False

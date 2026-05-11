"""Convergence-shape inspection.

Responsibility: expose structural boilerplate pressure that hides missing kernel reuse.
Usage: import from convergence CLI surfaces and focused governance tests.
Boundary: read-only Python source inspection; no command-plane registration or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.runtime_support.parsing.arguments import (
    parse_compact_cli_args_with_integer_options,
)
from di_effect_tooling.repo.layout.package_boundary import (
    package_boundary_docstring_is_verbose_template,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape_categories import (
    module_shape_categories,
)
from di_effect_tooling.repo.python_ast._passthrough import function_passthrough_target
from di_effect_tooling.repo.python_ast._passthrough import module_function_names
from di_effect_tooling.repo.python_ast._passthrough import module_import_aliases
from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Convergence shape'
CHECK_HINT = (
    'replace structural boilerplate with canonical attrs value objects, command kernels, '
    'and cache/report lifecycle owners'
)
CACHE_ENV = 'DI_EFFECT_CONVERGENCE_SHAPE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CONVERGENCE_SHAPE_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'convergence-shape'
DEFAULT_CACHE_PATH = Path('var/cache/repo/convergence_shape.json')
_DEFAULT_SCAN_ROOTS = ('packages', '.githooks', 'examples')
_PACKAGE_BOUNDARY_SCAN_ROOTS = ('packages', '.githooks', 'tests', 'examples')
_ATTRS_MARKERS = (
    'di_effect_compat.runtime.attrs',
    '@frozen',
    '@define',
    '@attrs.frozen',
    '@attrs.define',
)
_MANUAL_DATA_ASSIGNMENT_THRESHOLD = 3
_CONVERGENCE_SHAPE_FIELDS = (
    'manual_data_inits',
    'simple_namespace_files',
    'namedtuple_classes',
    'dead_code_residue_copies',
    'local_parse_args',
    'cache_protocol_copies',
    'scoped_batch_cache_lifecycle_copies',
    'manual_preflight_cache_binding_copies',
    'cache_cli_option_copies',
    'evidence_cli_option_copies',
    'env_file_cli_contract_copies',
    'command_surface_cli_contract_copies',
    'export_noise_files',
    'private_passthrough_functions',
    'verbose_package_boundary_inits',
    'compact_integer_parser_copies',
    'changed_scope_lifecycle_copies',
    'direct_no_arg_lifecycle_handle_copies',
    'fingerprint_issue_result_copies',
    'fingerprint_cache_lifecycle_copies',
    'scoped_issue_result_cli_copies',
    'local_scoped_issue_result_copies',
    'status_check_result_cli_copies',
    'direct_issue_check_evaluation_copies',
    'direct_issue_outcome_owner_bypass_copies',
    'typer_argv_projection_copies',
    'typer_main_wrapper_copies',
    'typer_run_app_main_wrapper_copies',
    'declared_issue_main_wrapper_copies',
    'declared_issue_check_facade_copies',
    'test_run_option_declaration_copies',
    'task_lifecycle_cli_contract_copies',
    'temporal_runtime_cli_contract_copies',
    'changed_scope_cli_contract_copies',
    'test_run_app_main_wrapper_copies',
    'direct_container_plan_calls',
    'policy_catalog_command_builder_copies',
    'command_plane_required_lookup_copies',
    'artifact_sync_lifecycle_copies',
    'local_shape_normalizer_copies',
    'lazy_policy_attribute_annotation_copies',
    'generated_docstring_boilerplate_copies',
    'structured_docstring_section_copies',
    'explicit_entrypoint_script_path_copies',
    'explicit_bootstrap_repo_path_copies',
    'direct_check_report_emission_copies',
    'direct_structured_report_emission_copies',
    'example_output_owner_bypasses',
    'inactive_refactor_opportunity_commands',
)
_BUDGET_FINDING_FIELDS = tuple(
    (field_name, field_name, f'max_{field_name}') for field_name in _CONVERGENCE_SHAPE_FIELDS
)
_CONVERGENCE_SHAPE_FIELD_SET = frozenset(_CONVERGENCE_SHAPE_FIELDS)
_SUMMARY_LABEL_WORDS = {
    'argv': 'argv',
    'cli': 'CLI',
    'ssot': 'SSOT',
    'typer': 'Typer',
}
_FLAG_OPTIONS = {
    '--strict': ('strict', True),
    '--advisory': ('strict', False),
}
_INACTIVE_REFACTOR_OPPORTUNITY_NEEDLE = "overrides={'name': " + "'refactor"

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConvergenceShapeBudget:
    """Structural convergence budget for advisory or strict checks."""

    strict: bool = False
    limits: Mapping[str, Optional[int]] = field(factory=dict)

    def __init__(self, *, strict: bool = False, **limits: Optional[int]) -> None:
        """Create a budget from ``max_<shape-field>`` limits."""
        _raise_unknown_shape_keys(limits, prefix='max_')
        object.__setattr__(self, 'strict', bool(strict))
        object.__setattr__(
            self,
            'limits',
            {name: value for name, value in limits.items() if value is not None},
        )

    def __getattr__(self, name: str) -> Optional[int]:
        """Expose ``max_<shape-field>`` attributes from the shared field table."""
        if name.startswith('max_') and name[4:] in _CONVERGENCE_SHAPE_FIELD_SET:
            return self.limits.get(name)
        raise AttributeError(name)


@frozen
class ConvergenceShapeSnapshot:
    """Structural boilerplate snapshot for one repository scan."""

    scanned_files: int
    findings: Mapping[str, Tuple[str, ...]] = field(factory=dict)

    def __init__(self, scanned_files: int, **findings: Sequence[str]) -> None:
        """Create a snapshot from category findings keyed by shared shape field."""
        _raise_unknown_shape_keys(findings)
        object.__setattr__(self, 'scanned_files', int(scanned_files))
        object.__setattr__(
            self,
            'findings',
            {
                field_name: tuple(findings.get(field_name, ()))
                for field_name in _CONVERGENCE_SHAPE_FIELDS
            },
        )

    def __getattr__(self, name: str) -> Tuple[str, ...]:
        """Expose shape-field attributes from the shared finding table."""
        if name in _CONVERGENCE_SHAPE_FIELD_SET:
            return self.findings[name]
        raise AttributeError(name)


def convergence_shape_budget_value_options() -> Dict[str, str]:
    """Return CLI value options for convergence-shape budget fields."""
    return {
        f'--max-{snapshot_field.replace("_", "-")}': budget_field
        for _, snapshot_field, budget_field in _BUDGET_FINDING_FIELDS
    }


def build_convergence_shape_budget(
    *,
    strict: bool,
    integer_values: Mapping[str, Optional[int]],
) -> ConvergenceShapeBudget:
    """Build a budget object from parsed integer option values."""
    return ConvergenceShapeBudget(
        strict=strict,
        **{
            budget_field: integer_values.get(budget_field)
            for _, _, budget_field in _BUDGET_FINDING_FIELDS
        },
    )


def parse_convergence_shape_args(
    tokens: Sequence[str],
) -> Union[str, '_ParsedConvergenceShapeArgs']:
    """Parse convergence-shape command tokens."""
    parsed = parse_compact_cli_args_with_integer_options(
        tokens,
        flag_options=_FLAG_OPTIONS,
        value_options=convergence_shape_budget_value_options(),
        defaults={'strict': False},
        allow_positionals=True,
    )
    if isinstance(parsed, str):
        return parsed
    return _ParsedConvergenceShapeArgs(
        budget=build_convergence_shape_budget(
            strict=bool(parsed.values.get('strict', False)),
            integer_values=parsed.integer_values,
        ),
        scan_roots=tuple(parsed.positionals),
    )


def collect_convergence_shape_snapshot(
    root: Path,
    *,
    scan_roots: Optional[Sequence[str]] = None,
) -> ConvergenceShapeSnapshot:
    """Collect one structural boilerplate snapshot from governed Python sources."""
    findings = _empty_shape_findings()
    scanned_files = 0
    effective_scan_roots = scan_roots or _DEFAULT_SCAN_ROOTS
    for path in _iter_python_files(root, effective_scan_roots):
        rel = path.relative_to(root).as_posix()
        try:
            text = read_text(path, encoding='utf-8')
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeError) as exc:
            findings['manual_data_inits'].append(
                f'{rel}:1: unable to parse for convergence-shape check: {exc}'
            )
            continue
        scanned_files += 1
        for category in module_shape_categories(rel, tree, text):
            findings[category].append(rel)
        findings['example_output_owner_bypasses'].extend(
            _example_output_owner_bypass_findings(rel, text)
        )
        findings['inactive_refactor_opportunity_commands'].extend(
            _inactive_refactor_opportunity_findings(rel, text)
        )
        findings['private_passthrough_functions'].extend(
            _private_passthrough_function_findings(rel, tree)
        )
        if not _uses_attrs(text) and '__init__' in text and 'self.' in text:
            findings['manual_data_inits'].extend(_manual_data_init_findings(rel, tree))
        if 'NamedTuple' in text:
            findings['namedtuple_classes'].extend(_namedtuple_class_findings(rel, tree))
        findings['dead_code_residue_copies'].extend(_dead_code_residue_findings(rel, tree))
    findings['verbose_package_boundary_inits'].extend(
        _verbose_package_boundary_init_findings(
            root,
            scan_roots or _PACKAGE_BOUNDARY_SCAN_ROOTS,
        )
    )
    return ConvergenceShapeSnapshot(
        scanned_files=scanned_files,
        **_snapshot_findings(findings),
    )


def convergence_shape_issues(
    snapshot: ConvergenceShapeSnapshot,
    *,
    budget: Optional[ConvergenceShapeBudget] = None,
) -> List[str]:
    """Return structural convergence issues for one snapshot and budget."""
    effective_budget = budget or ConvergenceShapeBudget()
    thresholds = _effective_thresholds(effective_budget)
    issues: List[str] = []
    for category, snapshot_field, budget_field in _BUDGET_FINDING_FIELDS:
        _append_budget_issues(
            issues,
            category=category,
            findings=getattr(snapshot, snapshot_field),
            maximum=getattr(thresholds, budget_field),
        )
    return issues


def render_convergence_shape_summary(snapshot: ConvergenceShapeSnapshot) -> str:
    """Render a compact structural convergence summary."""
    parts = [f'files {snapshot.scanned_files}']
    parts.extend(
        f'{field_name} {len(getattr(snapshot, field_name))}'
        for field_name in _CONVERGENCE_SHAPE_FIELDS
    )
    return '; '.join(parts)


def convergence_shape_summary_rows(snapshot: ConvergenceShapeSnapshot) -> List[Tuple[str, object]]:
    """Return report rows for one convergence-shape snapshot."""
    rows: List[Tuple[str, object]] = [('Scanned files', snapshot.scanned_files)]
    rows.extend(
        (_shape_summary_label(field_name), len(getattr(snapshot, field_name)))
        for field_name in _CONVERGENCE_SHAPE_FIELDS
    )
    return rows


def compute_convergence_shape_fingerprint(
    root: Path,
    *,
    scan_roots: Optional[Sequence[str]] = None,
    budget: Optional[ConvergenceShapeBudget] = None,
) -> Optional[str]:
    """Return a fingerprint for one convergence-shape invocation."""
    effective_scan_roots = tuple(scan_roots or _DEFAULT_SCAN_ROOTS)
    effective_budget = budget or ConvergenceShapeBudget()
    tokens = [
        f'version:{CACHE_VERSION}',
        'scan_roots:{}'.format('\0'.join(effective_scan_roots)),
        f'budget.strict:{int(effective_budget.strict)}',
    ]
    for key, value in sorted(effective_budget.limits.items()):
        tokens.append(f'budget.{key}:{value}')
    policy_paths = sorted(Path(__file__).resolve().parent.rglob('*.py'))
    if not append_path_stat_tokens(tokens, policy_paths, label='policy'):
        return None
    source_paths = sorted(_iter_python_files(root, effective_scan_roots))
    if not append_path_stat_tokens(tokens, source_paths, label='source'):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ParsedConvergenceShapeArgs:
    budget: ConvergenceShapeBudget
    scan_roots: Tuple[str, ...] = field(factory=tuple, converter=tuple)


def _iter_python_files(root: Path, scan_roots: Sequence[str]) -> Iterable[Path]:
    for rel_root in scan_roots:
        start = root / rel_root
        if start.is_file() and start.suffix == '.py':
            yield start
            continue
        if not start.exists():
            continue
        for path in sorted(start.rglob('*.py')):
            if _is_skipped_path(path):
                continue
            yield path


def _is_skipped_path(path: Path) -> bool:
    parts = set(path.parts)
    return bool(parts & {'__pycache__', '.mypy_cache', '.pytest_cache', '.ruff_cache'})


def _shape_summary_label(field_name: str) -> str:
    words = field_name.split('_')
    rendered = [_SUMMARY_LABEL_WORDS.get(word, word) for word in words]
    rendered[0] = rendered[0].capitalize()
    return ' '.join(rendered)


def _empty_shape_findings() -> Dict[str, List[str]]:
    return {field_name: [] for field_name in _CONVERGENCE_SHAPE_FIELDS}


def _raise_unknown_shape_keys(values: Mapping[str, object], *, prefix: str = '') -> None:
    unknown = tuple(
        key
        for key in values
        if not isinstance(key, str)
        or not key.startswith(prefix)
        or key[len(prefix) :] not in _CONVERGENCE_SHAPE_FIELD_SET
    )
    if unknown:
        message = f'unknown convergence-shape field(s): {", ".join(map(str, unknown))}'
        raise TypeError(message)


def _snapshot_findings(findings: Dict[str, List[str]]) -> Dict[str, Tuple[str, ...]]:
    return {
        field_name: tuple(sorted(findings[field_name])) for field_name in _CONVERGENCE_SHAPE_FIELDS
    }


def _verbose_package_boundary_init_findings(
    root: Path,
    scan_roots: Sequence[str],
) -> List[str]:
    findings: List[str] = []
    for path in _iter_python_files(root, scan_roots):
        if path.name != '__init__.py':
            continue
        rel = path.relative_to(root).as_posix()
        try:
            text = read_text(path, encoding='utf-8')
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeError) as exc:
            findings.append(f'{rel}:1: unable to parse package boundary: {exc}')
            continue
        value = ast.get_docstring(tree, clean=False)
        if value is None or _has_module_runtime_body(tree):
            continue
        if package_boundary_docstring_is_verbose_template(value):
            findings.append(rel)
    return findings


def _has_module_runtime_body(tree: ast.Module) -> bool:
    body = list(tree.body)
    if body and is_docstring_expr(body[0]):
        body = body[1:]
    return bool(body)


def _uses_attrs(text: str) -> bool:
    return any(marker in text for marker in _ATTRS_MARKERS)


def _manual_data_init_findings(rel: str, tree: ast.AST) -> List[str]:
    findings: List[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        init_fn = _find_init(node)
        if init_fn is None:
            continue
        assignment_count = _manual_data_assignment_count(init_fn)
        if assignment_count < _MANUAL_DATA_ASSIGNMENT_THRESHOLD:
            continue
        findings.append(
            f'{rel}:{node.lineno}: class {node.name} hand-writes {assignment_count} data-field assignments; use di_effect_compat.runtime.attrs'
        )
    return findings


def _find_init(node: ast.ClassDef) -> Optional[ast.FunctionDef]:
    for item in node.body:
        if isinstance(item, ast.FunctionDef) and item.name == '__init__':
            return item
    return None


def _manual_data_assignment_count(init_fn: ast.FunctionDef) -> int:
    args = {arg.arg for arg in init_fn.args.args[1:]}
    args.update(arg.arg for arg in init_fn.args.kwonlyargs)
    count = 0
    for statement in init_fn.body:
        if is_docstring_expr(statement):
            continue
        if _is_self_data_assignment(statement, args):
            count += 1
            continue
        return 0
    return count


def _is_self_data_assignment(statement: ast.stmt, args: Set[str]) -> bool:
    if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
        return False
    target = statement.targets[0]
    if not isinstance(target, ast.Attribute) or not isinstance(target.value, ast.Name):
        return False
    if target.value.id != 'self':
        return False
    return _value_is_arg(statement.value, args)


def _value_is_arg(value: ast.AST, args: Set[str]) -> bool:
    if isinstance(value, ast.Name):
        return value.id in args
    if not isinstance(value, ast.Call) or len(value.args) != 1:
        return False
    if not isinstance(value.func, ast.Name) or value.func.id != 'tuple':
        return False
    argument = value.args[0]
    return isinstance(argument, ast.Name) and argument.id in args


def _namedtuple_class_findings(rel: str, tree: ast.AST) -> List[str]:
    findings: List[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        if any(_base_name(base) == 'NamedTuple' for base in node.bases):
            findings.append(
                f'{rel}:{node.lineno}: class {node.name} uses NamedTuple; prefer canonical attrs for evolving data holders'
            )
    return findings


def _dead_code_residue_findings(rel: str, tree: ast.AST) -> List[str]:
    findings: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Pass):
            findings.append(f'{rel}:{node.lineno}: bare pass hides missing semantics')
            continue
        if (
            isinstance(node, ast.Raise)
            and _raised_exception_name(node.exc) == 'NotImplementedError'
        ):
            findings.append(
                f'{rel}:{node.lineno}: NotImplementedError residue; use abstractmethod or a precise runtime exception'
            )
    return findings


def _raised_exception_name(node: Optional[ast.AST]) -> str:
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _base_name(base: ast.AST) -> str:
    if isinstance(base, ast.Name):
        return base.id
    if isinstance(base, ast.Attribute):
        return base.attr
    return ''


def _private_passthrough_function_findings(rel: str, tree: ast.Module) -> List[str]:
    aliases = module_import_aliases(tree)
    local_functions = module_function_names(tree)
    findings: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        target = function_passthrough_target(
            node,
            module_aliases=aliases,
            module_functions=local_functions,
            allow_expression_call=True,
            require_private=True,
            reject_decorated=True,
            skip_type_targets=True,
        )
        if not target:
            continue
        findings.append(f'{rel}:{node.lineno}: {node.name}->{target}')
    return findings


def _inactive_refactor_opportunity_findings(rel: str, text: str) -> List[str]:
    if _INACTIVE_REFACTOR_OPPORTUNITY_NEEDLE not in text:
        return []
    return [f'{rel}: refactor opportunity command is still bound to inactive placeholder']


def _example_output_owner_bypass_findings(rel: str, text: str) -> List[str]:
    if rel == 'examples/_runtime/output.py':
        return []
    if not rel.startswith('examples/'):
        return []
    if 'ConsoleOutput' not in text:
        return []
    return [f'{rel}: use examples._runtime.output for example ConsoleOutput construction']


def _effective_thresholds(budget: ConvergenceShapeBudget) -> ConvergenceShapeBudget:
    if not budget.strict:
        return budget
    return ConvergenceShapeBudget(
        strict=True,
        **{
            budget_field: _strict_value(getattr(budget, budget_field))
            for _, _, budget_field in _BUDGET_FINDING_FIELDS
        },
    )


def _strict_value(value: Optional[int]) -> int:
    return 0 if value is None else int(value)


def _append_budget_issues(
    issues: List[str],
    *,
    category: str,
    findings: Sequence[str],
    maximum: Optional[int],
) -> None:
    if maximum is None or len(findings) <= maximum:
        return
    issues.append(f'{category}:{len(findings)}: exceeds max {maximum}')
    issues.extend(findings)

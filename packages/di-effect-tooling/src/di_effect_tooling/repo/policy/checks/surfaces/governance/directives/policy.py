"""Agent-directive governance inspection helpers.

Responsibility: validate tracked agent directive payloads and their rule projection.
Usage: import from the agent-directives policy CLI or focused tests.
Boundary: repository inspection only; no terminal emission or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    collect_autonomous_convergence_protocol_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.collaboration_arbitration import (
    collect_collaboration_arbitration_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.command_registry import (
    collect_command_registry_authority_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.projections.rules import (
    collect_active_directive_heading_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.projections.rules import (
    read_rules_projection,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Agent directives'
CHECK_HINT = (
    'keep docs/_meta/agent_directives/*.json as valid JSON, keep rules/agents/directives.md '
    'projected to the same directive revision, and keep directive owner seams on real semantic '
    'modules rather than deleted forwarding facades; keep sync-state contracts machine-readable '
    'and wired into CLI/MCP mutation gates'
)
CACHE_ENV = 'DI_EFFECT_AGENT_DIRECTIVES_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_AGENT_DIRECTIVES_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'agent-directives'
DEFAULT_CACHE_PATH = Path('var/cache/repo/agent_directives.json')
_DIRECTIVE_ROOT = Path('docs/_meta/agent_directives')
_COMMAND_PLANE_DIRECTIVE_ID = 'repo.command_plane_convergence'
_GITHOOKS_GOVERNED_PREFIX = '.githooks/'
_GITHOOKS_POLICY_GATE = build_command_plane_tool_text('repo.check.layout.githooks')
_GITHOOKS_PARITY_RULE_REQUIRED_TOKENS = ('.githooks', 'packages')
_GITHOOKS_PARITY_RULE_LAYOUT_TOKENS = ('module-layout', 'section-layout')
_SYNC_STATE_CONTRACT_REQUIRED_TOKENS = {
    'top_level_fields': (
        'event_stream',
        'token',
        'agents',
        'selected_agent',
        'reasons',
        'followups',
    ),
    'agent_state_fields': (
        'agent_id',
        'progress_phase',
        'progress_summary',
        'progress_next_step',
        'progress_owned_paths',
        'progress_revision',
        'directive_id',
        'directive_revision',
        'unread_count',
        'observed_event_id',
        'observed_ts',
    ),
    'required_reasons': (
        'selected-agent-unread',
        'selected-agent-directive-drift',
        'selected-agent-missing-heartbeat',
        'selected-agent-stale-heartbeat',
        'selected-agent-stale-progress',
    ),
    'refresh_followups': ('observe', 'pulse'),
}
_SYNC_STATE_CONTRACT_REQUIRED_VALUES = {
    'event_stream_role': 'event-bus',
    'delivery': 'poll-cursor',
    'poll_tool': 'control_plane_sync_state',
    'ack_tool': 'control_plane_observe',
    'mutation_preflight_gate': 'fail-closed',
}
_SYNC_STATE_RUNTIME_GATE_TOKENS = {
    Path(
        'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
        'observation/command.py'
    ): {
        'resolve_agent_mutation_gate': ('_mutation_gate_sync_state', '_sync_state_mutation_gate'),
        '_mutation_gate_sync_state': ('sync_state_payload',),
        '_sync_state_mutation_gate': ('blocked', 'refresh_required', 'followups'),
    },
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/control_plane/preflight.py'
    ): {
        'mutation_preflight_payload': (
            '_sync_state_preflight_blocking_reasons',
            '_mutation_preflight_remediation',
        ),
        '_sync_state_preflight_blocking_reasons': ('blocked', 'refresh_required'),
        '_mutation_preflight_remediation': ('_sync_state_followups',),
    },
}

# ============================================================================
# Public API
# ============================================================================


def collect_agent_directive_issues(root: Path) -> List[str]:
    """Collect tracked agent-directive payload and projection issues."""
    issues: List[str] = []
    payloads = _load_directive_payloads(root, issues)
    rules_text = read_rules_projection(root, issues)
    for rel_path, payload in payloads:
        issues.extend(collect_active_directive_heading_issues(rel_path, payload, rules_text))
        issues.extend(collect_command_registry_authority_issues(root, rel_path, payload))
        issues.extend(_collect_sync_state_contract_issues(root, rel_path, payload))
        issues.extend(
            collect_autonomous_convergence_protocol_issues(
                rel_path,
                directive_id=payload.get('directive_id'),
                protocol=_mapping_at(
                    payload,
                    ('runtime_projection', 'autonomous_convergence_protocol'),
                ),
                rules_text=rules_text,
            )
        )
        issues.extend(
            collect_collaboration_arbitration_issues(
                rel_path,
                payload,
                rules_text,
                directive_id=_COMMAND_PLANE_DIRECTIVE_ID,
            )
        )
        issues.extend(_collect_python_module_governance_issues(rel_path, payload))
        issues.extend(_collect_runtime_projection_boundary_issues(root, payload))
    return issues


def compute_agent_directives_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for tracked agent-directive inputs."""
    tokens = [f'version:{CACHE_VERSION}']
    input_paths = _agent_directive_fingerprint_paths(root)
    if not append_path_stat_tokens(tokens, input_paths, label='agent-directives'):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_directive_payloads(
    root: Path,
    issues: List[str],
) -> List[Tuple[Path, Mapping[str, object]]]:
    directive_root = root / _DIRECTIVE_ROOT
    payloads: List[Tuple[Path, Mapping[str, object]]] = []
    if not directive_root.is_dir():
        issues.append(f'{_DIRECTIVE_ROOT.as_posix()}: missing directive payload directory')
        return payloads
    for path in sorted(directive_root.glob('*.json')):
        rel_path = path.relative_to(root)
        try:
            payloads.append((rel_path, load_json_mapping(path)))
        except (OSError, TypeError, ValueError) as exc:
            issues.append(f'{rel_path.as_posix()}: invalid JSON directive payload: {exc}')
    return payloads


def _agent_directive_fingerprint_paths(root: Path) -> List[Path]:
    paths: List[Path] = []
    directive_root = root / _DIRECTIVE_ROOT
    if directive_root.exists():
        paths.extend(sorted(directive_root.glob('*.json')))
    paths.append(root / 'rules/agents/directives.md')
    paths.append(root / CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH)
    paths.append(root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH)
    paths.extend(root / path for path in _SYNC_STATE_RUNTIME_GATE_TOKENS)
    paths.extend(sorted((root / 'packages').rglob('*.py')))
    paths.extend(sorted((root / '.githooks').rglob('*.py')))
    paths.extend(sorted(Path(__file__).resolve().parent.rglob('*.py')))
    return sorted({path.resolve() for path in paths})


def _collect_runtime_projection_boundary_issues(
    root: Path,
    payload: Mapping[str, object],
) -> List[str]:
    issues: List[str] = []
    module_boundaries = _mapping_at(payload, ('runtime_projection', 'module_boundaries'))
    if module_boundaries is None:
        return issues
    directive_id = _directive_label(payload)
    for raw_name, raw_boundary in sorted(module_boundaries.items()):
        boundary_name = _boundary_name(raw_name)
        boundary_label = f'{directive_id}.{boundary_name}'
        if not isinstance(raw_boundary, Mapping):
            issues.append(f'{boundary_label}: module boundary must be an object')
            continue
        boundary = cast(Mapping[str, object], raw_boundary)
        issues.extend(_collect_module_boundary_issues(root, boundary_label, boundary))
    return issues


def _collect_sync_state_contract_issues(
    root: Path,
    rel_path: Path,
    payload: Mapping[str, object],
) -> List[str]:
    if payload.get('directive_id') != _COMMAND_PLANE_DIRECTIVE_ID:
        return []
    contract = _mapping_at(payload, ('runtime_projection', 'sync_state_contract'))
    if contract is None:
        return [f'{rel_path.as_posix()}: missing runtime_projection.sync_state_contract']
    issues: List[str] = []
    for field, expected_tokens in _SYNC_STATE_CONTRACT_REQUIRED_TOKENS.items():
        missing = [
            token for token in expected_tokens if token not in _string_sequence(contract.get(field))
        ]
        if missing:
            issues.append(
                '{}: runtime_projection.sync_state_contract.{} missing {}'.format(
                    rel_path.as_posix(),
                    field,
                    ', '.join(missing),
                )
            )
    for field, expected_value in _SYNC_STATE_CONTRACT_REQUIRED_VALUES.items():
        if _optional_string(contract.get(field)) != expected_value:
            issues.append(
                f'{rel_path.as_posix()}: runtime_projection.sync_state_contract.{field} must be {expected_value}'
            )
    issues.extend(_collect_sync_state_runtime_gate_issues(root, rel_path))
    return issues


def _collect_python_module_governance_issues(
    rel_path: Path,
    payload: Mapping[str, object],
) -> List[str]:
    if payload.get('directive_id') != _COMMAND_PLANE_DIRECTIVE_ID:
        return []
    issues: List[str] = []
    governed_prefixes = _string_sequence(payload.get('governed_path_prefixes'))
    if _GITHOOKS_GOVERNED_PREFIX not in governed_prefixes:
        issues.append(
            f'{rel_path.as_posix()}: governed_path_prefixes missing {_GITHOOKS_GOVERNED_PREFIX}'
        )
    governance = _mapping_at(payload, ('runtime_projection', 'python_module_governance'))
    if governance is None:
        issues.append(f'{rel_path.as_posix()}: missing runtime_projection.python_module_governance')
        return issues
    policy_gates = _string_sequence(governance.get('policy_gates'))
    if _GITHOOKS_POLICY_GATE not in policy_gates:
        issues.append(
            f'{rel_path.as_posix()}: runtime_projection.python_module_governance.policy_gates missing {_GITHOOKS_POLICY_GATE}'
        )
    rules = _string_sequence(governance.get('rules'))
    if not any(_is_githooks_parity_rule(rule) for rule in rules):
        issues.append(
            f'{rel_path.as_posix()}: runtime_projection.python_module_governance.rules missing '
            '.githooks packages parity rule with module-layout or section-layout'
        )
    return issues


def _is_githooks_parity_rule(rule: str) -> bool:
    normalized = rule.lower()
    has_required_tokens = all(
        token in normalized for token in _GITHOOKS_PARITY_RULE_REQUIRED_TOKENS
    )
    has_layout_token = any(token in normalized for token in _GITHOOKS_PARITY_RULE_LAYOUT_TOKENS)
    return has_required_tokens and has_layout_token


def _collect_sync_state_runtime_gate_issues(root: Path, rel_path: Path) -> List[str]:
    issues: List[str] = []
    for gate_path, function_tokens in _SYNC_STATE_RUNTIME_GATE_TOKENS.items():
        path = root / gate_path
        try:
            source = read_text(path, encoding='utf-8')
            tree = ast.parse(source, filename=gate_path.as_posix())
        except OSError as exc:
            issues.append(
                f'{rel_path.as_posix()}: sync-state runtime gate unreadable: {gate_path}: {exc}'
            )
            continue
        except SyntaxError as exc:
            issues.append(
                f'{rel_path.as_posix()}: sync-state runtime gate not parseable: {gate_path}: {exc}'
            )
            continue
        functions = _function_source_map(source, tree)
        for function_name, required_tokens in function_tokens.items():
            function_source = functions.get(function_name)
            if function_source is None:
                issues.append(
                    f'{rel_path.as_posix()}: sync-state runtime gate {gate_path.as_posix()} missing function {function_name}'
                )
                continue
            for token in required_tokens:
                if token not in function_source:
                    issues.append(
                        f'{rel_path.as_posix()}: sync-state runtime gate {gate_path.as_posix()}.{function_name} missing token {token}'
                    )
    return issues


def _collect_module_boundary_issues(
    root: Path,
    boundary_label: str,
    boundary: Mapping[str, object],
) -> List[str]:
    owner_seams = _string_sequence(boundary.get('owner_seams'))
    deleted_modules = _string_sequence(boundary.get('deleted_modules'))
    deleted_paths = _string_sequence(boundary.get('deleted_paths'))
    deleted_imports = _string_sequence(boundary.get('deleted_imports')) or deleted_modules
    owner_surfaces = _owner_surface_sequence(boundary)
    import_scan_roots, import_scan_issues = _import_scan_roots(root, boundary_label, boundary)

    issues: List[str] = []
    issues.extend(import_scan_issues)
    issues.extend(_collect_owner_seam_issues(root, boundary_label, owner_seams, deleted_modules))
    issues.extend(_collect_deleted_module_issues(root, boundary_label, deleted_modules))
    issues.extend(_collect_deleted_path_issues(root, boundary_label, deleted_paths))
    issues.extend(_collect_owner_surface_issues(root, boundary_label, owner_surfaces))
    if deleted_imports and import_scan_roots:
        issues.extend(
            _collect_deleted_import_issues(
                root,
                boundary_label,
                deleted_imports,
                import_scan_roots,
            )
        )
    return issues


def _collect_owner_seam_issues(
    root: Path,
    boundary_label: str,
    owner_seams: Sequence[str],
    deleted_modules: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    overlap = sorted(set(owner_seams).intersection(deleted_modules))
    for module_name in overlap:
        issues.append(f'{boundary_label}: owner seam is also deleted: {module_name}')
    for module_name in owner_seams:
        if _source_module_path(root, module_name) is None:
            issues.append(f'{boundary_label}: owner seam module is missing: {module_name}')
    return issues


def _collect_deleted_module_issues(
    root: Path,
    boundary_label: str,
    deleted_modules: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for module_name in deleted_modules:
        existing = _source_module_path(root, module_name)
        if existing is not None:
            issues.append(
                f'{boundary_label}: deleted module exists at {existing.relative_to(root).as_posix()}: {module_name}'
            )
    return issues


def _collect_deleted_path_issues(
    root: Path,
    boundary_label: str,
    deleted_paths: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for rel in deleted_paths:
        path = root / rel
        if path.exists():
            issues.append(f'{boundary_label}: deleted path exists: {rel}')
    return issues


def _collect_owner_surface_issues(
    root: Path,
    boundary_label: str,
    owner_surfaces: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for owner_surface in owner_surfaces:
        surface_issue = _owner_surface_issue(root, owner_surface)
        if surface_issue:
            issues.append(f'{boundary_label}: {surface_issue}')
    return issues


def _collect_deleted_import_issues(
    root: Path,
    boundary_label: str,
    deleted_imports: Sequence[str],
    import_scan_roots: Sequence[Path],
) -> List[str]:
    issues: List[str] = []
    for path in _iter_python_files(import_scan_roots):
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'), filename=path.as_posix())
        except (OSError, SyntaxError) as exc:
            rel = path.relative_to(root).as_posix()
            issues.append(f'{boundary_label}: import scan target is not parseable: {rel}: {exc}')
            continue
        rel = path.relative_to(root).as_posix()
        for imported in _imported_module_names(tree):
            deleted = _deleted_import_match(imported, deleted_imports)
            if deleted:
                issues.append(
                    f'{boundary_label}: deleted module import in {rel}: {imported} -> {deleted}'
                )
    return issues


def _mapping_at(
    payload: Mapping[str, object],
    keys: Sequence[str],
) -> Optional[Mapping[str, object]]:
    current: object = payload
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = cast(Mapping[str, object], current).get(key)
    if isinstance(current, Mapping):
        return cast(Mapping[str, object], current)
    return None


def _directive_label(payload: Mapping[str, object]) -> str:
    directive_id = payload.get('directive_id')
    if isinstance(directive_id, str) and directive_id.strip():
        return directive_id.strip()
    return 'unknown_directive'


def _boundary_name(value: object) -> str:
    text = str(value or '').strip()
    return text or 'unnamed_boundary'


def _string_sequence(value: object) -> Tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _optional_string(value: object) -> str:
    if isinstance(value, str):
        return value.strip()
    return ''


def _owner_surface_sequence(boundary: Mapping[str, object]) -> Tuple[str, ...]:
    values: List[str] = []
    singular = _optional_string(boundary.get('owner_surface'))
    if singular:
        values.append(singular)
    for item in _string_sequence(boundary.get('owner_surfaces')):
        if item not in values:
            values.append(item)
    return tuple(values)


def _import_scan_roots(
    root: Path,
    boundary_label: str,
    boundary: Mapping[str, object],
) -> Tuple[Tuple[Path, ...], List[str]]:
    issues: List[str] = []
    paths: List[Path] = []
    for rel in _string_sequence(boundary.get('import_scan_roots')):
        path = root / rel
        if not path.exists():
            issues.append(f'{boundary_label}: import_scan_root is missing: {rel}')
            continue
        paths.append(path)
    return tuple(paths), issues


def _source_roots(root: Path) -> Iterable[Path]:
    yield root
    packages_root = root / 'packages'
    if not packages_root.is_dir():
        return
    for src_root in sorted(packages_root.glob('*/src')):
        if src_root.is_dir():
            yield src_root


def _source_module_path(root: Path, module_name: str) -> Optional[Path]:
    module_rel = Path(*module_name.split('.'))
    for source_root in _source_roots(root):
        module_file = source_root / module_rel.with_suffix('.py')
        if module_file.is_file():
            return module_file
        package_file = source_root / module_rel / '__init__.py'
        if package_file.is_file():
            return package_file
    return None


def _iter_python_files(roots: Sequence[Path]) -> Iterable[Path]:
    seen = set()
    for root in roots:
        candidates = (root,) if root.is_file() else sorted(root.rglob('*.py'))
        for path in candidates:
            if not path.is_file() or path.suffix != '.py':
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield path


def _owner_surface_issue(root: Path, owner_surface: str) -> str:
    module_name, _, symbol_name = owner_surface.rpartition('.')
    if not module_name or not symbol_name:
        return f'owner_surface must be a fully-qualified module symbol: {owner_surface}'
    module_path = _source_module_path(root, module_name)
    if module_path is None:
        return f'owner_surface module is missing: {module_name}'
    try:
        tree = ast.parse(read_text(module_path, encoding='utf-8'), filename=module_path.as_posix())
    except (OSError, SyntaxError) as exc:
        return f'owner_surface module is not parseable: {module_name}: {exc}'
    if not _module_defines_symbol(tree, symbol_name):
        return f'owner_surface symbol is missing: {owner_surface}'
    return ''


def _module_defines_symbol(tree: ast.Module, symbol_name: str) -> bool:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == symbol_name:
                return True
            continue
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == symbol_name:
                    return True
            continue
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == symbol_name
        ):
            return True
    return False


def _function_source_map(source: str, tree: ast.Module) -> Mapping[str, str]:
    functions = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        functions[node.name] = ast.get_source_segment(source, node) or ''
    return functions


def _imported_module_names(tree: ast.Module) -> Iterable[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
            continue
        if isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
            for alias in node.names:
                if alias.name == '*':
                    continue
                yield f'{node.module}.{alias.name}'


def _deleted_import_match(imported: str, deleted_modules: Sequence[str]) -> str:
    for deleted in deleted_modules:
        if imported == deleted or imported.startswith(f'{deleted}.'):
            return deleted
    return ''

"""Analysis helpers for quality tooling inventory generation."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.governance_kernel import load_governance_kernel_profile
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Config
# ============================================================================

_GITHOOK_ENTRYPOINTS = (
    Path('.githooks/commit-msg'),
    Path('.githooks/post-merge'),
    Path('.githooks/post-rewrite'),
    Path('.githooks/pre-commit'),
    Path('.githooks/pre-push'),
)
_LINT_CONFIG_ROOT = Path('.config/lint')
_SCRIPTS_ROOT = Path('scripts')
_SCRIPT_MODULE_LITERAL_RE = re.compile(r'\bscripts\.(?:checks|run)\.[A-Za-z0-9_\.]+\b')
_SCRIPT_PATH_LITERAL_RE = re.compile(r'\bscripts/(?:checks|run)/[A-Za-z0-9_\-/]+\.py\b')
_COMPATIBILITY_SCRIPT_ALIASES = {
    'scripts/checks/check_internal_imports.py': (
        'scripts/checks/check_package_import_contracts.py',
        'scripts/checks/check_module_dependency_contracts.py',
        'scripts/checks/check_import_boundary_contracts.py',
    ),
    'scripts/checks/check_layered_defaults.py': (
        'scripts/checks/check_action_profile_contracts.py',
    ),
    'scripts/checks/check_openspec_capability_registry.py': (
        'scripts/checks/check_openspec_capability_profiles.py',
    ),
    'scripts/checks/check_tier_dependencies.py': (
        'scripts/checks/check_assembly_dependency_contracts.py',
    ),
}


def _safe_string(value: object) -> str:
    """Return normalized string representation."""
    if not isinstance(value, str):
        return ''
    return value.strip()


def _string_list(value: object) -> List[str]:
    """Return list of non-empty strings."""
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            items.append(token)
    return items


def _normalize_script_token(token: str) -> str:
    """Normalize a script/module token into a repo-relative script path."""
    cleaned = token.strip().replace('\\', '/')
    if cleaned.endswith('.py'):
        return cleaned
    if cleaned.startswith('scripts.'):
        return cleaned.replace('.', '/') + '.py'
    return cleaned


def _module_token_to_script_path(token: str) -> str:
    """Convert a scripts.* module token into a repo-relative script path."""
    normalized = _normalize_script_token(token)
    if normalized.startswith('scripts/') and normalized.endswith('.py'):
        return normalized
    return ''


def _collect_governance_kernel_profile_script_paths(
    root: Path,
    *,
    load_governance_kernel_profile_fn=load_governance_kernel_profile,
) -> Set[str]:
    """Collect canonical proof wrapper script paths from the governance kernel profile."""
    try:
        profile = load_governance_kernel_profile_fn(root)
    except FileNotFoundError:
        return set()
    script_paths: Set[str] = set()
    for section_name in ('proof_sets', 'projection_sets', 'construction_sets'):
        section = profile.get(section_name)
        if not isinstance(section, dict):
            continue
        for item in section.values():
            if not isinstance(item, dict):
                continue
            for command in _string_list(item.get('commands')):
                stripped = command.strip()
                if not stripped:
                    continue
                refs = _extract_script_string_refs(stripped, set())
                for script_path in refs:
                    if script_path.startswith(('scripts/checks/', 'scripts/run/')):
                        script_paths.add(script_path)
                if stripped.startswith('scripts/') and stripped.endswith('.py'):
                    script_paths.add(stripped)
    return script_paths


def _collect_lint_config_inventory(root: Path) -> Dict[str, object]:
    """Collect lint configuration files under .config/lint."""
    lint_root = root / _LINT_CONFIG_ROOT
    files: List[str] = []
    if lint_root.exists():
        for path in sorted(lint_root.rglob('*'), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            files.append(path.relative_to(root).as_posix())
    return {'file_count': len(files), 'files': files}


def _extract_script_string_refs(value: str, known_paths: Set[str]) -> Set[str]:
    """Extract script path references from a string literal."""
    refs: Set[str] = set()
    stripped = value.strip().replace('\\', '/')
    if not stripped:
        return refs
    path_token = _module_token_to_script_path(stripped)
    if path_token and (not known_paths or path_token in known_paths):
        refs.add(path_token)
    normalized_path = _normalize_script_token(stripped)
    if normalized_path.startswith(('scripts/checks/', 'scripts/run/')) and (
        not known_paths or normalized_path in known_paths
    ):
        refs.add(normalized_path)
    for token in _SCRIPT_MODULE_LITERAL_RE.finditer(stripped):
        path_token = _module_token_to_script_path(token.group(0))
        if path_token and (not known_paths or path_token in known_paths):
            refs.add(path_token)
    for token in _SCRIPT_PATH_LITERAL_RE.finditer(stripped):
        path_token = _normalize_script_token(token.group(0))
        if path_token and (not known_paths or path_token in known_paths):
            refs.add(path_token)
    return refs


def _extract_script_refs_from_python(
    path: Path,
    *,
    root: Path,
    known_paths: Set[str],
) -> List[str]:
    """Extract referenced script modules/paths from a Python file."""
    rel = path.relative_to(root).as_posix()
    source = read_text(path, encoding='utf-8', errors='replace')
    refs: Set[str] = set()

    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                path_token = _module_token_to_script_path(alias.name)
                if path_token in known_paths:
                    refs.add(path_token)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                base_token = _module_token_to_script_path(node.module)
                if base_token in known_paths:
                    refs.add(base_token)
                if node.module.startswith('scripts.'):
                    for alias in node.names:
                        if alias.name == '*':
                            continue
                        joined = _module_token_to_script_path(
                            '{0}.{1}'.format(node.module, alias.name)
                        )
                        if joined in known_paths:
                            refs.add(joined)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            refs.update(_extract_script_string_refs(node.value, known_paths))
    refs.discard(rel)
    return sorted(refs)


def _build_script_reference_graph(root: Path, script_paths: Iterable[str]) -> Dict[str, List[str]]:
    """Build a static graph of script-to-script references across scripts/."""
    known_paths = set(script_paths)
    graph: Dict[str, List[str]] = {}
    for rel in sorted(known_paths):
        path = root / rel
        if not path.is_file():
            graph[rel] = []
            continue
        graph[rel] = _extract_script_refs_from_python(path, root=root, known_paths=known_paths)
    return graph


def _expand_script_references(seeds: Set[str], graph: Dict[str, List[str]]) -> Set[str]:
    """Expand direct script references through the static script graph."""
    covered = {seed for seed in seeds if seed in graph}
    queue = list(covered)
    while queue:
        current = queue.pop()
        for ref in graph.get(current, []):
            if ref in covered:
                continue
            covered.add(ref)
            queue.append(ref)
    return covered | {seed for seed in seeds if seed not in graph}


def _expand_compatibility_aliases(covered: Set[str], known_paths: Set[str]) -> Set[str]:
    """Mark compatibility wrappers as covered once their canonical targets are covered."""
    expanded = set(covered)
    changed = True
    while changed:
        changed = False
        for alias, targets in _COMPATIBILITY_SCRIPT_ALIASES.items():
            if alias in expanded or alias not in known_paths:
                continue
            if any(target not in known_paths for target in targets):
                continue
            if all(target in expanded for target in targets):
                expanded.add(alias)
                changed = True
    return expanded


def _collect_githook_entrypoint_script_refs(root: Path, known_paths: Set[str]) -> Set[str]:
    """Collect script refs from canonical Git hook entrypoints."""
    refs: Set[str] = set()
    for rel_path in _GITHOOK_ENTRYPOINTS:
        path = root / rel_path
        if not path.is_file():
            continue
        refs.update(_extract_script_refs_from_python(path, root=root, known_paths=known_paths))
    return refs


def _collect_script_inventory(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    *,
    load_governance_kernel_profile_fn=load_governance_kernel_profile,
) -> Dict[str, object]:
    """Collect script coverage inventory for checks/run wrappers."""
    all_script_paths = sorted(
        (
            path.relative_to(root).as_posix()
            for path in (root / _SCRIPTS_ROOT).rglob('*.py')
            if path.is_file()
        ),
        key=str.lower,
    )
    check_scripts = sorted(
        (path for path in all_script_paths if path.startswith('scripts/checks/check_')),
        key=str.lower,
    )
    run_scripts = sorted(
        (path for path in all_script_paths if path.startswith('scripts/run/run_')),
        key=str.lower,
    )
    known_paths = set(all_script_paths)
    referenced = set()
    for step in policy_inventory.get('steps', []):
        if not isinstance(step, dict):
            continue
        for script_path in _string_list(step.get('script_paths')):
            referenced.add(script_path)
    for hook in pre_commit_inventory.get('hooks', []):
        if not isinstance(hook, dict):
            continue
        token = _safe_string(hook.get('tool'))
        token = _normalize_script_token(token)
        if token.startswith('scripts/') and token.endswith('.py'):
            referenced.add(token)
    for recipe in justfile_inventory.get('recipes', []):
        if not isinstance(recipe, dict):
            continue
        commands = recipe.get('commands')
        if not isinstance(commands, list):
            continue
        for command_item in commands:
            if not isinstance(command_item, dict):
                continue
            token = _safe_string(command_item.get('tool'))
            token = _normalize_script_token(token)
            if token.startswith('scripts/') and token.endswith('.py'):
                referenced.add(token)
    referenced |= _collect_githook_entrypoint_script_refs(root, known_paths)
    script_graph = _build_script_reference_graph(root, all_script_paths)
    covered = _expand_script_references(referenced, script_graph)
    covered = _expand_compatibility_aliases(covered, known_paths)
    if 'scripts/run/run_universal_gate.py' in covered:
        covered |= _expand_script_references(
            _collect_governance_kernel_profile_script_paths(
                root,
                load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
            ),
            script_graph,
        )
        covered = _expand_compatibility_aliases(covered, known_paths)
    missing_checks = [path for path in check_scripts if path not in covered]
    missing_runs = [path for path in run_scripts if path not in covered]
    return {
        'check_script_count': len(check_scripts),
        'run_script_count': len(run_scripts),
        'direct_referenced_script_count': len(referenced),
        'covered_script_count': len(covered),
        'check_scripts': check_scripts,
        'run_scripts': run_scripts,
        'uncovered_check_scripts': missing_checks,
        'uncovered_run_scripts': missing_runs,
    }


def _collect_tool_stack_inventory(
    *,
    tool_stack_registry=TOOL_STACK_REGISTRY,
    launcher_kinds=TOOL_STACK_LAUNCHER_KINDS,
    runtime_surface_fn=tool_stack_runtime_surface,
) -> Dict[str, object]:
    """Collect canonical tool stack posture inventory."""
    tier_counts = {
        'primary': 0,
        'extended': 0,
        'exploratory': 0,
    }
    proof_lane_counts = {
        'default': 0,
        'scheduled': 0,
        'manual': 0,
    }
    areas = set()
    default_enabled_stacks = []
    launcher_counts = dict.fromkeys(launcher_kinds, 0)
    launchable_count = 0
    compose_launcher_count = 0
    delegated_launcher_count = 0
    multi_variant_count = 0
    profiled_launcher_count = 0
    curated_action_count = 0
    entries: List[Dict[str, object]] = []
    for item in tool_stack_registry:
        surface = runtime_surface_fn(item)
        areas.add(item.area)
        tier_counts[item.tier] = int(tier_counts.get(item.tier, 0)) + 1
        proof_lane_counts[item.proof_lane] = int(proof_lane_counts.get(item.proof_lane, 0)) + 1
        launcher_counts[surface.launcher] = int(launcher_counts.get(surface.launcher, 0)) + 1
        if item.default_enabled:
            default_enabled_stacks.append(item.name)
        if surface.unified_launcher:
            launchable_count += 1
        if surface.launcher == 'compose':
            compose_launcher_count += 1
        if surface.delegated_launcher:
            delegated_launcher_count += 1
        if surface.multi_variant:
            multi_variant_count += 1
        if surface.launcher_profiles:
            profiled_launcher_count += 1
        if any(not profile.passthrough_actions for profile in surface.launcher_profiles):
            curated_action_count += 1
        entries.append(
            {
                'name': item.name,
                'area': item.area,
                'tier': item.tier,
                'proof_lane': item.proof_lane,
                'default_enabled': bool(item.default_enabled),
                'launcher': surface.launcher,
                'launcher_targets': list(surface.launcher_targets),
                'unified_launcher': bool(surface.unified_launcher),
                'variant_names': list(surface.variant_names),
                'readme': item.readme,
                'compose': list(item.compose),
                'launcher_profile_count': len(surface.launcher_profiles),
                'launcher_profiles': [
                    {
                        'variant': profile.variant,
                        'target': profile.target,
                        'actions': list(profile.actions),
                        'action_aliases': [
                            '{0}={1}'.format(alias, action)
                            for alias, action in profile.action_aliases
                        ],
                        'default_args': list(profile.default_args),
                        'example_actions': list(profile.example_actions),
                        'passthrough_actions': bool(profile.passthrough_actions),
                        'forward_action': bool(profile.forward_action),
                    }
                    for profile in surface.launcher_profiles
                ],
            }
        )
    entries.sort(key=lambda row: (str(row['area']), str(row['name'])))
    default_enabled_stacks.sort()
    stack_count = len(entries)
    launcher_coverage_pct = (
        0.0 if stack_count == 0 else round((launchable_count / stack_count) * 100.0, 2)
    )
    return {
        'stack_count': stack_count,
        'area_count': len(areas),
        'default_enabled_count': len(default_enabled_stacks),
        'default_enabled_stacks': default_enabled_stacks,
        'launchable_count': launchable_count,
        'launcher_coverage_pct': launcher_coverage_pct,
        'compose_launcher_count': compose_launcher_count,
        'delegated_launcher_count': delegated_launcher_count,
        'multi_variant_count': multi_variant_count,
        'profiled_launcher_count': profiled_launcher_count,
        'curated_action_count': curated_action_count,
        'launcher_counts': launcher_counts,
        'tier_counts': tier_counts,
        'proof_lane_counts': proof_lane_counts,
        'stacks': entries,
    }

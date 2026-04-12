"""Quality inventory script-coverage collector.

Responsibility: Resolve direct and transitive coverage for tracked scripts surfaces.
Usage: Call collect_script_inventory from quality inventory/report orchestration.
Boundary: Static filesystem and AST analysis only; no script execution.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import Set

from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.ci_template_consistency_policy import (
    CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH,
)
from di_effect_tooling.repo.ci_template_consistency_policy import (
    CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH,
)
from di_effect_tooling.repo.governance_kernel.pivots import load_governance_kernel_profile
from di_effect_tooling.repo.quality_tool_inventory.common import module_token_to_script_path
from di_effect_tooling.repo.quality_tool_inventory.common import normalize_script_token
from di_effect_tooling.repo.quality_tool_inventory.common import safe_string
from di_effect_tooling.repo.quality_tool_inventory.common import string_list
from di_effect_tooling.repo.runbook_registry_inventory import load_runbook_cli_inventory
from di_effect_tooling.repo.runbook_registry_inventory import resolve_runbook_registry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_script_inventory',
]

# ============================================================================
# Types and Constants
# ============================================================================

GovernanceKernelProfileLoader = Callable[[Path], Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


def collect_script_inventory(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    *,
    load_governance_kernel_profile_fn: GovernanceKernelProfileLoader = load_governance_kernel_profile,
) -> Dict[str, object]:
    """Collect script coverage inventory for checks and run wrappers.

    Args:
        root (Path): Repository root.
        policy_inventory (Dict[str, object]): Policy inventory payload.
        pre_commit_inventory (Dict[str, object]): Pre-commit inventory payload.
        justfile_inventory (Dict[str, object]): justfile inventory payload.
        load_governance_kernel_profile_fn (GovernanceKernelProfileLoader):
            Governance-kernel loader override for tests.

    Returns:
        Dict[str, object]: Coverage summary for check/run scripts.
    """
    all_script_paths = _collect_all_script_paths(root)
    check_scripts = _collect_prefixed_script_paths(all_script_paths, 'scripts/checks/check_')
    run_scripts = _collect_prefixed_script_paths(all_script_paths, 'scripts/run/run_')
    known_paths = set(all_script_paths)
    referenced = _collect_direct_referenced_scripts(
        root,
        known_paths=known_paths,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
    )
    script_graph = _build_script_reference_graph(root, all_script_paths)
    covered = _resolve_covered_scripts(
        root,
        referenced=referenced,
        graph=script_graph,
        load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
    )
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


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_all_script_paths(root: Path) -> List[str]:
    """Collect tracked Python script paths under ``scripts/``.

    Args:
        root (Path): Repository root.

    Returns:
        List[str]: Sorted repo-relative Python script paths.
    """
    return sorted(
        (
            path.relative_to(root).as_posix()
            for path in (root / _SCRIPTS_ROOT).rglob('*.py')
            if path.is_file()
        ),
        key=str.lower,
    )


def _collect_prefixed_script_paths(paths: Iterable[str], prefix: str) -> List[str]:
    """Collect repo-relative script paths under one prefix.

    Args:
        paths (Iterable[str]): Candidate repo-relative script paths.
        prefix (str): Required repo-relative prefix.

    Returns:
        List[str]: Sorted script paths that start with the prefix.
    """
    return sorted((path for path in paths if path.startswith(prefix)), key=str.lower)


def _iter_governance_section_commands(section: object) -> Iterator[str]:
    """Yield normalized commands from one governance-kernel section.

    Args:
        section (object): Candidate governance-kernel section payload.

    Yields:
        str: Non-empty command strings declared under the section.
    """
    if not isinstance(section, dict):
        return
    for item in section.values():
        if not isinstance(item, dict):
            continue
        for command in string_list(item.get('commands')):
            stripped = safe_string(command)
            if stripped:
                yield stripped


def _iter_governance_commands(profile: Dict[str, object]) -> Iterator[str]:
    """Yield normalized commands from tracked governance-kernel sections.

    Args:
        profile (Dict[str, object]): Governance-kernel profile payload.

    Yields:
        str: Non-empty command strings declared under tracked sections.
    """
    for section_name in _GOVERNANCE_SECTIONS:
        yield from _iter_governance_section_commands(profile.get(section_name))


def _governance_command_script_refs(command: str) -> Set[str]:
    """Extract script refs from one governance-kernel command string.

    Args:
        command (str): Governance-kernel command string.

    Returns:
        Set[str]: Repo-relative script refs declared by the command.
    """
    refs = {
        path
        for path in _extract_script_string_refs(command, None)
        if path.startswith(_SCRIPT_PREFIXES)
    }
    if command.startswith('scripts/') and command.endswith('.py'):
        refs.add(command)
    return refs


def _collect_governance_kernel_profile_script_paths(
    root: Path,
    *,
    load_governance_kernel_profile_fn: GovernanceKernelProfileLoader = load_governance_kernel_profile,
) -> Set[str]:
    """Collect canonical proof-wrapper script paths from the governance kernel profile.

    Args:
        root (Path): Repository root.
        load_governance_kernel_profile_fn (GovernanceKernelProfileLoader):
            Governance-kernel loader override for tests.

    Returns:
        Set[str]: Repo-relative script paths referenced by governance-kernel commands.
    """
    try:
        profile = load_governance_kernel_profile_fn(root)
    except FileNotFoundError:
        return set()
    script_paths: Set[str] = set()
    for command in _iter_governance_commands(profile):
        script_paths.update(_governance_command_script_refs(command))
    return script_paths


def _path_allowed(path_token: str, known_paths: Optional[Set[str]]) -> bool:
    """Return whether one script path is allowed under the known set.

    Args:
        path_token (str): Candidate repo-relative script path.
        known_paths (Optional[Set[str]]): Optional allowlist of known script paths.

    Returns:
        bool: True when the path is allowed under the known set.
    """
    return known_paths is None or path_token in known_paths


def _extract_matched_module_refs(value: str, known_paths: Optional[Set[str]]) -> Set[str]:
    """Extract script refs from embedded ``scripts.*`` module literals.

    Args:
        value (str): Raw string value to scan.
        known_paths (Optional[Set[str]]): Optional allowlist of known script paths.

    Returns:
        Set[str]: Repo-relative script refs matched from module literals.
    """
    refs: Set[str] = set()
    for token in _SCRIPT_MODULE_LITERAL_RE.finditer(value):
        path_token = module_token_to_script_path(token.group(0))
        if path_token and _path_allowed(path_token, known_paths):
            refs.add(path_token)
    return refs


def _extract_matched_path_refs(value: str, known_paths: Optional[Set[str]]) -> Set[str]:
    """Extract script refs from embedded ``scripts/...`` path literals.

    Args:
        value (str): Raw string value to scan.
        known_paths (Optional[Set[str]]): Optional allowlist of known script paths.

    Returns:
        Set[str]: Repo-relative script refs matched from path literals.
    """
    refs: Set[str] = set()
    for token in _SCRIPT_PATH_LITERAL_RE.finditer(value):
        path_token = normalize_script_token(token.group(0))
        if path_token and _path_allowed(path_token, known_paths):
            refs.add(path_token)
    return refs


def _extract_script_string_refs(value: str, known_paths: Optional[Set[str]]) -> Set[str]:
    """Extract script path references from one string literal.

    Args:
        value (str): Raw string literal content.
        known_paths (Optional[Set[str]]): Optional allowlist of known script paths.

    Returns:
        Set[str]: Repo-relative script refs extracted from the string.
    """
    refs: Set[str] = set()
    stripped = safe_string(value).replace('\\', '/')
    if not stripped:
        return refs
    path_token = module_token_to_script_path(stripped)
    if path_token and _path_allowed(path_token, known_paths):
        refs.add(path_token)
    normalized_path = normalize_script_token(stripped)
    if normalized_path.startswith(_SCRIPT_PREFIXES) and _path_allowed(normalized_path, known_paths):
        refs.add(normalized_path)
    refs.update(_extract_matched_module_refs(stripped, known_paths))
    refs.update(_extract_matched_path_refs(stripped, known_paths))
    return refs


def _parse_python_tree(path: Path, *, root: Path) -> Optional[ast.Module]:
    """Parse one Python file into an AST.

    Args:
        path (Path): Python file path to parse.
        root (Path): Repository root used for filename normalization.

    Returns:
        Optional[ast.Module]: Parsed AST or ``None`` when parsing fails.
    """
    rel = path.relative_to(root).as_posix()
    source = read_text(path, encoding='utf-8')
    try:
        return ast.parse(source, filename=rel)
    except SyntaxError:
        return None


def _refs_from_import(node: ast.Import, known_paths: Set[str]) -> Set[str]:
    """Extract known script refs from one import node.

    Args:
        node (ast.Import): Import node to inspect.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Known repo-relative script refs declared by the import.
    """
    refs: Set[str] = set()
    for alias in node.names:
        path_token = module_token_to_script_path(alias.name)
        if path_token in known_paths:
            refs.add(path_token)
    return refs


def _refs_from_import_from(node: ast.ImportFrom, known_paths: Set[str]) -> Set[str]:
    """Extract known script refs from one import-from node.

    Args:
        node (ast.ImportFrom): Import-from node to inspect.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Known repo-relative script refs declared by the import.
    """
    refs: Set[str] = set()
    module = safe_string(node.module)
    if not module:
        return refs
    base_token = module_token_to_script_path(module)
    if base_token in known_paths:
        refs.add(base_token)
    if not module.startswith('scripts.'):
        return refs
    for alias in node.names:
        if alias.name == '*':
            continue
        joined = module_token_to_script_path('{0}.{1}'.format(module, alias.name))
        if joined in known_paths:
            refs.add(joined)
    return refs


def _refs_from_ast_node(node: ast.AST, known_paths: Set[str]) -> Set[str]:
    """Extract known script refs from one AST node.

    Args:
        node (ast.AST): AST node to inspect.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Known repo-relative script refs extracted from the node.
    """
    if isinstance(node, ast.Import):
        return _refs_from_import(node, known_paths)
    if isinstance(node, ast.ImportFrom):
        return _refs_from_import_from(node, known_paths)
    string_value = _string_literal_value(node)
    if string_value is not None:
        return _extract_script_string_refs(string_value, known_paths)
    return set()


def _string_literal_value(node: ast.AST) -> Optional[str]:
    """Return one string literal value across old and new AST node shapes.

    Args:
        node (ast.AST): AST node to inspect.

    Returns:
        Optional[str]: String literal content when the node encodes a string.
    """
    value = getattr(node, 'value', None)
    if isinstance(value, str):
        return value
    legacy_value = getattr(node, '__dict__', {}).get('s')
    if isinstance(legacy_value, str):
        return legacy_value
    return None


def _extract_script_refs_from_python(
    path: Path,
    *,
    root: Path,
    known_paths: Set[str],
) -> List[str]:
    """Extract referenced script modules and paths from one Python file.

    Args:
        path (Path): Python file path to inspect.
        root (Path): Repository root.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        List[str]: Sorted known script refs extracted from the file.
    """
    tree = _parse_python_tree(path, root=root)
    if tree is None:
        return []
    rel = path.relative_to(root).as_posix()
    refs: Set[str] = set()
    for node in ast.walk(tree):
        refs.update(_refs_from_ast_node(node, known_paths))
    refs.discard(rel)
    return sorted(refs)


def _build_script_reference_graph(root: Path, script_paths: Iterable[str]) -> GraphKernel:
    """Build one GraphKernel projection for script-to-script references.

    Args:
        root (Path): Repository root.
        script_paths (Iterable[str]): Repo-relative script paths to inspect.

    Returns:
        GraphKernel: Static script-reference kernel across tracked scripts.
    """
    known_paths = tuple(sorted(set(script_paths)))
    known_path_set = set(known_paths)
<<<<<<< HEAD
    nodes = (
        GraphNode(rel, kind=_SCRIPT_REFERENCE_NODE_KIND)
        for rel in known_paths
    )
||||||| cdf0a5b61
    known_paths = set(script_paths)
    graph: Dict[str, List[str]] = {}
    for rel in sorted(known_paths):
=======
    nodes = (GraphNode(rel, kind=_SCRIPT_REFERENCE_NODE_KIND) for rel in known_paths)
>>>>>>> dev
    edges = []
    for rel in known_paths:
        path = root / rel
        if not path.is_file():
            continue
        for ref in _extract_script_refs_from_python(path, root=root, known_paths=known_path_set):
            edges.append(
                GraphEdge(
                    source=rel,
                    relation_type=_SCRIPT_REFERENCE_RELATION,
                    target=ref,
                )
            )
    return GraphKernel().with_nodes(nodes).with_edges(edges)


def _expand_script_references(seeds: Set[str], graph: GraphKernel) -> Set[str]:
    """Expand direct script references through the static script-reference kernel.

    Args:
        seeds (Set[str]): Directly referenced repo-relative script paths.
        graph (GraphKernel): Static script-reference kernel.

    Returns:
        Set[str]: Covered repo-relative script paths after transitive expansion.
    """
    graph_node_ids = set(graph.node_ids())
    covered = {seed for seed in seeds if seed in graph_node_ids}
    if covered:
        covered.update(
            graph.reachable(
                tuple(sorted(covered)),
                relation_types=(_SCRIPT_REFERENCE_RELATION,),
            )
        )
    covered.update(seed for seed in seeds if seed not in graph_node_ids)
    return covered


def _collect_githook_entrypoint_script_refs(root: Path, known_paths: Set[str]) -> Set[str]:
    """Collect script refs from canonical Git hook entrypoints.

    Args:
        root (Path): Repository root.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Repo-relative script refs extracted from Git hook entrypoints.
    """
    refs: Set[str] = set()
    for rel_path in _GITHOOK_ENTRYPOINTS:
        path = root / rel_path
        if not path.is_file():
            continue
        refs.update(_extract_script_refs_from_python(path, root=root, known_paths=known_paths))
    githooks_dir = root / '.githooks'
    if githooks_dir.is_dir():
        for path in sorted(githooks_dir.glob('*.py')):
            if not path.is_file():
                continue
            refs.update(_extract_script_refs_from_python(path, root=root, known_paths=known_paths))
    return refs


def _collect_ci_template_script_refs(root: Path, known_paths: Set[str]) -> Set[str]:
    """Collect script refs from tracked CI template sources.

    Args:
        root (Path): Repository root.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Repo-relative script refs extracted from tracked CI template text.
    """
    refs: Set[str] = set()
    for rel_path in _CI_TEMPLATE_PATHS:
        path = root / rel_path
        if not path.is_file():
            continue
        try:
            text = read_text(path, encoding='utf-8')
        except OSError:
            continue
        refs.update(_extract_script_string_refs(text, known_paths))
    return refs


def _collect_runbook_cli_script_refs(root: Path, known_paths: Set[str]) -> Set[str]:
    """Collect script refs from the tracked runbook CLI inventory block.

    Args:
        root (Path): Repository root.
        known_paths (Set[str]): Known repo-relative script paths.

    Returns:
        Set[str]: Repo-relative script refs extracted from runbook CLI commands.
    """
    runbook = resolve_runbook_registry(root)
    refs: Set[str] = set()
    for row in load_runbook_cli_inventory(runbook):
        refs.update(_extract_script_string_refs(safe_string(row.get('command')), known_paths))
    return refs


def _collect_policy_script_refs(policy_inventory: Dict[str, object]) -> Set[str]:
    """Collect directly referenced scripts from policy inventory rows.

    Args:
        policy_inventory (Dict[str, object]): Policy inventory payload.

    Returns:
        Set[str]: Repo-relative script refs declared by policy inventory rows.
    """
    referenced: Set[str] = set()
    for step in _object_list(policy_inventory.get('steps')):
        if not isinstance(step, dict):
            continue
        for script_path in string_list(step.get('script_paths')):
            referenced.add(script_path)
    return referenced


def _collect_pre_commit_script_refs(pre_commit_inventory: Dict[str, object]) -> Set[str]:
    """Collect directly referenced scripts from pre-commit inventory rows.

    Args:
        pre_commit_inventory (Dict[str, object]): Pre-commit inventory payload.

    Returns:
        Set[str]: Repo-relative script refs declared by pre-commit rows.
    """
    referenced: Set[str] = set()
    for hook in _object_list(pre_commit_inventory.get('hooks')):
        if not isinstance(hook, dict):
            continue
        token = normalize_script_token(safe_string(hook.get('tool')))
        if token.startswith('scripts/') and token.endswith('.py'):
            referenced.add(token)
    return referenced


def _collect_justfile_script_refs(justfile_inventory: Dict[str, object]) -> Set[str]:
    """Collect directly referenced scripts from justfile inventory rows.

    Args:
        justfile_inventory (Dict[str, object]): justfile inventory payload.

    Returns:
        Set[str]: Repo-relative script refs declared by justfile rows.
    """
    referenced: Set[str] = set()
    for recipe in _object_list(justfile_inventory.get('recipes')):
        if not isinstance(recipe, dict):
            continue
        commands = recipe.get('commands')
        if not isinstance(commands, list):
            continue
        for command_item in commands:
            if not isinstance(command_item, dict):
                continue
            token = normalize_script_token(safe_string(command_item.get('tool')))
            if token.startswith('scripts/') and token.endswith('.py'):
                referenced.add(token)
    return referenced


def _object_list(value: object) -> List[object]:
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def _collect_direct_referenced_scripts(
    root: Path,
    *,
    known_paths: Set[str],
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
) -> Set[str]:
    """Collect directly referenced scripts across orchestration surfaces.

    Args:
        root (Path): Repository root.
        known_paths (Set[str]): Known repo-relative script paths.
        policy_inventory (Dict[str, object]): Policy inventory payload.
        pre_commit_inventory (Dict[str, object]): Pre-commit inventory payload.
        justfile_inventory (Dict[str, object]): justfile inventory payload.

    Returns:
        Set[str]: Repo-relative scripts directly referenced across orchestration surfaces.
    """
    referenced = _collect_policy_script_refs(policy_inventory)
    referenced.update(_collect_pre_commit_script_refs(pre_commit_inventory))
    referenced.update(_collect_justfile_script_refs(justfile_inventory))
    referenced.update(_collect_githook_entrypoint_script_refs(root, known_paths))
    referenced.update(_collect_ci_template_script_refs(root, known_paths))
    referenced.update(_collect_runbook_cli_script_refs(root, known_paths))
    return referenced


def _resolve_covered_scripts(
    root: Path,
    *,
    referenced: Set[str],
    graph: GraphKernel,
    load_governance_kernel_profile_fn: GovernanceKernelProfileLoader,
) -> Set[str]:
    """Resolve covered scripts from direct references and transitive expansion.

    Args:
        root (Path): Repository root.
        referenced (Set[str]): Directly referenced repo-relative script paths.
        graph (GraphKernel): Static script-reference kernel.
        load_governance_kernel_profile_fn (GovernanceKernelProfileLoader):
            Governance-kernel loader override for tests.

    Returns:
        Set[str]: Repo-relative covered script paths after transitive expansion.
    """
    covered = _expand_script_references(referenced, graph)
    if 'scripts/run/run_universal_gate.py' not in covered:
        return covered
    governance_paths = _collect_governance_kernel_profile_script_paths(
        root,
        load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
    )
    covered.update(_expand_script_references(governance_paths, graph))
    return covered


_GITHOOK_ENTRYPOINTS = (
    Path('.githooks/commit-msg'),
    Path('.githooks/post-merge'),
    Path('.githooks/post-rewrite'),
    Path('.githooks/pre-commit'),
    Path('.githooks/pre-push'),
)
_SCRIPTS_ROOT = Path('scripts')
_SCRIPT_MODULE_LITERAL_RE = re.compile(r'\bscripts\.(?:checks|run)\.[A-Za-z0-9_\.]+\b')
_SCRIPT_PATH_LITERAL_RE = re.compile(r'\bscripts/(?:checks|run)/[A-Za-z0-9_\-/]+\.py\b')
_CI_TEMPLATE_PATHS = (
    Path(str(CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH)),
    Path(str(CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH)),
)
_SCRIPT_REFERENCE_NODE_KIND = 'script'
_SCRIPT_REFERENCE_RELATION = 'references'
_SCRIPT_PREFIXES = ('scripts/checks/', 'scripts/run/')
_GOVERNANCE_SECTIONS = ('proof_sets', 'projection_sets', 'construction_sets')

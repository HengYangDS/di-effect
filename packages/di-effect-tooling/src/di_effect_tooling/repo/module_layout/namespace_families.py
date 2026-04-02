"""Module-layout namespace family helpers.

Responsibility: detect multi-file concept families that should own subpackage namespaces.
Usage: import from module-layout checks that need target expansion or namespace-family findings.
Boundary: pure filesystem/name analysis over resolved paths and loaded policy payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.module_layout.targets import resolve_module_layout_context

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_module_layout_namespace_family_results',
    'expand_module_layout_namespace_family_targets',
]

# ============================================================================
# Types and Constants
# ============================================================================

MIN_PREFIX_TOKENS_DEFAULT = 2
MIN_NAMESPACE_FAMILY_MEMBERS = 2
DEFAULT_NAMESPACE_FAMILY_SIZE = 4

# ============================================================================
# Public API
# ============================================================================


def expand_module_layout_namespace_family_targets(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
) -> List[Path]:
    """Expand targeted paths to the full touched namespace families.

    Args:
        root (Path): Repository root.
        paths (Sequence[Path]): Targeted candidate paths.
        policy (dict): Loaded module-layout policy.

    Returns:
        List[Path]: Stable targeted path list with touched namespace families expanded.
    """
    config = _namespace_family_config(policy)
    if config is None or not paths:
        return _sorted_paths(paths)
    expanded: Set[Path] = {path.resolve() for path in paths}
    touched = set(expanded)
    for _prefix, members in _candidate_namespace_families(root, paths, policy, config):
        if touched.intersection(members):
            expanded.update(members)
    return _sorted_paths(expanded)


def collect_module_layout_namespace_family_results(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
    *,
    targeted: bool,
) -> Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]:
    """Return namespace-family module-layout findings for one path scope.

    Args:
        root (Path): Repository root.
        paths (Sequence[Path]): Effective target paths.
        policy (dict): Loaded module-layout policy.
        targeted (bool): Whether the current scan is targeted rather than full.

    Returns:
        Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]: Error and warning
        findings in module-layout report shape.
    """
    config = _namespace_family_config(policy)
    if config is None or not paths:
        return [], []
    if _targeted_only(config) and not targeted:
        return [], []
    inspected = {path.resolve() for path in paths}
    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []
    seen: Set[Tuple[str, str, Tuple[str, ...]]] = set()
    for prefix, members in _candidate_namespace_families(root, paths, policy, config):
        if targeted and not inspected.intersection(members):
            continue
        member_tokens = tuple(path.relative_to(root).as_posix() for path in _sorted_paths(members))
        key = (
            _family_anchor_path(prefix, members).parent.relative_to(root).as_posix(),
            prefix,
            member_tokens,
        )
        if key in seen:
            continue
        seen.add(key)
        finding = (
            _family_anchor_path(prefix, members),
            [_namespace_family_message(prefix, members, root=root)],
        )
        if _result_level(config) == 'warning':
            warnings.append(finding)
        else:
            offenders.append(finding)
    return offenders, warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _namespace_family_config(policy: dict) -> Optional[dict]:
    """Return normalized namespace-family policy config when enabled."""
    raw = policy.get('namespace_families')
    if not isinstance(raw, dict):
        return None
    enabled = raw.get('enabled', True)
    if isinstance(enabled, bool) and not enabled:
        return None
    return raw


def _family_contexts(config: dict) -> Tuple[str, ...]:
    """Return normalized governed contexts for namespace-family checks."""
    raw = config.get('contexts')
    if not isinstance(raw, list):
        return ('library',)
    contexts = []
    for item in raw:
        if isinstance(item, str):
            token = item.strip()
            if token and token not in contexts:
                contexts.append(token)
    return tuple(contexts) or ('library',)


def _min_prefix_tokens(config: dict) -> int:
    """Return the minimum shared-token count required for one namespace family."""
    raw = config.get('min_prefix_tokens')
    return raw if isinstance(raw, int) and raw >= 1 else MIN_PREFIX_TOKENS_DEFAULT


def _min_family_size(config: dict) -> int:
    """Return the minimum family size required for one finding."""
    raw = config.get('min_family_size')
    if isinstance(raw, int) and raw >= MIN_NAMESPACE_FAMILY_MEMBERS:
        return raw
    return DEFAULT_NAMESPACE_FAMILY_SIZE


def _result_level(config: dict) -> str:
    """Return the configured result level."""
    raw = config.get('level')
    if isinstance(raw, str) and raw.strip().lower() == 'warning':
        return 'warning'
    return 'error'


def _targeted_only(config: dict) -> bool:
    """Return whether namespace-family findings are limited to targeted scans."""
    raw = config.get('targeted_only')
    if isinstance(raw, bool):
        return raw
    return True


def _candidate_namespace_families(
    root: Path,
    seed_paths: Sequence[Path],
    policy: dict,
    config: dict,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    """Return namespace families for the directories touched by the current scan."""
    contexts = _family_contexts(config)
    min_prefix_tokens = _min_prefix_tokens(config)
    min_family_size = _min_family_size(config)
    families: List[Tuple[str, Tuple[Path, ...]]] = []
    seen_directories: Set[Path] = set()
    for seed in seed_paths:
        directory = seed.resolve().parent
        if directory in seen_directories:
            continue
        seen_directories.add(directory)
        sibling_paths = _governed_directory_python_files(
            root,
            directory,
            policy,
            contexts=contexts,
        )
        families.extend(
            _directory_namespace_families(
                sibling_paths,
                min_prefix_tokens=min_prefix_tokens,
                min_family_size=min_family_size,
            )
        )
    return families


def _governed_directory_python_files(
    root: Path,
    directory: Path,
    policy: dict,
    *,
    contexts: Tuple[str, ...],
) -> List[Path]:
    """Return governed sibling Python files for one directory."""
    resolved: List[Path] = []
    for path in directory.glob('*.py'):
        candidate = path.resolve()
        if candidate.name == '__init__.py':
            continue
        context = resolve_module_layout_context(root, candidate, policy)
        if context in contexts:
            resolved.append(candidate)
    return _sorted_paths(resolved)


def _directory_namespace_families(
    paths: Sequence[Path],
    *,
    min_prefix_tokens: int,
    min_family_size: int,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    """Return stable namespace families detected among sibling module paths."""
    qualifying = _qualifying_namespace_families(
        paths,
        min_prefix_tokens=min_prefix_tokens,
        min_family_size=min_family_size,
    )
    retained = []
    for prefix, members in qualifying.items():
        if not _redundant_namespace_family(prefix, members, qualifying):
            retained.append((prefix, members))
    return sorted(retained, key=lambda item: (item[0], _path_tokens(item[1])))


def _qualifying_namespace_families(
    paths: Sequence[Path],
    *,
    min_prefix_tokens: int,
    min_family_size: int,
) -> Dict[str, Tuple[Path, ...]]:
    """Return namespace families that meet the configured size threshold."""
    stem_to_path = {path.stem: path for path in paths}
    prefix_members: Dict[str, Set[Path]] = {}
    for path in paths:
        parts = path.stem.split('_')
        for width in range(min_prefix_tokens, len(parts)):
            prefix = '_'.join(parts[:width])
            members = prefix_members.setdefault(prefix, set())
            members.add(path)
    qualifying: Dict[str, Tuple[Path, ...]] = {}
    for prefix, members in prefix_members.items():
        family_members = _family_members(prefix, members, stem_to_path)
        if len(family_members) >= min_family_size:
            qualifying[prefix] = tuple(_sorted_paths(family_members))
    return qualifying


def _family_members(
    prefix: str,
    members: Set[Path],
    stem_to_path: Dict[str, Path],
) -> Set[Path]:
    """Return family members including an exact base module when present."""
    family_members = set(members)
    base_path = stem_to_path.get(prefix)
    if base_path is not None:
        family_members.add(base_path)
    return family_members


def _redundant_namespace_family(
    prefix: str,
    members: Tuple[Path, ...],
    qualifying: Dict[str, Tuple[Path, ...]],
) -> bool:
    """Return whether a shorter prefix is fully shadowed by one longer family."""
    for other_prefix, other_members in qualifying.items():
        if other_prefix == prefix:
            continue
        if other_prefix.startswith(prefix + '_') and other_members == members:
            return True
    return False


def _family_anchor_path(prefix: str, members: Sequence[Path]) -> Path:
    """Return the representative path for one namespace family finding."""
    for path in members:
        if path.stem == prefix:
            return path
    return _sorted_paths(members)[0]


def _namespace_family_message(prefix: str, members: Sequence[Path], *, root: Path) -> str:
    """Render one namespace-family violation message."""
    names = ', '.join(path.stem for path in _sorted_paths(members))
    anchor = _family_anchor_path(prefix, members).parent.relative_to(root).as_posix()
    return (
        'Concept "{0}" spans {1} sibling modules in {2} ({3}); multi-file concepts must own '
        'subpackage namespace "{0}/" with boundary-only "__init__.py" and concrete '
        'responsibility modules instead of prefix-family siblings'.format(
            prefix,
            len(tuple(members)),
            anchor,
            names,
        )
    )


def _sorted_paths(paths: Sequence[Path]) -> List[Path]:
    """Return paths sorted by repo-stable POSIX token."""
    unique = {path.resolve() for path in paths}
    return sorted(unique, key=lambda path: path.as_posix())


def _path_tokens(paths: Sequence[Path]) -> Tuple[str, ...]:
    """Return sorted POSIX path tokens for stable comparisons."""
    return tuple(path.as_posix() for path in _sorted_paths(paths))

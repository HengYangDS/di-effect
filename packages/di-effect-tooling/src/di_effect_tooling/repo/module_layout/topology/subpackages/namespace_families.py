"""Module-layout semantic-subpackage namespace-family helpers.

Responsibility: Detect sibling module families that should converge into semantic subpackages.
Usage: Import from semantic-subpackage control helpers only.
Boundary: Pure filesystem and naming analysis plus finding rendering over resolved paths and policy.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _family_contexts
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _min_family_size
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _min_family_size_for_directory,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _min_prefix_tokens
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _result_level
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    _governed_directory_python_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import _path_tokens

# ============================================================================
# Public API
# ============================================================================


def append_namespace_family_findings(
    offenders: List[Tuple[Path, List[str]]],
    warnings: List[Tuple[Path, List[str]]],
    *,
    root: Path,
    paths: Sequence[Path],
    policy: dict,
    config: dict,
    targeted: bool,
) -> None:
    """Append namespace-family findings to the result buffers."""
    inspected = {path.resolve() for path in paths}
    seen: Set[Tuple[str, str, Tuple[str, ...]]] = set()
    for prefix, members in candidate_namespace_families(root, paths, policy, config):
        if targeted and not inspected.intersection(members):
            continue
        key = (
            family_anchor_path(prefix, members).parent.relative_to(root).as_posix(),
            prefix,
            tuple(path.relative_to(root).as_posix() for path in stable_paths(members)),
        )
        if key in seen:
            continue
        seen.add(key)
        finding = (
            family_anchor_path(prefix, members),
            [namespace_family_message(prefix, members, root=root)],
        )
        if _result_level(config) == 'warning':
            warnings.append(finding)
        else:
            offenders.append(finding)


def candidate_namespace_families(
    root: Path,
    seed_paths: Sequence[Path],
    policy: dict,
    config: dict,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    """Return namespace families for the directories touched by the current scan."""
    contexts = _family_contexts(config)
    prefix_tokens = _min_prefix_tokens(config)
    family_size = _min_family_size(config)
    families: List[Tuple[str, Tuple[Path, ...]]] = []
    seen_directories: Set[Path] = set()
    for seed in seed_paths:
        directory = seed.resolve().parent
        if directory in seen_directories:
            continue
        seen_directories.add(directory)
        rel_directory = directory.relative_to(root).as_posix()
        sibling_paths = _governed_directory_python_files(
            root,
            directory,
            policy,
            contexts=contexts,
        )
        families.extend(
            _directory_namespace_families(
                sibling_paths,
                min_prefix_tokens_value=prefix_tokens,
                min_family_size_value=_min_family_size_for_directory(
                    config,
                    rel_directory=rel_directory,
                )
                if rel_directory
                else family_size,
            )
        )
    return families


def family_anchor_path(prefix: str, members: Sequence[Path]) -> Path:
    """Return the representative path for one namespace-family finding."""
    for path in members:
        if path.stem == prefix:
            return path
    return stable_paths(members)[0]


def namespace_family_message(prefix: str, members: Sequence[Path], *, root: Path) -> str:
    """Render one namespace-family violation message."""
    names = ', '.join(path.stem for path in stable_paths(members))
    anchor = family_anchor_path(prefix, members).parent.relative_to(root).as_posix()
    target_layout = ', '.join(namespace_family_target_layout(prefix, members))
    return (
        f'Concept "{prefix}" spans {len(tuple(members))} sibling modules in {anchor} ({names}); multi-file concepts must own '
        f'subpackage namespace "{prefix}/" with boundary-only "__init__.py" and concrete '
        'responsibility modules instead of prefix-family siblings; target layout: '
        f'{target_layout}'
    )


def namespace_family_target_layout(prefix: str, members: Sequence[Path]) -> Tuple[str, ...]:
    """Return deterministic target module paths for one namespace family."""
    layout: List[str] = []
    for path in stable_paths(members):
        target_name = _namespace_family_target_name(prefix, path.stem)
        layout.append(f'{prefix}/{target_name}.py')
    return tuple(layout)


# ============================================================================
# Private Helpers
# ============================================================================


def _directory_namespace_families(
    paths: Sequence[Path],
    *,
    min_prefix_tokens_value: int,
    min_family_size_value: int,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    qualifying = _qualifying_namespace_families(
        paths,
        min_prefix_tokens_value=min_prefix_tokens_value,
        min_family_size_value=min_family_size_value,
    )
    retained = []
    for prefix, members in qualifying.items():
        if not _redundant_namespace_family(prefix, members, qualifying):
            retained.append((prefix, members))
    return sorted(retained, key=lambda item: (item[0], _path_tokens(item[1])))


def _namespace_family_target_name(prefix: str, stem: str) -> str:
    if stem == prefix:
        return 'core'
    prefix_token = prefix + '_'
    if stem.startswith(prefix_token):
        return stem[len(prefix_token) :]
    return stem


def _qualifying_namespace_families(
    paths: Sequence[Path],
    *,
    min_prefix_tokens_value: int,
    min_family_size_value: int,
) -> Dict[str, Tuple[Path, ...]]:
    stem_to_path = {path.stem: path for path in paths}
    prefix_members: Dict[str, Set[Path]] = {}
    for path in paths:
        parts = path.stem.split('_')
        for width in range(min_prefix_tokens_value, len(parts)):
            prefix = '_'.join(parts[:width])
            members = prefix_members.setdefault(prefix, set())
            members.add(path)
    qualifying: Dict[str, Tuple[Path, ...]] = {}
    for prefix, members in prefix_members.items():
        family_members = _family_members(prefix, members, stem_to_path)
        if len(family_members) >= min_family_size_value:
            qualifying[prefix] = tuple(stable_paths(family_members))
    return qualifying


def _family_members(
    prefix: str,
    members: Set[Path],
    stem_to_path: Dict[str, Path],
) -> Set[Path]:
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
    for other_prefix, other_members in qualifying.items():
        if other_prefix == prefix:
            continue
        if other_prefix.startswith(prefix + '_') and other_members == members:
            return True
    return False

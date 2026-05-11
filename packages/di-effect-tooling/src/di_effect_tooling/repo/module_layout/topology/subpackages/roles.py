"""Module-layout semantic-role topology helpers.

Responsibility: detect repeated filename role suffixes that should become directory structure.
Usage: import from semantic-subpackage control helpers only.
Boundary: pure filesystem and naming analysis plus finding rendering over resolved paths and policy.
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
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _role_suffix_config
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _role_suffix_contexts
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _role_suffix_level
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _role_suffix_min_role_count_for_directory,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _role_suffix_min_stem_tokens,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _role_suffix_public_only,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _role_suffix_targeted_only,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _role_suffix_tokens
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _targeted_only
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    _governed_directory_python_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import _path_tokens

# ============================================================================
# Public API
# ============================================================================


def append_role_suffix_findings(
    offenders: List[Tuple[Path, List[str]]],
    warnings: List[Tuple[Path, List[str]]],
    *,
    root: Path,
    paths: Sequence[Path],
    policy: dict,
    config: dict,
    targeted: bool,
) -> None:
    """Append semantic-role suffix findings to the result buffers."""
    role_config = _role_suffix_config(config)
    if role_config is None:
        return
    if _role_suffix_targeted_only(role_config, default=_targeted_only(config)) and not targeted:
        return
    inspected = {path.resolve() for path in paths}
    seen: Set[Tuple[str, str, Tuple[str, ...]]] = set()
    for role, members in candidate_role_suffix_families(root, paths, policy, config):
        if targeted and not inspected.intersection(members):
            continue
        anchor = role_suffix_anchor_path(members)
        key = (
            anchor.parent.relative_to(root).as_posix(),
            role,
            tuple(path.relative_to(root).as_posix() for path in stable_paths(members)),
        )
        if key in seen:
            continue
        seen.add(key)
        finding = (
            anchor,
            [role_suffix_message(role, members, root=root)],
        )
        if _role_suffix_level(role_config) == 'warning':
            warnings.append(finding)
        else:
            offenders.append(finding)


def candidate_role_suffix_families(
    root: Path,
    seed_paths: Sequence[Path],
    policy: dict,
    config: dict,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    """Return repeated semantic-role suffix families for touched directories."""
    role_config = _role_suffix_config(config)
    if role_config is None:
        return []
    contexts = _role_suffix_contexts(role_config, default=('library',))
    role_tokens = set(_role_suffix_tokens(role_config))
    min_stem_tokens = _role_suffix_min_stem_tokens(role_config)
    public_only = _role_suffix_public_only(role_config)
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
            public_only=public_only,
        )
        families.extend(
            _directory_role_suffix_families(
                sibling_paths,
                role_tokens=role_tokens,
                min_stem_tokens=min_stem_tokens,
                min_role_count=_role_suffix_min_role_count_for_directory(
                    role_config,
                    rel_directory=rel_directory,
                ),
            )
        )
    return sorted(families, key=lambda item: (item[0], _path_tokens(item[1])))


def role_suffix_anchor_path(members: Sequence[Path]) -> Path:
    """Return the representative path for one semantic-role suffix finding."""
    return stable_paths(members)[0]


def role_suffix_message(role: str, members: Sequence[Path], *, root: Path) -> str:
    """Render one repeated semantic-role suffix violation message."""
    names = ', '.join(path.stem for path in stable_paths(members))
    anchor = role_suffix_anchor_path(members).parent.relative_to(root).as_posix()
    return (
        f'Role suffix "{role}" repeats across {len(tuple(members))} sibling modules in {anchor} '
        f'({names}); repeated roles are directory structure, not filename decoration; move the '
        f'role into semantic subdirectories such as "<concept>/{role}.py" or "{role}/<concept>.py"'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _directory_role_suffix_families(
    paths: Sequence[Path],
    *,
    role_tokens: Set[str],
    min_stem_tokens: int,
    min_role_count: int,
) -> List[Tuple[str, Tuple[Path, ...]]]:
    role_members: Dict[str, Set[Path]] = {}
    for path in paths:
        parts = path.stem.split('_')
        if len(parts) < min_stem_tokens:
            continue
        role = parts[-1]
        if role not in role_tokens:
            continue
        role_members.setdefault(role, set()).add(path)
    families = []
    for role, members in role_members.items():
        if len(members) >= min_role_count:
            families.append((role, tuple(stable_paths(members))))
    return families

"""Module-layout semantic-subpackage control helpers.

Responsibility: Expand targeted files and collect semantic-subpackage topology findings.
Usage: Import from module-layout checks and normalization helpers.
Boundary: Control only; policy parsing and concept analysis stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.repo.module_layout.topology.subpackages.flat_directories import (
    append_flat_directory_findings,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.namespace_families import (
    append_namespace_family_findings,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.namespace_families import (
    candidate_namespace_families,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _subpackage_config
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _targeted_only
from di_effect_tooling.repo.module_layout.topology.subpackages.roles import (
    append_role_suffix_findings,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.roles import (
    candidate_role_suffix_families,
)

# ============================================================================
# Public API
# ============================================================================


def expand_module_layout_subpackage_targets(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
) -> List[Path]:
    """Expand targeted paths to the full touched semantic-subpackage candidates."""
    config = _subpackage_config(policy)
    if config is None or not paths:
        return stable_paths(paths)
    expanded: Set[Path] = {path.resolve() for path in paths}
    touched = set(expanded)
    for _prefix, members in candidate_namespace_families(root, paths, policy, config):
        if touched.intersection(members):
            expanded.update(members)
    for _role, members in candidate_role_suffix_families(root, paths, policy, config):
        if touched.intersection(members):
            expanded.update(members)
    return stable_paths(expanded)


def collect_module_layout_subpackage_results(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
    *,
    targeted: bool,
) -> Tuple[List[Tuple[Path, List[str]]], List[Tuple[Path, List[str]]]]:
    """Return semantic-subpackage module-layout findings for one path scope."""
    config = _subpackage_config(policy)
    if config is None or not paths:
        return [], []
    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []
    if not (_targeted_only(config) and not targeted):
        append_namespace_family_findings(
            offenders,
            warnings,
            root=root,
            paths=paths,
            policy=policy,
            config=config,
            targeted=targeted,
        )
    append_flat_directory_findings(
        offenders,
        warnings,
        root=root,
        paths=paths,
        policy=policy,
        config=config,
        targeted=targeted,
    )
    append_role_suffix_findings(
        offenders,
        warnings,
        root=root,
        paths=paths,
        policy=policy,
        config=config,
        targeted=targeted,
    )
    return offenders, warnings

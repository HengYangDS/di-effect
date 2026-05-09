"""Module-layout semantic-subpackage flat-directory helpers.

Responsibility: detect flat governed module directories that should compress into semantic
subpackages.
Usage: import from semantic-subpackage control helpers only.
Boundary: pure filesystem analysis and finding rendering over resolved paths and policy.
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
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _flat_directory_config
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _flat_directory_contexts,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _flat_directory_is_closed_directory,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _flat_directory_level
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _flat_directory_min_module_count_for_directory,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _flat_directory_public_only,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import (
    _flat_directory_targeted_only,
)
from di_effect_tooling.repo.module_layout.topology.subpackages.policy import _targeted_only
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    _governed_directory_python_files,
)

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME_PREVIEW_LIMIT = 8

# ============================================================================
# Public API
# ============================================================================


def append_flat_directory_findings(
    offenders: List[Tuple[Path, List[str]]],
    warnings: List[Tuple[Path, List[str]]],
    *,
    root: Path,
    paths: Sequence[Path],
    policy: dict,
    config: dict,
    targeted: bool,
) -> None:
    """Append flat-directory findings to the result buffers."""
    directory_config = _flat_directory_config(config)
    if directory_config is None:
        return
    if (
        _flat_directory_targeted_only(directory_config, default=_targeted_only(config))
        and not targeted
    ):
        return
    public_only = _flat_directory_public_only(directory_config)
    for directory, members, boundary_only in candidate_flat_directories(
        root,
        paths,
        policy,
        directory_config,
    ):
        finding = (
            directory,
            [
                flat_directory_message(
                    directory,
                    members,
                    root=root,
                    public_only=public_only,
                    boundary_only=boundary_only,
                )
            ],
        )
        if _flat_directory_level(directory_config) == 'warning':
            warnings.append(finding)
        else:
            offenders.append(finding)


def candidate_flat_directories(
    root: Path,
    seed_paths: Sequence[Path],
    policy: dict,
    config: dict,
) -> List[Tuple[Path, Tuple[Path, ...], bool]]:
    """Return directories whose flat sibling-module surface exceeds the configured limit."""
    contexts = _flat_directory_contexts(config, default=('library',))
    public_only = _flat_directory_public_only(config)
    directories: List[Tuple[Path, Tuple[Path, ...], bool]] = []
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
            public_only=public_only,
        )
        rel_directory = directory.relative_to(root).as_posix()
        min_module_count = _flat_directory_min_module_count_for_directory(
            config,
            rel_directory=rel_directory,
        )
        boundary_only = _flat_directory_is_closed_directory(config, rel_directory=rel_directory)
        if not boundary_only and len(sibling_paths) < min_module_count:
            continue
        if boundary_only and not sibling_paths:
            continue
        directories.append((directory, tuple(sibling_paths), boundary_only))
    return sorted(directories, key=lambda item: item[0].as_posix())


def flat_directory_message(
    directory: Path,
    members: Sequence[Path],
    *,
    root: Path,
    public_only: bool,
    boundary_only: bool = False,
) -> str:
    """Render one flat-directory surface compression finding."""
    rel = directory.relative_to(root).as_posix()
    scope = 'public sibling modules' if public_only else 'sibling governed modules'
    layer = 'Package root' if (directory / '__init__.py').is_file() else 'Directory'
    if boundary_only:
        return (
            f'{layer} "{rel}" is governed as a boundary-only namespace and cannot expose {len(tuple(members))} {scope} at '
            f'one level ({_module_name_preview(members)}); move implementation into semantic subpackages/subdirectories and '
            'keep this layer declarative'
        )
    return (
        f'{layer} "{rel}" exposes {len(tuple(members))} {scope} at one level ({_module_name_preview(members)}); compress the flat surface by moving '
        'cohesive concepts into semantic subpackages/subdirectories and keep this layer thin'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _module_name_preview(paths: Sequence[Path]) -> str:
    names = [path.stem for path in stable_paths(paths)]
    if len(names) <= _MODULE_NAME_PREVIEW_LIMIT:
        return ', '.join(names)
    shown = ', '.join(names[:_MODULE_NAME_PREVIEW_LIMIT])
    return f'{shown}, ... +{len(names) - _MODULE_NAME_PREVIEW_LIMIT} more'

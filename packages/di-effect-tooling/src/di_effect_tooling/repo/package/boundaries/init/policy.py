"""Package ``__init__`` boundary policy helpers.

Responsibility: Load package ``__init__`` boundary rules from policy TOML.
Usage: Load package-init boundary policy via explicit helpers and import-time resolved policy constants.
Boundary: Parse tracked policy only; no repository scanning.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_INIT_BOUNDARIES_POLICY_ENV = 'DI_EFFECT_PACKAGE_INIT_BOUNDARIES_POLICY_PATH'
PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/package_init_boundaries.toml'
)
PACKAGE_INIT_BOUNDARIES_POLICY_PATH = PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH.as_posix()
_SCAN_PATH_BINDINGS = (('exempt_paths', 'exempt_paths'),)
_SCAN_ROOT_BINDINGS = (('scan_roots', 'scan_roots'),)
PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS: Tuple[str, ...] = ()
PACKAGE_INIT_BOUNDARIES_SCAN_ROOTS: Tuple[str, ...] = ()

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageInitBoundariesPolicy:
    """Loaded package-init boundary policy."""

    exempt_paths: Tuple[str, ...]
    scan_roots: Tuple[str, ...]


def load_package_init_boundaries_policy(root: Optional[Path] = None) -> PackageInitBoundariesPolicy:
    """Return the parsed package-init boundaries policy."""
    return load_parsed_toml_policy(
        root=root,
        env_key=PACKAGE_INIT_BOUNDARIES_POLICY_ENV,
        default_rel=PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH,
        parse_policy=_parse_package_init_boundaries_policy,
        error_label='package init-boundaries policy',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_package_init_boundaries_policy(payload: dict) -> PackageInitBoundariesPolicy:
    values: Dict[str, object] = {}
    bind_path_tuple_fields(
        values,
        payload['scan'],
        section='scan',
        bindings=_SCAN_PATH_BINDINGS,
    )
    bind_path_tuple_fields(
        values,
        payload['scan'],
        section='scan',
        bindings=_SCAN_ROOT_BINDINGS,
    )
    return PackageInitBoundariesPolicy(
        exempt_paths=cast(Tuple[str, ...], values['exempt_paths']),
        scan_roots=cast(Tuple[str, ...], values['scan_roots']),
    )


def _load_import_time_policy() -> PackageInitBoundariesPolicy:
    try:
        return load_package_init_boundaries_policy()
    except (OSError, TypeError, ValueError, RuntimeError):
        return load_package_init_boundaries_policy(repo_root())


def _resolve_import_time_constants() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    policy = _load_import_time_policy()
    return (policy.exempt_paths, policy.scan_roots)


# ============================================================================
# Module State
# ============================================================================

(
    PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS,
    PACKAGE_INIT_BOUNDARIES_SCAN_ROOTS,
) = _resolve_import_time_constants()

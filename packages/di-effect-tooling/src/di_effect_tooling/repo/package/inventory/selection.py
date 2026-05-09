"""Package inventory selection helpers.

Responsibility: resolve user selection tokens against tracked package records.
Usage: import from package metadata CLI/runtime helpers and focused tests.
Boundary: record selection only; no filesystem access or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence
from typing import Set

from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Public API
# ============================================================================


def resolve_package_records(
    packages: Sequence[PackageRecord],
    selections: Sequence[str],
) -> List[PackageRecord]:
    """Resolve user selections against package names or directory names."""
    normalized = {item.strip().lower() for item in selections if str(item).strip()}
    if not normalized:
        return list(packages)

    resolved: List[PackageRecord] = []
    matched: Set[str] = set()
    for package in packages:
        aliases = {package.name.lower(), package.directory_name.lower()}
        if aliases.isdisjoint(normalized):
            continue
        resolved.append(package)
        matched.update(aliases.intersection(normalized))

    missing = sorted(normalized.difference(matched))
    if missing:
        message = 'Unknown package(s): {}'.format(', '.join(missing))
        raise ValueError(message)
    return resolved

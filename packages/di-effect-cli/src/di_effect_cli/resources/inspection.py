"""Resource inspection helpers.

Responsibility: summarize audit artifacts and run the resource health checks in order.
Usage: import from resource CLI surfaces for read-only inspection workflows.
Boundary: inspection only; pack mutation and catalog sync live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import di_effect_cli.resources.catalog.generation.defaults as defaults
from di_effect_cli.resources.catalog.generation.control import RegistryRequest
from di_effect_cli.resources.catalog.generation.control import run_registry
from di_effect_cli.resources.cli.locations import run_resource_locations_check
from di_effect_cli.resources.reporting import emit_line
from di_effect_cli.resources.roots import resolve_under_root
from di_effect_cli.resources.schema.check import run_resource_schema_check
from di_effect_cli.resources.uris.check import run_resource_uri_check
from di_effect_stdlib.io.text import open_text

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_AUDIT_PATH = Path("build/runtime/work/resources/audit.jsonl")

# ============================================================================
# Public API
# ============================================================================


def run_resource_audit(root: Path, *, path: str | None, group_by: str, top: int) -> int:
    """Summarize one resource audit file under the root by the chosen field."""
    audit_path = resolve_under_root(root, path or DEFAULT_AUDIT_PATH)
    if not audit_path.exists():
        emit_line(f"Audit file not found: {audit_path}")
        return 1
    rows = []
    with open_text(audit_path, mode="r") as handle:
        rows.extend(json.loads(line) for line in handle if line.strip())
    if not rows:
        emit_line("Audit file is empty.")
        return 0

    field = group_by.lower()
    counts = Counter(_audit_group_text(row.get(field)) for row in rows)
    emit_line(f"Resource Audit (total={len(rows)}, group_by={field}):")
    for value, count in counts.most_common(top):
        emit_line(f"  {value:<40} : {count}")
    return 0


def _audit_group_text(value: object) -> str:
    """Render one audit field value as countable text."""
    if value is None:
        return "unknown"
    return str(value)


def run_resource_health(root: Path, *, packs_root: str) -> int:
    """Run the resource health checks under the root and report through the console."""
    return run_resource_health_checks(root, packs_root=packs_root, emit=emit_line)


def run_resource_health_checks(
    root: Path,
    *,
    packs_root: str,
    emit: Callable[[str], None],
) -> int:
    """Run the registry, schema, URI and location checks in order; stop at the first failure."""
    registry_check = RegistryRequest(
        packs_root=packs_root,
        registry=str(defaults.DEFAULT_REGISTRY_PATH),
        lock=str(defaults.DEFAULT_LOCK_PATH),
        release=defaults.DEFAULT_RELEASE,
        check=True,
    )
    checks: tuple[tuple[str, Callable[[], int]], ...] = (
        ("registry", lambda: run_registry(root, registry_check)),
        ("schema", lambda: run_resource_schema_check(root)),
        ("uris", lambda: run_resource_uri_check(root)),
        ("locations", lambda: run_resource_locations_check(root)),
    )
    for label, check in checks:
        emit(f"Running {label} check...")
        code = check()
        if code != 0:
            emit(f"FAILED: {label} check")
            return code
    emit("Resource health check passed.")
    return 0

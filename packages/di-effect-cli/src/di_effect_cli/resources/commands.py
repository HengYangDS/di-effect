"""Resource CLI commands.

Responsibility: Declare the resolve command and complete the resources command group.
Usage: The app builder loads ``resources`` from this module when the group is first used.
Boundary: Resolution delegates to stdlib helpers; every other command belongs to the group.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from cyclopts import Parameter

from di_effect_cli.output import emit_line
from di_effect_cli.output import emit_report
from di_effect_cli.report import section_payload
from di_effect_cli.resources.cli.app import resources_app
from di_effect_stdlib.resources.resolved import ResolvedResource
from di_effect_stdlib.resources.resolver import ResourceResolver
from di_effect_stdlib.resources.resolver import ResourceResolverConfig

# ============================================================================
# Public API
# ============================================================================


def resolve_command(
    value: Annotated[str, Parameter(help="Resource URI or path to resolve.")],
    /,
    *,
    resource_type: Annotated[
        str | None,
        Parameter(name="--type", help="Resource type hint for relative resolution."),
    ] = None,
    registry: Annotated[
        str | None, Parameter(name="--registry", help="Override resource registry JSON path.")
    ] = None,
    packs_root: Annotated[
        str | None, Parameter(name="--packs-root", help="Override packs root directory.")
    ] = None,
    root: Annotated[
        list[str] | None, Parameter(name="--root", help="Additional search root (repeatable).")
    ] = None,
    strict: Annotated[
        bool,
        Parameter(
            name="--strict",
            negative="--no-strict",
            help="Require registry entries for resource URIs.",
        ),
    ] = False,
    verify: Annotated[
        bool,
        Parameter(
            name="--verify",
            negative="--no-verify",
            help="Verify registry content hashes when available.",
        ),
    ] = True,
    json_output: Annotated[
        bool, Parameter(name="--json", help="Emit resolved metadata as JSON.")
    ] = False,
) -> None:
    """Resolve a resource identifier."""
    resolver = ResourceResolver(
        config=ResourceResolverConfig(
            packs_root=_resolve_path(packs_root),
            registry_path=_resolve_path(registry),
            roots=_resolve_paths(root),
            strict=strict,
            verify=verify,
        )
    )
    resolved = resolver.resolve(value, resource_type=resource_type)
    if json_output:
        emit_line(
            json.dumps(
                {
                    "value": resolved.value,
                    "path": str(resolved.path),
                    "source": resolved.source,
                    "uri": resolved.uri,
                    "cid": resolved.cid,
                    "pack": resolved.pack,
                    "type": resolved.type,
                    "version": resolved.version,
                    "dialect": resolved.dialect,
                },
                indent=2,
                sort_keys=True,
            ),
            stream=sys.stdout,
        )
    else:
        emit_report(
            "Resolved Resource",
            _resolved_resource_sections(resolved),
            report_type="resolved_resource",
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_path(value: str | None) -> Path | None:
    if not value:
        return None
    path = Path(value).expanduser()
    try:
        return path.resolve()
    except OSError:
        return path


def _resolve_paths(values: Sequence[str] | None) -> tuple[Path, ...]:
    if not values:
        return ()
    resolved: list[Path] = []
    for raw in values:
        path = _resolve_path(raw)
        if path is not None:
            resolved.append(path)
    return tuple(resolved)


def _resolved_resource_sections(resolved: ResolvedResource) -> list[dict]:
    summary_rows = [
        ("Input", resolved.value),
        ("Path", str(resolved.path)),
        ("Source", resolved.source),
    ]
    metadata_rows = []
    for label, value in (
        ("URI", resolved.uri),
        ("CID", resolved.cid),
        ("Pack", resolved.pack),
        ("Type", resolved.type),
        ("Version", resolved.version),
        ("Dialect", resolved.dialect),
    ):
        if value:
            metadata_rows.append((label, value))
    sections = [section_payload("Summary", rows=summary_rows)]
    if metadata_rows:
        sections.append(section_payload("Metadata", rows=metadata_rows))
    return sections


# ============================================================================
# Module State
# ============================================================================

resources = resources_app
resources.command(resolve_command, name="resolve")

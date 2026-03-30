"""Resource CLI commands.

Responsibility: Register resource pack CLI commands.
Usage: Imported by the doctor app builder.
Boundary: Delegates resolution to stdlib helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Any
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.resources.resolver import ResolvedResource
from di_effect_stdlib.resources.resolver import ResourceResolver
from di_effect_stdlib.resources.resolver import ResourceResolverConfig
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_resources_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_resources_command(app: Any, typer: Any) -> None:
    """Register the resources command group.

    Args:
        app (Any): Typer app to register commands on.
        typer (Any): Typer module for CLI options.
    """
    resources = typer.Typer(help='Resource pack helpers.')

    value_arg = typer.Argument(..., help='Resource URI or path to resolve.')
    resource_type_opt = typer.Option(
        None,
        '--type',
        help='Resource type hint for relative resolution.',
    )
    registry_opt = typer.Option(
        None,
        '--registry',
        help='Override resource registry JSON path.',
    )
    packs_root_opt = typer.Option(
        None,
        '--packs-root',
        help='Override packs root directory.',
    )
    root_opt = typer.Option(
        None,
        '--root',
        help='Additional search root (repeatable).',
    )
    strict_opt = typer.Option(
        False,
        '--strict/--no-strict',
        help='Require registry entries for resource URIs.',
    )
    verify_opt = typer.Option(
        True,
        '--verify/--no-verify',
        help='Verify registry content hashes when available.',
    )
    json_opt = typer.Option(
        False,
        '--json',
        help='Emit resolved metadata as JSON.',
    )

    @resources.command('resolve')
    def resolve_command(
        value: str = value_arg,
        resource_type: Optional[str] = resource_type_opt,
        registry: Optional[str] = registry_opt,
        packs_root: Optional[str] = packs_root_opt,
        root: Optional[List[str]] = root_opt,
        strict: bool = strict_opt,
        verify: bool = verify_opt,
        json_output: bool = json_opt,
    ) -> None:
        """Resolve a resource identifier.

        Args:
            value (str): Resource URI or path to resolve.
            resource_type (Optional[str]): Type hint for relative resolution.
            registry (Optional[str]): Override registry JSON path.
            packs_root (Optional[str]): Override packs root directory.
            root (Optional[List[str]]): Additional search root(s).
            strict (bool): Require registry entries for resource URIs.
            verify (bool): Verify registry content hashes when available.
            json_output (bool): Emit resolved metadata as JSON.
        """
        config = _resolve_config(
            packs_root=packs_root,
            registry=registry,
            roots=root,
            strict=strict,
            verify=verify,
        )
        resolver = ResourceResolver(config=config)
        resolved = resolver.resolve(value, resource_type=resource_type)
        if json_output:
            emit_line(
                json.dumps(_serialize_resolved(resolved), indent=2, sort_keys=True),
                stream=sys.stdout,
            )
        else:
            sections = _resolved_resource_sections(resolved)
            emit_report(
                render_report_payload('Resolved Resource', sections),
                report_type='resolved_resource',
                report_title='Resolved Resource',
                report_sections=sections,
            )

    app.add_typer(resources, name='resources')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config(
    *,
    packs_root: Optional[str],
    registry: Optional[str],
    roots: Optional[Sequence[str]],
    strict: bool,
    verify: bool,
) -> ResourceResolverConfig:
    return ResourceResolverConfig(
        packs_root=_resolve_path(packs_root),
        registry_path=_resolve_path(registry),
        roots=_resolve_paths(roots),
        strict=strict,
        verify=verify,
    )


def _resolve_path(value: Optional[str]) -> Optional[Path]:
    if not value:
        return None
    path = Path(value).expanduser()
    try:
        return path.resolve()
    except OSError:
        return path


def _resolve_paths(values: Optional[Sequence[str]]) -> Tuple[Path, ...]:
    if not values:
        return ()
    resolved: List[Path] = []
    for raw in values:
        path = _resolve_path(raw)
        if path is not None:
            resolved.append(path)
    return tuple(resolved)


def _serialize_resolved(resolved: ResolvedResource) -> dict:
    return {
        'value': resolved.value,
        'path': str(resolved.path),
        'source': resolved.source,
        'uri': resolved.uri,
        'cid': resolved.cid,
        'pack': resolved.pack,
        'type': resolved.type,
        'version': resolved.version,
        'dialect': resolved.dialect,
    }


def _render_resolved_resource(resolved: ResolvedResource) -> str:
    return render_report_payload('Resolved Resource', _resolved_resource_sections(resolved))


def _resolved_resource_sections(resolved: ResolvedResource) -> List[dict]:
    summary_rows = [
        ('Input', resolved.value),
        ('Path', str(resolved.path)),
        ('Source', resolved.source),
    ]
    metadata_rows = []
    for label, value in (
        ('URI', resolved.uri),
        ('CID', resolved.cid),
        ('Pack', resolved.pack),
        ('Type', resolved.type),
        ('Version', resolved.version),
        ('Dialect', resolved.dialect),
    ):
        if value:
            metadata_rows.append((label, value))
    sections = [section_payload('Summary', rows=summary_rows)]
    if metadata_rows:
        sections.append(section_payload('Metadata', rows=metadata_rows))
    return sections

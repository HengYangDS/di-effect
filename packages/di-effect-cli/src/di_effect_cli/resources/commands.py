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
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.resource.cli.locations as resource_locations_check
import di_effect_tooling.repo.resource.cli.plugin_manifest_schema as plugin_manifest_schema_check
import di_effect_tooling.repo.resource.cli.schema.control as resource_schema_check
import di_effect_tooling.repo.resource.cli.tool.control as resource_tool
import di_effect_tooling.repo.resource.cli.uris.control as resource_uri_check
from di_effect_stdlib.resources.resolved import ResolvedResource
from di_effect_stdlib.resources.resolver import ResourceResolver
from di_effect_stdlib.resources.resolver import ResourceResolverConfig
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer as runtime_typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_resources_command(app: TyperApp, typer: TyperModule) -> TyperApp:
    """Register the resources command group on one parent app."""
    resources = build_resources_command_group(typer)
    app.add_typer(resources, name='resources')
    return resources


def build_resources_command_group(typer: TyperModule) -> TyperApp:  # noqa: C901
    """Build the resources command group from the canonical resource CLI owners."""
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
    targets_file_opt = typer.Option(
        None,
        '--targets-file',
        help='File containing newline-delimited target paths.',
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
    json_opt = json_option(
        typer_module=typer,
        help_text='Emit resolved metadata as JSON.',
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
                        'value': resolved.value,
                        'path': str(resolved.path),
                        'source': resolved.source,
                        'uri': resolved.uri,
                        'cid': resolved.cid,
                        'pack': resolved.pack,
                        'type': resolved.type,
                        'version': resolved.version,
                        'dialect': resolved.dialect,
                    },
                    indent=2,
                    sort_keys=True,
                ),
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

    @resources.command('schema')
    def schema_command() -> None:
        """Validate resource manifests, metadata, registry, lock, and pack sources schemas."""
        code = resource_schema_check.main()
        if code != 0:
            raise typer.Exit(code)

    @resources.command('uris')
    def uris_command(
        targets_file: Optional[Path] = targets_file_opt,
        paths: Optional[List[Path]] = typer.Argument(  # noqa: B008
            None,
            help='Optional files or directories to scan instead of the default repo scope.',
        ),
    ) -> None:
        """Validate resource URIs referenced in repo files."""
        argv: List[str] = []
        if targets_file is not None:
            argv.extend(['--targets-file', targets_file.as_posix()])
        argv.extend(path.as_posix() for path in paths or [])
        code = resource_uri_check.main(argv)
        if code != 0:
            raise typer.Exit(code)

    @resources.command('locations')
    def locations_command() -> None:
        """Validate resource placement and registry coverage."""
        code = resource_locations_check.main()
        if code != 0:
            raise typer.Exit(code)

    @resources.command('plugin-manifest-schema')
    def plugin_manifest_schema_command() -> None:
        """Check plugin manifest schema consistency."""
        code = plugin_manifest_schema_check.main()
        if code != 0:
            raise typer.Exit(code)

    resource_tool.register_resource_tool_commands(resources)

    return resources


# ============================================================================
# Private Helpers
# ============================================================================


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


# ============================================================================
# Module State
# ============================================================================

app = build_resources_command_group(runtime_typer)

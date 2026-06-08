"""Quality-tool inventory generation CLI.

Responsibility: expose package-owned generation of quality-tool inventory artifacts.
Usage: invoke from the stable command-plane entrypoint or focused package CLI tests.
Boundary: CLI option binding and user-facing output only; generation logic lives in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.runtime.time import format_utc_timestamp
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintCacheState
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_JSON
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_MD
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_JSON = Path(QUALITY_INVENTORY_OUTPUT_JSON)
DEFAULT_OUTPUT_MD = Path(QUALITY_INVENTORY_OUTPUT_MD)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate quality tooling inventory artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT_JSON,
    '--output',
    help='Output JSON artifact path.',
)

OUTPUT_MD_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown artifact path.',
)

CHECK_OPTION = check_option(
    help_text='Check that inventory artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate quality-tool inventory JSON and Markdown artifacts."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: RuntimeNamespace, *, clock: Clock | None = None) -> int:
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import CACHE_ENV
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import CACHE_KEY
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import CACHE_PATH_ENV
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import CACHE_VERSION
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import DEFAULT_CACHE_PATH
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        build_quality_tool_inventory_markdown,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        build_quality_tool_inventory_payload,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        check_quality_tool_inventory_artifacts,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        collect_reserved_output_target_issues,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        compute_quality_tool_inventory_fingerprint,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        compute_quality_tool_inventory_output_fingerprints,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        compute_quality_tool_inventory_repo_state,
    )
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        write_quality_tool_inventory_artifacts,
    )

    root = repo_root()
    output = namespace_path(args, 'output')
    output_md = namespace_path(args, 'output_md')
    reserved_target_issues = collect_reserved_output_target_issues(
        output_json=output,
        output_md=output_md,
        root=root,
    )
    if reserved_target_issues:
        emit_line('Quality tooling inventory output targets are invalid:')
        for issue in reserved_target_issues:
            emit_line(f'- {issue}')
        return 1

    active_clock = system_clock() if clock is None else clock

    def _run_inventory(_cache_state: FingerprintCacheState) -> int:
        payload = build_quality_tool_inventory_payload(
            root,
            generated_at_utc=format_utc_timestamp(active_clock.utc_now()),
        )
        markdown = build_quality_tool_inventory_markdown(
            payload,
            root=root,
            output_md=output_md,
        )
        if namespace_bool(args, 'check'):
            return check_quality_tool_inventory_artifacts(
                payload=payload,
                markdown=markdown,
                output_json=output,
                output_md=output_md,
                root=root,
            )
        write_quality_tool_inventory_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=output,
            output_md=output_md,
            root=root,
        )
        emit_line(f'Quality tooling inventory generated: json={output} md={output_md}')
        return 0

    return run_fingerprint_check(
        title='Quality tooling inventory',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_quality_tool_inventory_fingerprint(root),
        run_check=_run_inventory,
        cache_hit_predicate=lambda cache_state: _cache_outputs_match(
            cache_state.entries,
            root=root,
            output_json=output,
            output_md=output_md,
        ),
        emit_skip=lambda *_args, **_kwargs: emit_line(
            'Quality tooling inventory skipped: cache hit.'
        ),
        save_extra_provider=lambda _cache_state: {
            'outputs': compute_quality_tool_inventory_output_fingerprints(
                root,
                output_json=output,
                output_md=output_md,
            ),
            'repo_state': compute_quality_tool_inventory_repo_state(root),
        },
    )


def _cache_outputs_match(
    entries: object,
    *,
    root: Path,
    output_json: Path,
    output_md: Path,
) -> bool:
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import CACHE_KEY
    from di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts import (
        compute_quality_tool_inventory_output_fingerprints,
    )

    if not isinstance(entries, dict):
        return False
    typed_entries = cast('Mapping[str, object]', entries)
    cached = typed_entries.get(CACHE_KEY)
    if not isinstance(cached, dict):
        return False
    typed_cached = cast('Mapping[str, object]', cached)
    return typed_cached.get('outputs') == compute_quality_tool_inventory_output_fingerprints(
        root,
        output_json=output_json,
        output_md=output_md,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

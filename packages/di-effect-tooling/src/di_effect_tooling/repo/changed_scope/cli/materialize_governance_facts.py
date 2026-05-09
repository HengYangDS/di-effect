"""Materialize canonical governance facts for one changed scope.

Responsibility: expose one stable public command that resolves changed scope, validates tracked
governance coverage, and persists the canonical governance-facts manifest.
Usage: invoke via ``di-effect repo changed-scope materialize-governance-facts --working-tree-scope``
for local runs or ``di-effect repo changed-scope materialize-governance-facts --base <ref> --head <ref>``
for explicit diff windows.
Boundary: CLI parsing and reporting only; scope resolution and manifest writes live in sibling
runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_changed_scope_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states_from_args,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    changed_scope_explicit_diff_requested,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_governance_summary_fields,
)
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import optional_text
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = 'var/tmp/changed-scope/governance-facts.json'

# ============================================================================
# CLI
# ============================================================================

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Repo-relative governance-facts manifest output path.',
)

PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit repo-relative path. Repeat to pass multiple paths.',
)

BASE_OPTION = base_ref_option('Optional base git ref for diff scope.')

HEAD_OPTION = head_ref_option(
    'Optional head git ref for diff scope. Without --base, this uses the commit root diff.'
)

WORKING_TREE_SCOPE_OPTION = typer.Option(
    False,
    '--working-tree-scope',
    help='Resolve changed scope directly from the current working tree.',
)

app = typer.Typer(
    help='Materialize one canonical governance-facts manifest for a changed scope.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    *,
    output: str = OUTPUT_OPTION,
    path: Optional[List[str]] = PATH_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    working_tree_scope: bool = WORKING_TREE_SCOPE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Materialize the canonical governance-facts manifest."""
    return run_local_prepared_command(
        locals(),
        rename={'path': 'paths'},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    root = repo_root()
    try:
        _validate_scope_sources(args)
    except ValueError as exc:
        emit_line(
            f'Governance facts materialization failed: {exc}',
            file=sys.stderr,
            level='error',
        )
        return 2
    try:
        payload, manifest_rel = materialize_changed_scope_governance_facts_and_bind_env(
            {},
            root=root,
            output_path=str(args.output),
            paths=tuple(string_sequence(args.paths)),
            base=optional_text(args.base),
            head=optional_text(args.head),
            working_tree_scope=bool(args.working_tree_scope),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(
            f'Governance facts materialization failed: {exc}',
            file=sys.stderr,
            level='error',
        )
        return 1

    emit_line(f'Governance facts manifest: {manifest_rel}')
    payload_map = mapping_or_empty(payload)
    activation_summary = activation_governance_summary_fields(payload)
    emit_line(
        'Governance scope: {} path(s); {} active skill(s).'.format(
            len(string_sequence(payload_map.get('paths'))),
            int_value(activation_summary.get('activation_skill_count'), default=0),
        )
    )
    return 0


def _validate_scope_sources(args: DynamicValue) -> None:
    select_command_plane_changed_scope_source(
        'repo.changed-scope.materialize-governance-facts',
        source_states=build_command_plane_changed_scope_source_states_from_args(
            'repo.changed-scope.materialize-governance-facts',
            args,
            diff=_explicit_diff_scope_requested(args),
        ),
        require_scope=True,
    )


def _explicit_diff_scope_requested(args: DynamicValue) -> bool:
    return changed_scope_explicit_diff_requested(
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

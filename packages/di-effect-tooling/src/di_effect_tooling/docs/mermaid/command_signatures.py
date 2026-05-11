"""Mermaid CLI command-kernel signature helpers.

Responsibility: build tracked Typer signatures for Mermaid docs entrypoints.
Usage: import from Mermaid CLI modules when binding single-command applications.
Boundary: CLI schema only; runtime execution and subprocess orchestration stay in callers.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.runtime_support.binding import option_from_defaults
from di_effect_tooling.cli.runtime_support.binding import toggle_from_defaults
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Public API
# ============================================================================


def build_layout_compare_command_signature(
    defaults: object,
    *,
    paths_argument: object,
    config_option: object = CONFIG_OPTION,
    config_section_option: object = CONFIG_SECTION_OPTION,
    log_json_option: object = LOG_JSON_OPTION,
) -> inspect.Signature:
    """Return the tracked Mermaid layout-compare command signature."""
    return inspect.Signature(
        parameters=[
            _parameter('ctx', annotation=typer.Context),
            _option_parameter(
                defaults,
                'root',
                str,
                help_text='Root directory to scan for Markdown files.',
            ),
            _option_parameter(
                defaults,
                'base_config',
                str,
                help_text='Base Mermaid config JSON path.',
            ),
            _option_parameter(
                defaults,
                'output_root',
                str,
                help_text='Output directory for renderer comparison artifacts.',
            ),
            _option_parameter(
                defaults,
                'renderer_a',
                str,
                help_text='First flowchart renderer (dagre or elk).',
            ),
            _option_parameter(
                defaults,
                'renderer_b',
                str,
                help_text='Second flowchart renderer (dagre or elk).',
            ),
            _option_parameter(
                defaults,
                'jobs',
                Optional[int],
                help_text='Override Mermaid render parallelism.',
                option_names=('--jobs', '-j'),
            ),
            _toggle_parameter(
                defaults,
                'cache',
                '--cache/--no-cache',
                help_text='Enable/disable Mermaid render cache.',
            ),
            _toggle_parameter(
                defaults,
                'forbid_inline_neutral_theme',
                '--forbid-inline-neutral-theme/--allow-inline-neutral-theme',
                help_text='Fail when Mermaid blocks use inline neutral theme "neutral".',
            ),
            _toggle_parameter(
                defaults,
                'strip_default_renderer',
                '--strip-default-renderer/--keep-default-renderer',
                help_text='Strip inline flowchart.defaultRenderer during A/B rendering.',
            ),
            _parameter('config_path', annotation=Optional[str], default=config_option),
            _parameter(
                'config_section',
                annotation=Optional[str],
                default=config_section_option,
            ),
            _parameter('log_json', annotation=bool, default=log_json_option),
            _parameter('paths', annotation=List[Path], default=paths_argument),
        ],
        return_annotation=int,
    )


def build_render_command_signature(
    defaults: object,
    *,
    paths_argument: object,
    config_option: object = CONFIG_OPTION,
    config_section_option: object = CONFIG_SECTION_OPTION,
    log_json_option: object = LOG_JSON_OPTION,
) -> inspect.Signature:
    """Return the tracked Mermaid render command signature."""
    return inspect.Signature(
        parameters=[
            _parameter('ctx', annotation=typer.Context),
            _option_parameter(
                defaults,
                'root',
                str,
                help_text='Root directory to scan for Markdown files.',
            ),
            _option_parameter(
                defaults,
                'jobs',
                Optional[int],
                help_text='Override Mermaid render parallelism.',
                option_names=('--jobs', '-j'),
            ),
            _toggle_parameter(
                defaults,
                'cache',
                '--cache/--no-cache',
                help_text='Enable/disable Mermaid render cache.',
            ),
            _option_parameter(
                defaults,
                'mermaid_config',
                Optional[str],
                help_text='Mermaid CLI config file path override.',
            ),
            _toggle_parameter(
                defaults,
                'forbid_inline_neutral_theme',
                '--forbid-inline-neutral-theme/--allow-inline-neutral-theme',
                help_text='Fail when Mermaid blocks use inline neutral theme "neutral".',
            ),
            _toggle_parameter(
                defaults,
                'strip_default_renderer',
                '--strip-default-renderer/--keep-default-renderer',
                help_text='Strip inline flowchart.defaultRenderer before rendering blocks.',
            ),
            _parameter('config_path', annotation=Optional[str], default=config_option),
            _parameter(
                'config_section',
                annotation=Optional[str],
                default=config_section_option,
            ),
            _parameter('log_json', annotation=bool, default=log_json_option),
            _parameter('paths', annotation=List[Path], default=paths_argument),
        ],
        return_annotation=int,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parameter(
    name: str,
    *,
    annotation: object,
    default: object = inspect.Parameter.empty,
) -> inspect.Parameter:
    return inspect.Parameter(
        name,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        annotation=annotation,
        default=default,
    )


def _option_parameter(
    defaults: object,
    name: str,
    annotation: object,
    *,
    help_text: str,
    option_names: Optional[Tuple[str, ...]] = None,
    **kwargs: object,
) -> inspect.Parameter:
    if option_names is None:
        default = option_from_defaults(defaults, name, help_text, **kwargs)
    else:
        default = typer.Option(getattr(defaults, name), *option_names, help=help_text, **kwargs)
    return _parameter(
        name,
        annotation=annotation,
        default=default,
    )


def _toggle_parameter(
    defaults: object,
    name: str,
    flag: str,
    *,
    help_text: str,
) -> inspect.Parameter:
    return _parameter(
        name,
        annotation=bool,
        default=toggle_from_defaults(defaults, name, flag, help_text),
    )

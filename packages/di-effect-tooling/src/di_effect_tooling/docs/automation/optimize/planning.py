"""Docs auto-optimization action and check planning."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.docs.automation.optimize.options import AutoOptimizationOptions
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_SCOPE_ITEMS_PER_COMMAND = 120
_DEFAULT_LONG_LABEL_LIMIT = 18
_ACTIONABLE_KEYS = (
    'mermaid_inline_default_renderer_redundant',
    'mermaid_inline_neutral_theme',
    'mermaid_compact_spacing_overrides',
    'mermaid_long_labels',
    'markdown_compact_metric_lines',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandSpec:
    """One labeled external command step."""

    label: str
    command: List[str]


def count_remaining_opportunities(payload: Dict[str, object]) -> int:
    """Count actionable optimization opportunities from analysis totals."""
    totals = mapping_or_empty(payload.get('totals'))
    return sum(int_value(totals.get(key), default=0) for key in _ACTIONABLE_KEYS)


def build_action_specs(
    *,
    detected: Dict[str, object],
    options: AutoOptimizationOptions,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build auto-fix command specs for detected opportunities."""
    specs: List[CommandSpec] = []
    totals = mapping_or_empty(detected.get('totals'))
    if options.optimize_markdown:
        specs.extend(_build_markdown_normalization_commands(rel_scope=rel_scope))
    if not options.optimize_mermaid:
        return specs
    if int_value(totals.get('mermaid_inline_default_renderer_redundant'), default=0) > 0:
        specs.extend(
            _chunked(
                'Normalize Mermaid redundant inline renderer',
                build_docs_tool_command('normalize.mermaid.inline-renderer'),
                rel_scope,
            )
        )
    if int_value(totals.get('mermaid_compact_spacing_overrides'), default=0) > 0:
        specs.extend(
            _chunked(
                'Normalize Mermaid compact spacing overrides',
                build_docs_tool_command('normalize.mermaid.spacing'),
                rel_scope,
            )
        )
    if int_value(totals.get('mermaid_long_labels'), default=0) > 0:
        specs.extend(
            _chunked(
                'Normalize Mermaid long labels',
                build_docs_tool_command(
                    'normalize.mermaid.long-labels',
                    '--max-segment-len',
                    str(_DEFAULT_LONG_LABEL_LIMIT),
                ),
                rel_scope,
            )
        )
    if int_value(totals.get('mermaid_inline_neutral_theme'), default=0) > 0:
        base = build_docs_tool_command(
            'mermaid.pipeline',
            '--apply',
            '--checks',
            '--max-warnings',
            str(options.max_warnings),
            '--compare-root',
            '.',
            '--run-workflow' if options.run_workflow else '--skip-workflow',
            '--workflow-skip-likec4' if options.workflow_skip_likec4 else '--workflow-with-likec4',
            '--compare-cache' if options.compare_cache else '--no-compare-cache',
        )
        max_workflow_seconds = options.max_workflow_seconds
        if max_workflow_seconds is not None:
            base.extend(['--max-workflow-seconds', str(max_workflow_seconds)])
        specs.extend(_chunked('Mermaid auto optimization', base, rel_scope))
    return specs


def build_check_specs(
    *,
    detected: Dict[str, object],
    options: AutoOptimizationOptions,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build post-action check command specs."""
    totals = mapping_or_empty(detected.get('totals'))
    specs = _chunked(
        'Check markdown line breaks',
        build_docs_content_check_command('markdown-line-breaks'),
        rel_scope,
    )
    if options.lint_checks:
        specs.extend(
            _chunked(
                'Check markdown lint',
                build_docs_quality_check_command('markdown-lint'),
                rel_scope,
            )
        )
    render_actionable = (
        int_value(totals.get('mermaid_inline_default_renderer_redundant'), default=0)
        + int_value(totals.get('mermaid_inline_neutral_theme'), default=0)
        + int_value(totals.get('mermaid_compact_spacing_overrides'), default=0)
    )
    if options.optimize_mermaid and render_actionable > 0:
        specs.extend(
            _chunked('Check Mermaid render', build_docs_tool_command('mermaid.render'), rel_scope)
        )
    if options.optimize_mermaid and int_value(totals.get('mermaid_long_labels'), default=0) > 0:
        specs.extend(
            _chunked(
                'Check Mermaid label length',
                build_docs_content_check_command(
                    'mermaid-label-length',
                    '--max-len',
                    str(_DEFAULT_LONG_LABEL_LIMIT),
                ),
                rel_scope,
            )
        )
    return specs


# ============================================================================
# Private Helpers
# ============================================================================


def _build_markdown_normalization_commands(*, rel_scope: List[str]) -> List[CommandSpec]:
    commands = [
        (
            'Normalize compact markdown metrics',
            build_docs_tool_command('normalize.markdown.compact-metrics'),
        ),
        (
            'Normalize markdown reference breaks',
            build_docs_tool_command('normalize.markdown.reference-breaks'),
        ),
        (
            'Normalize markdown line breaks',
            build_docs_tool_command('normalize.markdown.line-breaks'),
        ),
        (
            'Normalize markdown thematic breaks',
            build_docs_tool_command('normalize.markdown.thematic-breaks'),
        ),
        ('Normalize markdown EOF', build_docs_tool_command('normalize.markdown.eof')),
    ]
    specs: List[CommandSpec] = []
    for label, command in commands:
        specs.extend(_chunked(label, command, rel_scope))
    return specs


def _chunked(label: str, command: Sequence[str], rel_scope: List[str]) -> List[CommandSpec]:
    return [
        CommandSpec(label=label, command=[*command, *chunk])
        for chunk in _iter_scope_chunks(rel_scope)
    ]


def _iter_scope_chunks(rel_scope: List[str]) -> List[List[str]]:
    if not rel_scope:
        return [[]]
    return [
        rel_scope[start : start + _MAX_SCOPE_ITEMS_PER_COMMAND]
        for start in range(0, len(rel_scope), _MAX_SCOPE_ITEMS_PER_COMMAND)
    ]

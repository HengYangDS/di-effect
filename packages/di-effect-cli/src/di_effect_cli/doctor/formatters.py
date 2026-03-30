"""Doctor output formatting.

Responsibility: Format diagnostics and plan snapshots for CLI output.
Usage: Use to render doctor command outputs.
Boundary: Does not collect diagnostics or mutate runtime state.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Optional

from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'format_diagnostics',
    'format_plan_snapshot',
]

# ============================================================================
# Public API
# ============================================================================


def format_diagnostics(payload: dict) -> str:
    """Format diagnostics payload for CLI output.

    Args:
        payload (dict): Diagnostics payload emitted by the doctor command.

    Returns:
        str: A formatted diagnostics report string.
    """
    plan = payload.get('plan_cache', {}) or {}
    graph = payload.get('graph', {}) or {}
    unresolved = payload.get('unresolved_edges', []) or []
    config = payload.get('config', {}) or {}
    sections = [
        section_payload(
            'Versions',
            rows=[
                ('Registry version', payload.get('registry_version')),
                ('Graph version', payload.get('graph_version')),
            ],
        ),
        section_payload(
            'Plan Cache',
            rows=[
                ('Hits', plan.get('hits', 0)),
                ('Misses', plan.get('misses', 0)),
                ('Evictions', plan.get('evictions', 0)),
                ('Size', '{0} / {1}'.format(plan.get('size', 0), plan.get('maxsize', 0))),
            ],
        ),
        section_payload(
            'Dependency Graph',
            rows=[
                ('Nodes', graph.get('node_count', 0)),
                ('Edges', graph.get('edge_count', 0)),
                ('DAG', graph.get('is_dag')),
                ('Unresolved edges', len(unresolved)),
            ],
        ),
    ]
    if config:
        sections.append(
            section_payload(
                'Config',
                rows=[
                    ('Auto compile', config.get('auto_compile')),
                    ('Compile threshold', config.get('compile_threshold')),
                    ('Compile cache size', config.get('compile_cache_size')),
                    ('Share plan cache', config.get('share_plan_cache')),
                    ('Use global cache', config.get('use_global_cache')),
                    ('Cache maxsize', config.get('cache_maxsize')),
                    ('Cache ttl', config.get('cache_ttl')),
                    ('Strict markers', config.get('strict_markers')),
                    ('Diagnostics level', config.get('diagnostics_level')),
                ],
            )
        )
    if unresolved:
        sections.append(
            section_payload(
                'Unresolved Edges',
                bullets=[
                    '{dependent} -> {dependency} ({mode})'.format(
                        dependent=edge.get('dependent'),
                        dependency=edge.get('dependency'),
                        mode='lazy' if edge.get('lazy') else 'eager',
                    )
                    for edge in unresolved
                ],
            )
        )
    return render_report_payload('Doctor Diagnostics', sections)


def format_plan_snapshot(snapshot: dict) -> str:  # noqa: C901 - CLI formatting flow
    """Format plan cache snapshot for CLI output.

    Args:
        snapshot (dict): Snapshot payload emitted by the doctor command.

    Returns:
        str: A formatted plan snapshot report string.
    """

    def _format_timestamp(value: Optional[float]) -> str:
        """Format a plan timestamp for text output.

        Args:
            value (Optional[float]): UNIX timestamp in seconds, if present.

        Returns:
            str: ISO-8601 UTC timestamp or ``-`` when absent.
        """
        if value is None:
            return '-'
        return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(value))

    plan_cache = snapshot.get('plan_cache', {}) or {}
    plans = snapshot.get('plans', []) or []
    sections = [
        section_payload(
            'Plan Cache',
            rows=[
                ('Hits', plan_cache.get('hits', 0)),
                ('Misses', plan_cache.get('misses', 0)),
                ('Evictions', plan_cache.get('evictions', 0)),
                (
                    'Size',
                    '{0} / {1}'.format(plan_cache.get('size', 0), plan_cache.get('maxsize', 0)),
                ),
            ],
        )
    ]
    schema_version = snapshot.get('schema_version')
    policy = snapshot.get('policy')
    auto_prune = snapshot.get('auto_prune')
    if schema_version is not None or policy:
        sections.append(
            section_payload(
                'Snapshot',
                rows=[
                    ('Schema version', schema_version),
                    ('Policy', policy or _format_missing()),
                    ('Auto prune', auto_prune if auto_prune is not None else _format_missing()),
                ],
            )
        )
    pruned = snapshot.get('pruned')
    if pruned:
        sections.append(
            section_payload(
                'Pruning',
                rows=[
                    ('Removed', pruned.get('removed', 0)),
                    ('Remaining', pruned.get('remaining', 0)),
                    ('Mode', pruned.get('mode', 'valid')),
                ],
            )
        )
    if not plans:
        sections.append(section_payload('Plans', body=['No cached plans.']))
        return render_report_payload('Plan Cache Snapshot', sections)
    for plan in plans:
        plan_id = plan.get('plan_id') or '<unknown>'
        computation = plan.get('computation') or '<unknown>'
        compatible = plan.get('compatible', True)
        valid = plan.get('valid', True)
        status = 'ok'
        if not compatible:
            status = 'invalid' if not valid else 'incompatible'
        rows = [
            ('Computation', computation),
            ('Status', status),
            ('Dependencies', plan.get('dependency_count', 0)),
            ('Precompiled', plan.get('precompiled_count', 0)),
            ('Lazy', plan.get('lazy_count', 0)),
            ('Dynamic', plan.get('dynamic_count', 0)),
            ('Compiled at', _format_timestamp(plan.get('compiled_at'))),
            ('Compile time ms', '{0:.2f}'.format(float(plan.get('compile_ms', 0.0)))),
            ('Uses', plan.get('uses', 0)),
            ('Last used at', _format_timestamp(plan.get('last_used_at'))),
        ]
        bullets = []
        if not compatible:
            report = plan.get('compatibility_report', {}) or {}
            rows.extend(
                [
                    (
                        'Registry',
                        '{0} -> {1}'.format(
                            report.get('plan_registry_version'),
                            report.get('current_registry_version'),
                        ),
                    ),
                    (
                        'Graph',
                        '{0} -> {1}'.format(
                            report.get('plan_graph_version'),
                            report.get('current_graph_version'),
                        ),
                    ),
                ]
            )
            alias_count = report.get('alias_mismatch_count', 0)
            reg_count = report.get('registration_mismatch_count', 0)
            if alias_count or reg_count:
                rows.extend(
                    [
                        ('Alias mismatches', alias_count),
                        ('Registration mismatches', reg_count),
                    ]
                )
                samples = report.get('mismatch_samples', {}) or {}
                alias_samples = samples.get('alias') or []
                reg_samples = samples.get('registration') or []
                for sample in alias_samples:
                    bullets.append(
                        (
                            'Alias mismatch: {requested} -> {plan_resolved} '
                            '(current={current_resolved})'
                        ).format(
                            requested=sample.get('requested'),
                            plan_resolved=sample.get('plan_resolved'),
                            current_resolved=sample.get('current_resolved'),
                        )
                    )
                for sample in reg_samples:
                    bullets.append(
                        (
                            'Registration mismatch: {key} plan={plan_version} '
                            'current={current_version}'
                        ).format(
                            key=sample.get('key'),
                            plan_version=sample.get('plan_version'),
                            current_version=sample.get('current_version'),
                        )
                    )
        sections.append(section_payload('Plan {0}'.format(plan_id), rows=rows, bullets=bullets))
    return render_report_payload('Plan Cache Snapshot', sections)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_missing() -> str:
    return '-'

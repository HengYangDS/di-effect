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
    lines = [
        f'Registry version: {payload.get("registry_version")}',
        f'Graph version: {payload.get("graph_version")}',
        (
            'Plan cache: hits={hits} misses={misses} evictions={evictions} size={size}/{maxsize}'
        ).format(
            hits=plan.get('hits', 0),
            misses=plan.get('misses', 0),
            evictions=plan.get('evictions', 0),
            size=plan.get('size', 0),
            maxsize=plan.get('maxsize', 0),
        ),
        ('Graph: nodes={nodes} edges={edges} dag={dag}').format(
            nodes=graph.get('node_count', 0),
            edges=graph.get('edge_count', 0),
            dag=graph.get('is_dag'),
        ),
        f'Unresolved edges: {len(unresolved)}',
    ]
    if config:
        lines.append(
            (
                'Config: auto_compile={auto_compile} compile_threshold={compile_threshold} '
                'compile_cache_size={compile_cache_size}'
            ).format(**config)
        )
        lines.append(
            (
                'Config: share_plan_cache={share_plan_cache} use_global_cache={use_global_cache} '
                'cache_maxsize={cache_maxsize} cache_ttl={cache_ttl}'
            ).format(**config)
        )
        lines.append(
            'Config: strict_markers={strict_markers} diagnostics_level={diagnostics_level}'.format(
                **config
            )
        )
    for edge in unresolved:
        lines.append(
            '  - {dependent} -> {dependency} (lazy={lazy})'.format(
                dependent=edge.get('dependent'),
                dependency=edge.get('dependency'),
                lazy=edge.get('lazy'),
            )
        )
    return '\n'.join(lines)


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
    lines = [
        (
            'Plan cache: hits={hits} misses={misses} evictions={evictions} size={size}/{maxsize}'
        ).format(
            hits=plan_cache.get('hits', 0),
            misses=plan_cache.get('misses', 0),
            evictions=plan_cache.get('evictions', 0),
            size=plan_cache.get('size', 0),
            maxsize=plan_cache.get('maxsize', 0),
        ),
    ]
    schema_version = snapshot.get('schema_version')
    if schema_version is not None:
        lines.append('Schema version: {0}'.format(schema_version))
    policy = snapshot.get('policy')
    if policy:
        auto_prune = snapshot.get('auto_prune')
        if auto_prune is None:
            lines.append('Policy: {0}'.format(policy))
        else:
            lines.append('Policy: {0} (auto_prune={1})'.format(policy, auto_prune))
    pruned = snapshot.get('pruned')
    if pruned:
        lines.append(
            'Pruned: removed={removed} remaining={remaining} mode={mode}'.format(
                removed=pruned.get('removed', 0),
                remaining=pruned.get('remaining', 0),
                mode=pruned.get('mode', 'valid'),
            )
        )
    if not plans:
        lines.append('No cached plans.')
        return '\n'.join(lines)
    for plan in plans:
        plan_id = plan.get('plan_id') or '<unknown>'
        computation = plan.get('computation') or '<unknown>'
        compatible = plan.get('compatible', True)
        valid = plan.get('valid', True)
        status = 'ok'
        if not compatible:
            status = 'invalid' if not valid else 'incompatible'
        lines.append('Plan {0}: {1} [{2}]'.format(plan_id, computation, status))
        lines.append(
            '  deps={deps} precompiled={precompiled} lazy={lazy} dynamic={dynamic}'.format(
                deps=plan.get('dependency_count', 0),
                precompiled=plan.get('precompiled_count', 0),
                lazy=plan.get('lazy_count', 0),
                dynamic=plan.get('dynamic_count', 0),
            )
        )
        lines.append(
            (
                '  compiled_at={compiled_at} compile_ms={compile_ms:.2f} '
                'uses={uses} last_used_at={last_used_at}'
            ).format(
                compiled_at=_format_timestamp(plan.get('compiled_at')),
                compile_ms=float(plan.get('compile_ms', 0.0)),
                uses=plan.get('uses', 0),
                last_used_at=_format_timestamp(plan.get('last_used_at')),
            )
        )
        if not compatible:
            report = plan.get('compatibility_report', {}) or {}
            lines.append(
                (
                    '  incompatible: registry={plan_registry}->{current_registry} '
                    'graph={plan_graph}->{current_graph}'
                ).format(
                    plan_registry=report.get('plan_registry_version'),
                    current_registry=report.get('current_registry_version'),
                    plan_graph=report.get('plan_graph_version'),
                    current_graph=report.get('current_graph_version'),
                )
            )
            alias_count = report.get('alias_mismatch_count', 0)
            reg_count = report.get('registration_mismatch_count', 0)
            if alias_count or reg_count:
                lines.append(
                    (
                        '  invalid: alias_mismatch_count={alias_count} '
                        'registration_mismatch_count={reg_count}'
                    ).format(
                        alias_count=alias_count,
                        reg_count=reg_count,
                    )
                )
                samples = report.get('mismatch_samples', {}) or {}
                alias_samples = samples.get('alias') or []
                reg_samples = samples.get('registration') or []
                for sample in alias_samples:
                    lines.append(
                        (
                            '  alias mismatch: {requested} -> {plan_resolved} '
                            '(current={current_resolved})'
                        ).format(
                            requested=sample.get('requested'),
                            plan_resolved=sample.get('plan_resolved'),
                            current_resolved=sample.get('current_resolved'),
                        )
                    )
                for sample in reg_samples:
                    lines.append(
                        (
                            '  registration mismatch: {key} plan={plan_version} '
                            'current={current_version}'
                        ).format(
                            key=sample.get('key'),
                            plan_version=sample.get('plan_version'),
                            current_version=sample.get('current_version'),
                        )
                    )
    return '\n'.join(lines)

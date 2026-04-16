"""Tracked normalization helpers for archived OpenSpec routing history.

Responsibility: Normalize archived route and facet history without changing live ownership.
Usage: Import from routing and evidence helpers that interpret archived OpenSpec metadata.
Boundary: Local TOML parsing only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_capability_profiles import load_openspec_capability_profiles
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_axes
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HISTORICAL_ROUTE_AMBIGUOUS',
    'HISTORICAL_ROUTE_NORMALIZE',
    'HISTORICAL_ROUTE_OUT_OF_TAXONOMY',
    'HistoricalFacetNormalization',
    'HistoricalFacetRule',
    'HistoricalRouteResolution',
    'HistoricalRouteRule',
    'OPENSPEC_HISTORY_NORMALIZATION_DEFAULT_PATH',
    'OPENSPEC_HISTORY_NORMALIZATION_ENV',
    'OPENSPEC_HISTORY_NORMALIZATION_PATH',
    'load_history_normalization_policy',
    'normalize_historical_facets',
    'normalize_historical_route',
    'validate_history_normalization_policy',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_HISTORY_NORMALIZATION_ENV = 'DI_EFFECT_OPENSPEC_HISTORY_NORMALIZATION_PATH'
OPENSPEC_HISTORY_NORMALIZATION_DEFAULT_PATH = Path(
    '.config/tooling/repo/openspec_history_normalization.toml'
)
OPENSPEC_HISTORY_NORMALIZATION_PATH = OPENSPEC_HISTORY_NORMALIZATION_DEFAULT_PATH.as_posix()
HISTORICAL_ROUTE_NORMALIZE = 'normalize'
HISTORICAL_ROUTE_AMBIGUOUS = 'ambiguous'
HISTORICAL_ROUTE_OUT_OF_TAXONOMY = 'out-of-taxonomy'
_ALLOWED_ROUTE_DISPOSITIONS = frozenset(
    {
        HISTORICAL_ROUTE_NORMALIZE,
        HISTORICAL_ROUTE_AMBIGUOUS,
        HISTORICAL_ROUTE_OUT_OF_TAXONOMY,
    }
)


@frozen
class HistoricalRouteRule:
    """One archived route normalization or classification rule.

    Attributes:
        legacy_capability (str): Stored `legacy_capability` value.
        disposition (str): Stored `disposition` value.
        reason (str): Stored `reason` value.
        legacy_via (Optional[str]): Stored `legacy_via` value.
        target_capability (Optional[str]): Stored `target_capability` value.
        candidate_capabilities (Tuple[str, ...]): Stored `candidate_capabilities` value.
    """

    legacy_capability: str
    disposition: str
    reason: str
    legacy_via: Optional[str] = None
    target_capability: Optional[str] = None
    candidate_capabilities: Tuple[str, ...] = ()


@frozen
class HistoricalRouteResolution:
    """Resolved disposition for one archived route entry.

    Attributes:
        disposition (str): Stored `disposition` value.
        reason (Optional[str]): Stored `reason` value.
        target_capability (Optional[str]): Stored `target_capability` value.
        candidate_capabilities (Tuple[str, ...]): Stored `candidate_capabilities` value.
    """

    disposition: str
    reason: Optional[str] = None
    target_capability: Optional[str] = None
    candidate_capabilities: Tuple[str, ...] = ()


@frozen
class HistoricalFacetRule:
    """One archived facet normalization rule.

    Attributes:
        axis (str): Stored `axis` value.
        value (str): Stored `value` value.
        reason (str): Stored `reason` value.
        normalized_axis (Optional[str]): Stored `normalized_axis` value.
        normalized_value (Optional[str]): Stored `normalized_value` value.
        drop (bool): Stored `drop` value.
    """

    axis: str
    value: str
    reason: str
    normalized_axis: Optional[str] = None
    normalized_value: Optional[str] = None
    drop: bool = False


@frozen
class HistoricalFacetNormalization:
    """Normalized facet mapping plus any applied notes.

    Attributes:
        mapping (Dict[str, Tuple[str, ...]]): Stored `mapping` value.
        notes (Tuple[str, ...]): Stored `notes` value.
    """

    mapping: Dict[str, Tuple[str, ...]] = field(factory=dict)
    notes: Tuple[str, ...] = ()


# ============================================================================
# Public API
# ============================================================================


def load_history_normalization_policy() -> Tuple[
    Tuple[HistoricalRouteRule, ...],
    Dict[str, str],
    Dict[Tuple[str, str], HistoricalFacetRule],
]:
    """Return tracked archived-history normalization rules.

    Returns:
        Tuple[Tuple[HistoricalRouteRule, ...], Dict[str, str], Dict[Tuple[str, str], HistoricalFacetRule]]: Computed result.
    """
    _load_policy()
    return (
        tuple(_ROUTE_RULES),
        dict(_FACET_AXIS_ALIASES),
        dict(_FACET_VALUE_RULES),
    )


def normalize_historical_route(
    legacy_capability: str,
    *,
    legacy_via: Optional[str] = None,
) -> HistoricalRouteResolution:
    """Resolve one archived route through tracked history-normalization rules.

    Args:
        legacy_capability (str): Value for `legacy_capability`.
        legacy_via (Optional[str]): Value for `legacy_via`.

    Returns:
        HistoricalRouteResolution: Computed result.
    """
    _load_policy()
    capability = str(legacy_capability or '').strip()
    via = str(legacy_via or '').strip() or None
    if not capability:
        return HistoricalRouteResolution(disposition='unknown')
    for key in ((capability, via), (capability, None)):
        rule = _ROUTE_RULE_LOOKUP.get(key)
        if rule is None:
            continue
        return HistoricalRouteResolution(
            disposition=rule.disposition,
            reason=rule.reason,
            target_capability=rule.target_capability,
            candidate_capabilities=rule.candidate_capabilities,
        )
    return HistoricalRouteResolution(disposition='unknown')


def normalize_historical_facets(
    mapping: Mapping[str, Iterable[str]],
) -> HistoricalFacetNormalization:
    """Normalize archived facet metadata through tracked historical rules.

    Args:
        mapping (Mapping[str, Iterable[str]]): Value for `mapping`.

    Returns:
        HistoricalFacetNormalization: Computed result.
    """
    _load_policy()
    normalized: Dict[str, List[str]] = {}
    notes: List[str] = []
    for raw_axis, raw_values in mapping.items():
        source_axis = _normalize_token(raw_axis, label='historical facet axis')
        target_axis = _FACET_AXIS_ALIASES.get(source_axis, source_axis)
        for raw_value in raw_values:
            source_value = _normalize_token(
                raw_value,
                label='historical facet value',
            )
            rule = _FACET_VALUE_RULES.get((source_axis, source_value))
            if rule is not None:
                if rule.drop:
                    notes.append(
                        f'dropped historical facet `{source_axis}={source_value}`: {rule.reason}'
                    )
                    continue
                target_axis = rule.normalized_axis or target_axis
                target_value = rule.normalized_value or source_value
                notes.append(
                    'normalized historical facet `{0}={1}` -> `{2}={3}`: {4}'.format(
                        source_axis,
                        source_value,
                        target_axis,
                        target_value,
                        rule.reason,
                    )
                )
            else:
                target_value = source_value
                if target_axis != source_axis:
                    notes.append(
                        'normalized historical facet axis `{0}` -> `{1}`.'.format(
                            source_axis,
                            target_axis,
                        )
                    )
            bucket = normalized.setdefault(target_axis, [])
            if target_value not in bucket:
                bucket.append(target_value)
    return HistoricalFacetNormalization(
        mapping={axis: tuple(values) for axis, values in normalized.items()},
        notes=tuple(notes),
    )


def validate_history_normalization_policy(
    *,
    route_rules: Optional[Iterable[HistoricalRouteRule]] = None,
    facet_axis_aliases: Optional[Mapping[str, str]] = None,
    facet_value_rules: Optional[Mapping[Tuple[str, str], HistoricalFacetRule]] = None,
    live_capabilities: Optional[Iterable[str]] = None,
    facet_axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
) -> List[str]:
    """Validate tracked archived-history normalization rules.

    Args:
        route_rules (Optional[Iterable[HistoricalRouteRule]]): Value for `route_rules`.
        facet_axis_aliases (Optional[Mapping[str, str]]): Value for `facet_axis_aliases`.
        facet_value_rules (Optional[Mapping[Tuple[str, str], HistoricalFacetRule]]): Value for `facet_value_rules`.
        live_capabilities (Optional[Iterable[str]]): Value for `live_capabilities`.
        facet_axes (Optional[Mapping[str, Tuple[str, ...]]]): Value for `facet_axes`.

    Returns:
        List[str]: Computed result.
    """
    resolved_route_rules = tuple(route_rules or _ROUTE_RULES)
    resolved_axis_aliases = dict(facet_axis_aliases or _FACET_AXIS_ALIASES)
    resolved_facet_rules = dict(facet_value_rules or _FACET_VALUE_RULES)
    resolved_live_capabilities = set(live_capabilities or load_openspec_capability_profiles())
    resolved_facet_axes = dict(facet_axes or load_dynamic_facet_axes())
    issues: List[str] = []
    issues.extend(
        _validate_route_rules(
            resolved_route_rules,
            live_capabilities=resolved_live_capabilities,
        )
    )
    issues.extend(
        _validate_facet_axis_aliases(
            resolved_axis_aliases,
            facet_axes=resolved_facet_axes,
        )
    )
    issues.extend(
        _validate_facet_value_rules(
            resolved_facet_rules,
            facet_axes=resolved_facet_axes,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _load_policy() -> None:
    """Load and validate archived-history normalization policy.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    global _ROUTE_RULES  # noqa: PLW0603
    global _ROUTE_RULE_LOOKUP  # noqa: PLW0603
    global _FACET_AXIS_ALIASES  # noqa: PLW0603
    global _FACET_VALUE_RULES  # noqa: PLW0603
    if _ROUTE_RULES or _FACET_AXIS_ALIASES or _FACET_VALUE_RULES:
        return
    payload = load_toml_policy_strict(
        env_key=OPENSPEC_HISTORY_NORMALIZATION_ENV,
        default_rel=OPENSPEC_HISTORY_NORMALIZATION_DEFAULT_PATH,
    )
    route_rules = _normalize_route_rules(payload.get('route_rules'))
    facet_axis_aliases = _normalize_facet_axis_aliases(payload.get('facet_axis_aliases', {}))
    facet_value_rules = _normalize_facet_value_rules(payload.get('facet_value_rules', {}))
    issues = validate_history_normalization_policy(
        route_rules=route_rules,
        facet_axis_aliases=facet_axis_aliases,
        facet_value_rules=facet_value_rules,
    )
    if issues:
        message = '; '.join(sorted(issues))
        raise ValueError(f'OpenSpec history normalization policy is invalid: {message}')
    lookup: Dict[Tuple[str, Optional[str]], HistoricalRouteRule] = {}
    for rule in route_rules:
        lookup[(rule.legacy_capability, rule.legacy_via)] = rule
    _ROUTE_RULES = route_rules
    _ROUTE_RULE_LOOKUP = lookup
    _FACET_AXIS_ALIASES = facet_axis_aliases
    _FACET_VALUE_RULES = facet_value_rules


def _normalize_route_rules(payload: object) -> Tuple[HistoricalRouteRule, ...]:
    """Normalize route rules from raw TOML payload.

    Args:
        payload (object): Value for `payload`.

    Returns:
        Tuple[HistoricalRouteRule, ...]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(payload, dict):
        raise TypeError('OpenSpec history normalization policy must define a [route_rules] table')
    rules: List[HistoricalRouteRule] = []
    for raw_name, raw_body in payload.items():
        if not isinstance(raw_name, str):
            raise TypeError('OpenSpec history normalization route rule names must be strings')
        body = _require_toml_table(raw_body, label=f'route rule `{raw_name}`')
        legacy_capability = _normalize_token(
            body.get('legacy_capability'),
            label=f'route rule `{raw_name}` legacy_capability',
        )
        disposition = _normalize_token(
            body.get('disposition'),
            label=f'route rule `{raw_name}` disposition',
        )
        rules.append(
            HistoricalRouteRule(
                legacy_capability=legacy_capability,
                legacy_via=_optional_token(
                    body.get('legacy_via'),
                    label=f'route rule `{raw_name}` legacy_via',
                ),
                disposition=disposition,
                target_capability=_optional_token(
                    body.get('target_capability'),
                    label=f'route rule `{raw_name}` target_capability',
                ),
                candidate_capabilities=_string_tuple(
                    body.get('candidate_capabilities', []),
                    label=f'route rule `{raw_name}` candidate_capabilities',
                ),
                reason=_normalize_token(
                    body.get('reason'),
                    label=f'route rule `{raw_name}` reason',
                ),
            )
        )
    return tuple(rules)


def _normalize_facet_axis_aliases(payload: object) -> Dict[str, str]:
    """Normalize archived facet axis aliases.

    Args:
        payload (object): Value for `payload`.

    Returns:
        Dict[str, str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(payload, dict):
        raise TypeError(
            'OpenSpec history normalization policy facet_axis_aliases must be a TOML table'
        )
    aliases: Dict[str, str] = {}
    for raw_axis, raw_target in payload.items():
        axis = _normalize_token(raw_axis, label='facet axis alias source')
        target = _normalize_token(raw_target, label=f'facet axis alias `{axis}` target')
        aliases[axis] = target
    return aliases


def _normalize_facet_value_rules(
    payload: object,
) -> Dict[Tuple[str, str], HistoricalFacetRule]:
    """Normalize archived facet value rules.

    Args:
        payload (object): Value for `payload`.

    Returns:
        Dict[Tuple[str, str], HistoricalFacetRule]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(payload, dict):
        raise TypeError(
            'OpenSpec history normalization policy facet_value_rules must be a TOML table'
        )
    rules: Dict[Tuple[str, str], HistoricalFacetRule] = {}
    for raw_name, raw_body in payload.items():
        if not isinstance(raw_name, str):
            raise TypeError('OpenSpec history normalization facet rule names must be strings')
        body = _require_toml_table(raw_body, label=f'facet rule `{raw_name}`')
        axis = _normalize_token(body.get('axis'), label=f'facet rule `{raw_name}` axis')
        value = _normalize_token(body.get('value'), label=f'facet rule `{raw_name}` value')
        drop = bool(body.get('drop', False))
        rules[(axis, value)] = HistoricalFacetRule(
            axis=axis,
            value=value,
            reason=_normalize_token(body.get('reason'), label=f'facet rule `{raw_name}` reason'),
            normalized_axis=_optional_token(
                body.get('normalized_axis'),
                label=f'facet rule `{raw_name}` normalized_axis',
            ),
            normalized_value=_optional_token(
                body.get('normalized_value'),
                label=f'facet rule `{raw_name}` normalized_value',
            ),
            drop=drop,
        )
    return rules


def _normalize_token(value: object, *, label: str) -> str:
    """Return one required nonblank lowercase token.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
        ValueError: Raised when validation or execution fails.
    """
    if not isinstance(value, str):
        raise TypeError(f'OpenSpec history normalization {label} must be a string')
    token = value.strip().lower()
    if not token:
        raise ValueError(f'OpenSpec history normalization {label} must not be blank')
    return token


def _require_toml_table(value: object, *, label: str) -> Dict[str, object]:
    """Return one required TOML table payload.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(value, dict):
        message = f'OpenSpec history normalization {label} must be a TOML table'
        raise TypeError(message)
    return cast(Dict[str, object], value)


def _optional_token(value: object, *, label: str) -> Optional[str]:
    """Return one optional normalized token.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.

    Returns:
        Optional[str]: Computed result.
    """
    if value is None:
        return None
    return _normalize_token(value, label=label)


def _string_tuple(value: object, *, label: str) -> Tuple[str, ...]:
    """Normalize one ordered unique token list.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(value, list):
        raise TypeError(f'OpenSpec history normalization {label} must be a list')
    ordered: List[str] = []
    seen: Set[str] = set()
    for raw_item in value:
        item = _normalize_token(raw_item, label=f'{label} item')
        if item not in seen:
            ordered.append(item)
            seen.add(item)
    return tuple(ordered)


def _validate_route_rules(
    rules: Iterable[HistoricalRouteRule],
    *,
    live_capabilities: Set[str],
) -> List[str]:
    """Validate route-rule uniqueness and capability alignment.

    Args:
        rules (Iterable[HistoricalRouteRule]): Value for `rules`.
        live_capabilities (Set[str]): Value for `live_capabilities`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    seen: Set[Tuple[str, Optional[str]]] = set()
    for rule in rules:
        issues.extend(_validate_route_rule_uniqueness(rule, seen))
        issues.extend(
            _validate_route_rule_disposition(
                rule,
                live_capabilities=live_capabilities,
            )
        )
    return issues


def _validate_route_rule_uniqueness(
    rule: HistoricalRouteRule,
    seen: Set[Tuple[str, Optional[str]]],
) -> List[str]:
    """Return duplicate-route issues for one rule and update the seen set.

    Args:
        rule (HistoricalRouteRule): Value for `rule`.
        seen (Set[Tuple[str, Optional[str]]]): Value for `seen`.

    Returns:
        List[str]: Computed result.
    """
    key = (rule.legacy_capability, rule.legacy_via)
    if key not in seen:
        seen.add(key)
        return []
    return [
        'duplicate historical route rule for `{0}` via `{1}`'.format(
            rule.legacy_capability,
            rule.legacy_via or '',
        )
    ]


def _validate_route_rule_disposition(
    rule: HistoricalRouteRule,
    *,
    live_capabilities: Set[str],
) -> List[str]:
    """Return disposition-specific issues for one route rule.

    Args:
        rule (HistoricalRouteRule): Value for `rule`.
        live_capabilities (Set[str]): Value for `live_capabilities`.

    Returns:
        List[str]: Computed result.
    """
    if rule.disposition not in _ALLOWED_ROUTE_DISPOSITIONS:
        return [
            'historical route rule for `{0}` uses unknown disposition `{1}`'.format(
                rule.legacy_capability,
                rule.disposition,
            )
        ]
    if rule.disposition == HISTORICAL_ROUTE_NORMALIZE:
        return _validate_normalize_route_rule(rule, live_capabilities=live_capabilities)
    if rule.disposition == HISTORICAL_ROUTE_AMBIGUOUS:
        return _validate_ambiguous_route_rule(rule, live_capabilities=live_capabilities)
    return _validate_out_of_taxonomy_route_rule(rule)


def _validate_normalize_route_rule(
    rule: HistoricalRouteRule,
    *,
    live_capabilities: Set[str],
) -> List[str]:
    """Return issues for one normalize disposition rule.

    Args:
        rule (HistoricalRouteRule): Value for `rule`.
        live_capabilities (Set[str]): Value for `live_capabilities`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    if rule.target_capability is None:
        issues.append(
            'historical normalize rule for `{0}` must declare target_capability'.format(
                rule.legacy_capability
            )
        )
    elif rule.target_capability not in live_capabilities:
        issues.append(
            'historical normalize rule for `{0}` uses unknown target_capability `{1}`'.format(
                rule.legacy_capability,
                rule.target_capability,
            )
        )
    if rule.candidate_capabilities:
        issues.append(
            'historical normalize rule for `{0}` must not declare candidate_capabilities'.format(
                rule.legacy_capability
            )
        )
    return issues


def _validate_ambiguous_route_rule(
    rule: HistoricalRouteRule,
    *,
    live_capabilities: Set[str],
) -> List[str]:
    """Return issues for one ambiguous disposition rule.

    Args:
        rule (HistoricalRouteRule): Value for `rule`.
        live_capabilities (Set[str]): Value for `live_capabilities`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    if rule.target_capability is not None:
        issues.append(
            'historical ambiguous rule for `{0}` must not declare target_capability'.format(
                rule.legacy_capability
            )
        )
    if not rule.candidate_capabilities:
        issues.append(
            'historical ambiguous rule for `{0}` must declare candidate_capabilities'.format(
                rule.legacy_capability
            )
        )
    for candidate in rule.candidate_capabilities:
        if candidate not in live_capabilities:
            issues.append(
                'historical ambiguous rule for `{0}` uses unknown candidate capability `{1}`'.format(
                    rule.legacy_capability,
                    candidate,
                )
            )
    return issues


def _validate_out_of_taxonomy_route_rule(rule: HistoricalRouteRule) -> List[str]:
    """Return issues for one out-of-taxonomy disposition rule.

    Args:
        rule (HistoricalRouteRule): Value for `rule`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    if rule.target_capability is not None:
        issues.append(
            'historical out-of-taxonomy rule for `{0}` must not declare target_capability'.format(
                rule.legacy_capability
            )
        )
    if rule.candidate_capabilities:
        issues.append(
            'historical out-of-taxonomy rule for `{0}` must not declare candidate_capabilities'.format(
                rule.legacy_capability
            )
        )
    return issues


def _validate_facet_axis_aliases(
    aliases: Mapping[str, str],
    *,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Validate axis aliases against live facet axes.

    Args:
        aliases (Mapping[str, str]): Value for `aliases`.
        facet_axes (Mapping[str, Tuple[str, ...]]): Value for `facet_axes`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    allowed_axes = set(facet_axes)
    for axis, target in aliases.items():
        if target not in allowed_axes:
            issues.append(
                'historical facet axis alias `{0}` targets unknown axis `{1}`'.format(
                    axis,
                    target,
                )
            )
    return issues


def _validate_facet_value_rules(
    rules: Mapping[Tuple[str, str], HistoricalFacetRule],
    *,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Validate facet-value normalization rules.

    Args:
        rules (Mapping[Tuple[str, str], HistoricalFacetRule]): Value for `rules`.
        facet_axes (Mapping[str, Tuple[str, ...]]): Value for `facet_axes`.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    allowed_axes = set(facet_axes)
    for rule in rules.values():
        if rule.drop:
            if rule.normalized_axis is not None or rule.normalized_value is not None:
                issues.append(
                    'historical facet rule `{0}={1}` must not declare normalized axis or value when drop=true'.format(
                        rule.axis,
                        rule.value,
                    )
                )
            continue
        if rule.normalized_axis is None or rule.normalized_value is None:
            issues.append(
                'historical facet rule `{0}={1}` must declare normalized_axis and normalized_value'.format(
                    rule.axis,
                    rule.value,
                )
            )
            continue
        if rule.normalized_axis not in allowed_axes:
            issues.append(
                'historical facet rule `{0}={1}` targets unknown axis `{2}`'.format(
                    rule.axis,
                    rule.value,
                    rule.normalized_axis,
                )
            )
            continue
        allowed_values = set(facet_axes[rule.normalized_axis])
        if rule.normalized_value not in allowed_values:
            issues.append(
                'historical facet rule `{0}={1}` targets unknown value `{2}` for axis `{3}`'.format(
                    rule.axis,
                    rule.value,
                    rule.normalized_value,
                    rule.normalized_axis,
                )
            )
    return issues


# ============================================================================
# Module State
# ============================================================================

_ROUTE_RULES = ()  # type: Tuple[HistoricalRouteRule, ...]
_ROUTE_RULE_LOOKUP = {}  # type: Dict[Tuple[str, Optional[str]], HistoricalRouteRule]
_FACET_AXIS_ALIASES = {}  # type: Dict[str, str]
_FACET_VALUE_RULES = {}  # type: Dict[Tuple[str, str], HistoricalFacetRule]

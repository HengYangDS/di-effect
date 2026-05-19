"""Comparison helpers for config format-style checks.

Responsibility: compare scalar formatter settings against the tracked style policy.
Usage: import scalar comparison helpers from format-style submodules.
Boundary: pure value comparison only; no filesystem reads.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from di_effect_tooling.repo.config.format_style.engines.loading import bool_value
from di_effect_tooling.repo.config.format_style.engines.loading import int_value
from di_effect_tooling.repo.config.format_style.engines.loading import str_value

# ============================================================================
# Public API
# ============================================================================


def check_bool_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check boolean value equality between policy and formatter payloads."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=bool_value,
        reference_key=left_key,
    )


def check_int_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check integer value equality between policy and formatter payloads."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=int_value,
        reference_key=left_key,
    )


def check_str_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    section: str = 'toml',
) -> None:
    """Check string value equality between policy and formatter payloads."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=str_value,
        reference_key=f'{section}.{left_key}',
    )


def check_taplo_newline_mode(issues: list, style_global: dict, taplo_formatting: dict) -> None:
    """Check Taplo newline mode against global format-style policy."""
    newline = str_value(style_global, 'newline')
    taplo_crlf = bool_value(taplo_formatting, 'crlf')
    if newline is None or taplo_crlf is None:
        return
    expected_crlf = newline.lower() == 'crlf'
    if taplo_crlf != expected_crlf:
        issues.append('taplo crlf must match .config/lint/toml/format-style.toml [global.newline]')


# ============================================================================
# Private Helpers
# ============================================================================


def _check_scalar_match(
    issues: list,
    *,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    value_extractor: Callable[[dict, str], object],
    reference_key: str,
) -> None:
    left_value = value_extractor(left, left_key)
    right_value = value_extractor(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match .config/lint/toml/format-style.toml [{reference_key}]')

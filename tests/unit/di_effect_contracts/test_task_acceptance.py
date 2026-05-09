"""Tests for ``di_effect_contracts.repo.tasks.acceptance``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.tasks.acceptance import normalize_task_acceptance_rows
from di_effect_contracts.repo.tasks.acceptance import parse_task_acceptance_input

# ============================================================================
# Tests
# ============================================================================


def test_normalize_task_acceptance_rows_strips_and_deduplicates() -> None:
    assert normalize_task_acceptance_rows([' Tests pass ', '', 'Tests pass', 'Lint clean']) == [
        'Tests pass',
        'Lint clean',
    ]
    assert normalize_task_acceptance_rows(' Ship it ') == ['Ship it']


def test_normalize_task_acceptance_rows_rejects_non_row_scalars() -> None:
    assert normalize_task_acceptance_rows(None) == []
    assert normalize_task_acceptance_rows(42) == []


def test_parse_task_acceptance_input_splits_shorthand_rows() -> None:
    assert parse_task_acceptance_input(['Tests pass, Lint clean', 'Docs updated\nTests pass']) == [
        'Tests pass',
        'Lint clean',
        'Docs updated',
    ]


def test_parse_task_acceptance_input_coerces_non_string_scalars() -> None:
    assert parse_task_acceptance_input(None) == []
    assert parse_task_acceptance_input(42) == ['42']

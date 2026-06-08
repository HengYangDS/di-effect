"""Tests for repository quality entrypoint parity."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import yaml

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.justfile.parsing import parse_justfile_recipes
from di_effect_tooling.runtime.shape import mapping_or_empty
from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _dev_requirement_exact_pin(root: Path, *, package: str) -> str:
    payload = load_toml_mapping(root / 'pyproject.toml', encoding='utf-8')
    tool = mapping_or_empty(payload.get('tool'))
    di_effect = mapping_or_empty(tool.get('di_effect'))
    dev_requirements = mapping_or_empty(di_effect.get('dev_requirements'))
    markers = mapping_or_empty(dev_requirements.get('markers'))
    prefix = f'{package}=='

    for requirements in markers.values():
        if not isinstance(requirements, list):
            continue
        for requirement in requirements:
            if isinstance(requirement, str) and requirement.startswith(prefix):
                return requirement.removeprefix(prefix)
    raise AssertionError(f'missing exact dev requirement pin for {package}')


def _pre_commit_repo(path: Path, *, url: str) -> dict:
    payload = yaml.safe_load(path.read_text(encoding='utf-8'))
    repos = payload.get('repos')
    if not isinstance(repos, list):
        raise TypeError(f'{path}: pre-commit repos must be a list')
    for repo in repos:
        if isinstance(repo, dict) and repo.get('repo') == url:
            return repo
    raise AssertionError(f'{path}: missing pre-commit repo {url}')


def _ruff_lint_extend_select(root: Path) -> tuple[str, ...]:
    payload = load_toml_mapping(root / 'pyproject.toml', encoding='utf-8')
    tool = mapping_or_empty(payload.get('tool'))
    ruff = mapping_or_empty(tool.get('ruff'))
    lint = mapping_or_empty(ruff.get('lint'))
    rules = lint.get('extend-select')
    if not isinstance(rules, list) or not all(isinstance(rule, str) for rule in rules):
        raise AssertionError('tool.ruff.lint.extend-select must be a string list')
    return tuple(rule for rule in rules if isinstance(rule, str))


def _ruff_lint_select(root: Path) -> tuple[str, ...]:
    payload = load_toml_mapping(root / 'pyproject.toml', encoding='utf-8')
    tool = mapping_or_empty(payload.get('tool'))
    ruff = mapping_or_empty(tool.get('ruff'))
    lint = mapping_or_empty(ruff.get('lint'))
    rules = lint.get('select')
    if not isinstance(rules, list) or not all(isinstance(rule, str) for rule in rules):
        raise AssertionError('tool.ruff.lint.select must be a string list')
    return tuple(rule for rule in rules if isinstance(rule, str))


def _ruff_lint_table(root: Path, name: str) -> dict[str, object]:
    payload = load_toml_mapping(root / 'pyproject.toml', encoding='utf-8')
    tool = mapping_or_empty(payload.get('tool'))
    ruff = mapping_or_empty(tool.get('ruff'))
    lint = mapping_or_empty(ruff.get('lint'))
    return mapping_or_empty(lint.get(name))


# ============================================================================
# Tests
# ============================================================================


def test_justfile_mypy_quality_recipes_use_no_daemon() -> None:
    recipes = parse_justfile_recipes((repository_root() / 'justfile').read_text(encoding='utf-8'))

    for recipe_name in ('lint', 'type-check'):
        commands = recipes[recipe_name]
        assert (
            'just docker-gate-exec args="di-effect repo check quality mypy --no-daemon"' in commands
        )
        assert 'just docker-gate-exec args="di-effect repo check quality mypy"' not in commands


def test_pre_commit_ruff_rev_matches_dev_requirement_pin() -> None:
    root = repository_root()
    expected_version = _dev_requirement_exact_pin(root, package='ruff')

    for rel_path in ('.pre-commit-config.yaml', '.pre-commit-fast.yaml'):
        repo = _pre_commit_repo(root / rel_path, url='https://github.com/astral-sh/ruff-pre-commit')
        assert repo['rev'] == f'v{expected_version}'


def test_ruff_lint_explicitly_checks_suppression_hygiene_rules() -> None:
    root = repository_root()

    expected = {
        'RUF100',
        'RUF101',
        'RUF102',
        'RUF103',
        'RUF104',
    }

    assert expected <= set(_ruff_lint_extend_select(root))


def test_ruff_lint_enables_clean_exact_rules() -> None:
    root = repository_root()
    expected = {
        'COM818',
        'FLY002',
        'INP001',
        'PERF101',
        'PERF102',
        'PERF203',
        'PERF401',
        'PERF402',
        'PERF403',
        'TC001',
        'TC002',
        'TC003',
        'TC004',
        'TC005',
        'TC006',
        'TC007',
        'TC008',
        'TC010',
    }

    assert expected <= set(_ruff_lint_extend_select(root))


def test_ruff_select_enables_expanded_rule_families() -> None:
    root = repository_root()

    expected = {
        'AIR',
        'ANN',
        'ASYNC',
        'CPY',
        'DJ',
        'DOC',
        'EXE',
        'FA',
        'FAST',
        'FURB',
        'FIX',
        'G',
        'ICN',
        'INT',
        'LOG',
        'NPY',
        'PD',
        'PTH',
        'PYI',
        'Q',
        'SLOT',
        'TD',
        'YTT',
    }

    assert expected <= set(_ruff_lint_select(root))


def test_ruff_quote_rules_match_formatter_quote_style() -> None:
    root = repository_root()

    assert _ruff_lint_table(root, 'flake8-quotes').get('inline-quotes') == 'single'

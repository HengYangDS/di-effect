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

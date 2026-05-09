"""Tests for core projection model, mapping, and execution helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from di_effect_core.normalize.projection.execution import apply_projection
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.execution import project_mapping_list
from di_effect_core.normalize.projection.execution import projection_empty
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.booleans import bool_token
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root for layout assertions."""
    for parent in Path(__file__).resolve().parents:
        if (parent / 'packages').is_dir() and (parent / 'tests').is_dir():
            return parent
    raise AssertionError('repository root not found')


# ============================================================================
# Tests
# ============================================================================


def test_projection_fields_project_fallback_sources_and_defaults() -> None:
    payload = project_mapping(
        {'legacy_name': ' Ada ', 'enabled': False, 'count': 0},
        (
            projection_field('name', ('name', 'legacy_name'), normalizer=text_token),
            projection_field('enabled', normalizer=bool_token, default=True),
            projection_field('count', normalizer=int, default=7),
            projection_field('missing', normalizer=text_token, default=' fallback '),
        ),
    )

    assert payload == {
        'name': 'Ada',
        'enabled': False,
        'count': 0,
        'missing': 'fallback',
    }


def test_projection_fields_support_callable_sources_and_empty_omission() -> None:
    payload = project_mapping(
        {'first': ' Ada ', 'last': ' Lovelace ', 'empty': '  ', 'zero': 0},
        (
            projection_field(
                'full_name',
                lambda source: '{} {}'.format(source.get('first'), source.get('last')),
                normalizer=collapsed_text_token,
            ),
            projection_field('empty', normalizer=text_token, omit_empty=True),
            projection_field('zero', normalizer=int, omit_empty=True),
        ),
    )

    assert payload == {'full_name': 'Ada Lovelace', 'zero': 0}


def test_apply_projection_mutates_target_and_optional_empty_rules() -> None:
    target = {'keep': 'value'}

    apply_projection(
        target,
        {'name': ' Ada ', 'items': [], 'false': False},
        (
            projection_field('name', normalizer=text_token),
            projection_field('items'),
            projection_field('false', normalizer=bool),
        ),
        omit_empty=True,
    )

    assert target == {'keep': 'value', 'name': 'Ada', 'false': False}
    assert projection_empty('')
    assert projection_empty([])
    assert not projection_empty(False)


def test_projection_helpers_normalize_mapping_rows_and_field_groups() -> None:
    assert mapping_payload({'name': ' demo '}) == {'name': ' demo '}
    assert mapping_payload(['not', 'mapping']) == {}
    assert mapping_list([{'name': ' a '}, {}, ('ignored',)]) == [{'name': ' a '}, {}]
    fields = (
        *projection_fields(('name', 'kind'), normalizer=text_token, default=''),
        projection_field('count', normalizer=non_negative_int_token, default=0),
    )

    assert project_mapping_list(
        [
            {'name': ' alpha ', 'kind': ' task ', 'count': '3'},
            {},
            {'name': 'beta', 'count': '-1'},
            ['ignored'],
        ],
        fields,
    ) == [
        {'name': 'alpha', 'kind': 'task', 'count': 3},
        {'name': 'beta', 'kind': '', 'count': 0},
    ]


def test_projection_namespace_stays_semantic_package_without_root_facade() -> None:
    root = _repo_root()
    old_aggregate_module = root.joinpath(
        'packages',
        'di-effect-core',
        'src',
        'di_effect_core',
        'normalize',
        'projection.py',
    )
    boundary = root.joinpath(
        'packages',
        'di-effect-core',
        'src',
        'di_effect_core',
        'normalize',
        'projection',
        '__init__.py',
    )

    assert not old_aggregate_module.exists()
    body = ast.parse(boundary.read_text(encoding='utf-8'), filename=boundary.as_posix()).body
    assert len(body) == 1
    assert isinstance(body[0], ast.Expr)
    assert isinstance(body[0].value, ast.Constant)
    assert isinstance(body[0].value.value, str)

    forbidden_import = 'from di_effect_core.normalize.projection' + ' import'
    offenders = []
    this_file = Path(__file__).resolve()
    for base in ('packages', 'tests'):
        for path in root.joinpath(base).rglob('*.py'):
            if path.resolve() == this_file:
                continue
            if forbidden_import in path.read_text(encoding='utf-8'):
                offenders.append(path.relative_to(root).as_posix())

    assert offenders == []

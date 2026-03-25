"""Tests for di_effect_tooling.repo.openspec_dynamic_facets."""

from di_effect_tooling.repo import openspec_dynamic_facets as module


def test_parse_dynamic_facet_metadata_keeps_unique_ordered_values() -> None:
    metadata = (
        'facet:surface=docs,mcp,docs; '
        'facet:execution=host,container,host; '
        'facet:authority=official,repo-local,official'
    )

    parsed = module.parse_dynamic_facet_metadata(metadata)

    assert parsed == {
        'surface': ('docs', 'mcp'),
        'execution': ('host', 'container'),
        'authority': ('official', 'repo-local'),
    }


def test_validate_dynamic_facet_mapping_rejects_unsupported_remote_execution() -> None:
    issues = module.validate_dynamic_facet_mapping(
        {'execution': ('remote',)},
        axes={'execution': ('host', 'container')},
    )

    assert issues == [
        'unknown dynamic facet value `remote` for axis `execution` (allowed: host, container)'
    ]


def test_validate_dynamic_facet_axes_rejects_surface_execution_overlap() -> None:
    issues = module.validate_dynamic_facet_axes(
        {
            'lifecycle': ('validation',),
            'surface': ('cli', 'docker'),
            'execution': ('host', 'container'),
            'consumer': ('agent',),
            'authority': ('repo-local',),
        }
    )

    assert issues == ['dynamic facet axis `surface` must not use execution token `docker`']


def test_repo_dynamic_facet_registry_uses_execution_axis(monkeypatch) -> None:
    monkeypatch.setattr(module, '_DYNAMIC_FACET_AXES', {})

    axes = module.load_dynamic_facet_axes()

    assert axes['execution'] == ('host', 'container')
    assert 'docker' not in axes['surface']
    assert axes['authority'] == ('official', 'repo-local', 'derived')

"""Tests for taxonomy rendering owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering as rendering_module
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import CapabilityOverview
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_OVERVIEW_END,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_README_PATH,
)
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_extract_generated_taxonomy_overview_returns_trimmed_body() -> None:
    text = (
        '# Specs\n\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
        + '\n\nbody\n\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_END
        + '\n'
    )

    assert rendering_module.extract_generated_taxonomy_overview(text) == 'body'


def test_replace_generated_taxonomy_overview_requires_markers() -> None:
    try:
        rendering_module.replace_generated_taxonomy_overview('# Specs\n', 'new')
    except ValueError as exc:
        assert str(exc) == (
            f'{OPENSPEC_TAXONOMY_README_PATH.as_posix()}: missing generated taxonomy '
            'overview markers.'
        )
    else:
        raise AssertionError('replace_generated_taxonomy_overview should require markers')


def test_render_live_taxonomy_overview_renders_all_projection_sections(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = (
        CapabilityOverview(capability='change-lifecycle', purpose='Keep lifecycle routing stable.'),
    )
    projection_calls = []

    monkeypatch.setattr(
        rendering_module,
        'read_live_capability_overview',
        lambda root, require_profile_alignment=True: rows,
    )
    monkeypatch.setattr(
        rendering_module,
        'load_dynamic_facet_catalog',
        lambda: {
            'surface': TestNamespace(
                description='Target surface | audience.',
                values=('docs', 'policy'),
            )
        },
    )
    monkeypatch.setattr(
        rendering_module,
        '_render_taxonomy_projection',
        lambda projection_rows, *, facet_catalog: (
            projection_calls.append((projection_rows, facet_catalog)) or 'projection body\n'
        ),
    )
    monkeypatch.setattr(
        rendering_module,
        'resolve_mdformat_config_dir',
        lambda root: root / '.config',
    )

    def _fake_format_markdown(path: Path, content: str, *, config_dir: Path) -> str:
        assert path == tmp_path / OPENSPEC_TAXONOMY_README_PATH
        assert config_dir == tmp_path / '.config'
        assert content == 'projection body\n'
        return content

    monkeypatch.setattr(rendering_module, 'format_markdown', _fake_format_markdown)

    rendered = rendering_module.render_live_taxonomy_overview(
        tmp_path,
        require_profile_alignment=False,
    )

    assert rendered == 'projection body\n'
    assert projection_calls == [
        (
            rows,
            {
                'surface': TestNamespace(
                    description='Target surface | audience.',
                    values=('docs', 'policy'),
                )
            },
        )
    ]


def test_render_live_taxonomy_overview_wraps_markdown_normalization_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        rendering_module,
        'read_live_capability_overview',
        lambda root, require_profile_alignment=True: (),
    )
    monkeypatch.setattr(rendering_module, 'load_dynamic_facet_catalog', dict)
    monkeypatch.setattr(
        rendering_module,
        'resolve_mdformat_config_dir',
        lambda root: root / '.config',
    )

    def _raise(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN002, ANN003
        raise RuntimeError('mdformat unavailable')

    monkeypatch.setattr(rendering_module, 'format_markdown', _raise)

    try:
        rendering_module.render_live_taxonomy_overview(tmp_path)
    except ValueError as exc:
        assert str(exc) == (
            'Failed to normalize OpenSpec taxonomy overview markdown: mdformat unavailable'
        )
    else:
        raise AssertionError('render_live_taxonomy_overview should wrap mdformat failures')


def test_render_taxonomy_projection_renders_capability_and_facet_sections() -> None:
    rows = (
        CapabilityOverview(
            capability='change-lifecycle',
            purpose='Keep lifecycle routing stable.',
            family='spec-governance',
            family_description='Owns lifecycle | governance.',
            owner_object='openspec-change-folders',
            primary_invariant='Archive transitions remain explicit.',
            routing_question='When is a change required?',
            decision_axes=('lifecycle', 'surface'),
            recommended_facets={
                'authority': ('repo-local',),
                'surface': ('docs', 'policy'),
            },
        ),
        CapabilityOverview(
            capability='taxonomy-drift',
            purpose='Detect missing taxonomy alignment.',
        ),
    )

    rendered = rendering_module._render_taxonomy_projection(  # noqa: SLF001
        rows,
        facet_catalog={
            'surface': TestNamespace(
                description='Target surface | audience.',
                values=('docs', 'policy'),
            )
        },
    )

    assert '### Family Catalog' in rendered
    assert '### Capability Catalog' in rendered
    assert '### Routing Questions' in rendered
    assert '### Decision Axis Catalog' in rendered
    assert '### Decision Axes' in rendered
    assert '### Recommended Facets' in rendered
    assert '| `spec-governance` | Owns lifecycle \\| governance. | `change-lifecycle` |' in rendered
    assert (
        '| `change-lifecycle` | `spec-governance` | `openspec-change-folders` | '
        'Archive transitions remain explicit. | Keep lifecycle routing stable. |'
    ) in rendered
    assert '- `taxonomy-drift`: No tracked routing question.' in rendered
    assert '| `surface` | Target surface \\| audience. | `docs`, `policy` |' in rendered
    assert '- `change-lifecycle`: `lifecycle`, `surface`' in rendered
    assert '- `taxonomy-drift`: none' in rendered
    assert '- `change-lifecycle`: `authority=repo-local`; `surface=docs,policy`' in rendered

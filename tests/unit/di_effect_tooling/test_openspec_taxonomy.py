"""Tests for di_effect_tooling.repo.openspec_taxonomy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo import openspec_taxonomy as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(
    tmp_path: Path,
    *,
    capability: str,
    primary_invariant: str,
    routing_question: str,
    subcapabilities: tuple[str, ...],
) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    rows = '\n'.join('| `{0}` | x | y |'.format(name) for name in subcapabilities)
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'design.md',
        '# Boundary\n\n'
        '## Role\nx\n\n---\n\n'
        '## Primary Invariant\n{0}\n\n---\n\n'
        '## Routing Question\n{1}\n\n---\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '{2}\n\n---\n\n'
        '## Excludes\nx\n\n---\n\n'
        '## Promotion Guidance\nx\n\n---\n\n'
        '## Merge Guidance\nx\n'.format(
            primary_invariant,
            routing_question,
            rows,
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_read_live_capability_overview_returns_ordered_rows(tmp_path: Path) -> None:
    _write_live_capability(
        tmp_path,
        capability='quality',
        primary_invariant='quality proof semantics',
        routing_question='Is the main rule about proof?',
        subcapabilities=('proof-baseline', 'openspec-validation'),
    )
    _write_live_capability(
        tmp_path,
        capability='governance',
        primary_invariant='workflow ownership semantics',
        routing_question='Is the main rule about ownership?',
        subcapabilities=('change-lifecycle', 'taxonomy-governance'),
    )

    rows = module.read_live_capability_overview(tmp_path)

    assert [row.capability for row in rows] == ['governance', 'quality']
    assert rows[0].primary_invariant == 'workflow ownership semantics'
    assert rows[0].routing_question == 'Is the main rule about ownership?'
    assert rows[0].subcapabilities == ('change-lifecycle', 'taxonomy-governance')


def test_render_live_taxonomy_overview_renders_markdown_table(tmp_path: Path) -> None:
    _write_live_capability(
        tmp_path,
        capability='governance',
        primary_invariant='workflow ownership semantics',
        routing_question='Is the main rule about ownership?',
        subcapabilities=('change-lifecycle', 'taxonomy-governance'),
    )

    rendered = module.render_live_taxonomy_overview(tmp_path)

    assert rendered.startswith('| Capability | Primary Invariant | Routing Question |')
    assert '`governance`' in rendered
    assert '`change-lifecycle`' in rendered


def test_replace_generated_taxonomy_overview_rewrites_only_marked_block() -> None:
    original = '\n'.join(
        [
            '# Specs',
            '',
            module.OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
            'old',
            module.OPENSPEC_TAXONOMY_OVERVIEW_END,
            '',
            'after',
            '',
        ]
    )

    updated = module.replace_generated_taxonomy_overview(original, 'new block')

    assert 'new block' in updated
    assert 'old' not in updated
    assert updated.startswith('# Specs')
    assert updated.rstrip().endswith('after')

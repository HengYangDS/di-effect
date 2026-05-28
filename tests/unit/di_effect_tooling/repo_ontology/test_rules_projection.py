"""Tests for rules-root RepoOS ontology projections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.repo_ontology.rules_projection as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _ontology() -> TestNamespace:
    return TestNamespace(
        surface_roles=(
            TestNamespace(path='rules'),
            TestNamespace(path='docs'),
        ),
        surface_coverages=(
            TestNamespace(
                surface_path='rules',
                subject='repo.kernel',
                contracts=('rules/README.md', '.config/tooling/repo/agent_guide_contract.toml'),
                transition='rule interface edit -> guide contract check',
                evidence=('di-effect control-plane check guide',),
                stop='parallel rule truth',
            ),
            TestNamespace(
                surface_path='docs',
                subject='repo.docs',
                contracts=('docs/README.md',),
                transition='doc edit -> docs gate',
                evidence=('di-effect docs check fast',),
                stop='docs drift',
            ),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_surface_coverage_rows_follow_surface_role_order() -> None:
    rows = module.surface_coverage_rows(_ontology())

    assert rows == (
        (
            'rules',
            'repo.kernel',
            'rules/README.md; .config/tooling/repo/agent_guide_contract.toml',
            'rule interface edit -> guide contract check',
            'di-effect control-plane check guide',
            'parallel rule truth',
        ),
        (
            'docs',
            'repo.docs',
            'docs/README.md',
            'doc edit -> docs gate',
            'di-effect docs check fast',
            'docs drift',
        ),
    )


def test_replace_surface_coverage_matrix_rewrites_only_marked_block() -> None:
    text = (
        '# Rules System\n\n'
        'Intro.\n\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| stale |\n'
        '<!-- repoos:surface-coverage:end -->\n\n'
        'Tail.\n'
    )
    replacement = (
        '<!-- repoos:surface-coverage:start -->\n'
        '| Surface | Subject |\n'
        '| --- | --- |\n'
        '| rules | repo.kernel |\n'
        '<!-- repoos:surface-coverage:end -->'
    )

    rendered = module.replace_surface_coverage_matrix(text, replacement)

    assert '| stale |' not in rendered
    assert '| rules | repo.kernel |' in rendered
    assert rendered.startswith('# Rules System\n\nIntro.\n\n')
    assert rendered.endswith('\n\nTail.\n')


def test_build_rules_root_document_returns_none_when_rules_root_is_absent(tmp_path: Path) -> None:
    assert module.build_rules_root_surface_coverage_document(tmp_path) is None


def test_build_rules_root_document_uses_repo_ontology(tmp_path: Path) -> None:
    rules_path = tmp_path / module.RULES_ROOT_PATH
    rules_path.parent.mkdir(parents=True)
    rules_path.write_text(
        '# Rules System\n\n'
        '## Coverage Contract\n\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| stale |\n'
        '<!-- repoos:surface-coverage:end -->\n',
        encoding='utf-8',
    )

    with patch.object(module, 'load_repo_ontology_strict', return_value=_ontology()):
        rendered = module.build_rules_root_surface_coverage_document(tmp_path)

    assert rendered is not None
    assert '| rules | repo.kernel |' in rendered
    assert '| docs | repo.docs |' in rendered
    assert '| stale |' not in rendered

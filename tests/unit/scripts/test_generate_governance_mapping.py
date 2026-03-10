"""Tests for scripts.generate.generate_governance_mapping."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.generate import generate_governance_mapping as module

# ============================================================================
# Tests
# ============================================================================


def test_expected_paths_for_section_governance_include_checker():
    expected = module._expected_paths_for_policy('section_governance.toml')  # noqa: SLF001
    assert 'scripts/checks/check_section_governance.py' in expected


def test_collect_references_matches_file_and_rel_policy_tokens():
    refs = module._collect_references(  # noqa: SLF001
        'doc_metrics.toml',
        sources={
            'scripts/checks/check_doc_metrics.py': 'DOC_METRICS_POLICY_DEFAULT_PATH = Path(".config/tooling/repo/doc_metrics.toml")',
            'scripts/checks/check_other.py': 'x = "unrelated"',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py': 'DOC_METRICS_POLICY_DEFAULT_PATH = Path(".config/tooling/repo/doc_metrics.toml")',
        },
    )
    assert refs == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py',
        'scripts/checks/check_doc_metrics.py',
    ]


def test_render_markdown_includes_policy_matrix():
    markdown = module._render_markdown(  # noqa: SLF001
        {
            'generated_at_utc': '2026-03-05T00:00:00+00:00',
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100.0,
                'policies_with_checks': 1,
                'policies_with_policy_modules': 1,
            },
            'policies': [
                {
                    'policy_file': 'doc_metrics.toml',
                    'label': 'doc metrics policy',
                    'reference_count': 2,
                    'has_check': True,
                    'has_policy_module': True,
                    'references': ['scripts/checks/check_doc_metrics.py'],
                    'missing_expected_refs': [],
                }
            ],
        }
    )
    assert '| `doc_metrics.toml` | doc metrics policy | 2 | yes | yes | ok |' in markdown


def test_format_markdown_output_uses_repo_profile(monkeypatch):
    root = Path('/repo')
    captured = {}

    def _resolve(path: Path):  # noqa: ANN202
        captured['resolve'] = path
        return path / '.config/lint/markdown'

    def _format(path: Path, content: str, *, config_dir: Path):  # noqa: ANN202
        captured['path'] = path
        captured['content'] = content
        captured['config_dir'] = config_dir
        return 'formatted\n'

    monkeypatch.setattr(module, 'resolve_mdformat_config_dir', _resolve)
    monkeypatch.setattr(module, 'format_markdown', _format)

    result = module._format_markdown_output(  # noqa: SLF001
        'raw\n',
        root=root,
        output_md=Path('docs/_generated/governance_mapping.md'),
    )

    assert result == 'formatted\n'
    assert captured == {
        'resolve': root,
        'path': root / 'docs/_generated/governance_mapping.md',
        'content': 'raw\n',
        'config_dir': root / '.config/lint/markdown',
    }

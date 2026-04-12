"""Tests for scripts.generate.generate_governance_mapping."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.generate import generate_governance_mapping as module
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_expected_paths_for_section_governance_include_checker():
    expected = module._expected_paths_for_policy('section_governance.toml')  # noqa: SLF001
    assert 'scripts/checks/check_section_governance.py' in expected
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/policy.py'
        in expected
    )
    assert expected.count('scripts/checks/check_section_governance.py') == 1


def test_is_policy_module_path_accepts_subpackage_policy_module():
    assert (
        module._is_policy_module_path(  # noqa: SLF001
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/policy.py'
        )
        is True
    )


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
                'policies_with_enforcement_surfaces': 1,
                'policies_with_explicit_refs': 1,
                'policies_with_structural_refs': 0,
                'module_only_policies': 0,
            },
            'policies': [
                {
                    'policy_file': 'doc_metrics.toml',
                    'label': 'doc metrics policy',
                    'reference_count': 2,
                    'has_check': True,
                    'has_policy_module': True,
                    'status': 'ok',
                    'references': ['scripts/checks/check_doc_metrics.py'],
                    'explicit_references': ['scripts/checks/check_doc_metrics.py'],
                    'structural_references': [],
                    'missing_expected_refs': [],
                }
            ],
        }
    )
    assert '| `doc_metrics.toml` | doc metrics policy | 2 | yes | yes | ok |' in markdown
    assert '- **Last Updated**:' not in markdown
    assert '- Generated at (UTC):' not in markdown
    assert '- Policies with enforcement surfaces: 1' in markdown
    assert '- Explicit refs:' in markdown


def test_check_artifacts_detects_legacy_generated_timestamp_line(tmp_path):
    payload = {
        'generated_at_utc': '2026-03-05T00:00:00+00:00',
        'summary': {
            'total_policies': 1,
            'mapping_coverage_pct': 100.0,
            'policies_with_checks': 1,
            'policies_with_policy_modules': 1,
            'policies_with_enforcement_surfaces': 1,
            'policies_with_explicit_refs': 1,
            'policies_with_structural_refs': 0,
            'module_only_policies': 0,
        },
        'policies': [],
    }
    markdown = module._render_markdown(payload)  # noqa: SLF001
    output_json = tmp_path / 'mapping.json'
    output_md = tmp_path / 'mapping.md'
    docs_output = tmp_path / 'mapping.docs.md'

    write_json_mapping_file(output_json, {}, indent=None)
    output_md.write_text(
        markdown.replace(
            '- Total policies: 1',
            '- Generated at (UTC): 2026-03-05T00:00:00+00:00\n- Total policies: 1',
        ),
        encoding='utf-8',
    )
    docs_output.write_text(markdown, encoding='utf-8')

    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            docs_output=docs_output,
        )
        == 1
    )


def test_build_payload_promotes_existing_expected_paths_to_structural_refs(tmp_path, monkeypatch):
    monkeypatch.setattr(
        module,
        'TOOLING_REPO_REQUIRED_FILES',
        [('cli_framework.toml', 'cli framework policy')],
    )
    monkeypatch.setattr(
        module,
        '_expected_paths_for_policy',
        lambda _policy_file: ('check.py', 'policy.py'),
    )
    monkeypatch.setattr(module, '_is_policy_check_path', lambda path: path == 'check.py')
    monkeypatch.setattr(module, '_is_policy_module_path', lambda path: path == 'policy.py')
    check_path = tmp_path / 'check.py'
    module_path = tmp_path / 'policy.py'
    check_path.write_text('print("ok")\n', encoding='utf-8')
    module_path.write_text('POLICY = True\n', encoding='utf-8')

    payload = module._build_payload(tmp_path)  # noqa: SLF001

    assert payload['summary']['policies_with_checks'] == 1
    assert payload['summary']['policies_with_policy_modules'] == 1
    assert payload['summary']['policies_with_enforcement_surfaces'] == 1
    assert payload['summary']['policies_with_structural_refs'] == 1
    item = payload['policies'][0]
    assert item['explicit_references'] == []
    assert item['structural_references'] == ['check.py', 'policy.py']
    assert item['has_check'] is True
    assert item['has_policy_module'] is True
    assert item['status'] == 'ok'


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


def test_run_check_mode_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    output_json = tmp_path / 'docs' / '_generated' / 'governance_mapping.json'
    output_md = tmp_path / 'var' / 'reports' / 'governance_mapping.md'
    docs_output = tmp_path / 'docs' / '_generated' / 'governance_mapping.md'
    for path in (output_json, output_md, docs_output):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('cached\n', encoding='utf-8')
    messages = []
    cache_key = module._cache_key(output_json, output_md, docs_output)  # noqa: SLF001

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_compute_fingerprint', lambda _root: 'abc')
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {
            cache_key: {
                'fingerprint': 'abc',
                'outputs': module._compute_output_fingerprints(  # noqa: SLF001
                    [output_json, output_md, docs_output]
                ),
            }
        },
    )
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_build_payload',
        lambda _root: (_ for _ in ()).throw(AssertionError('_build_payload should not run')),
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            output=output_json.relative_to(tmp_path),
            output_md=output_md.relative_to(tmp_path),
            docs_output=docs_output.relative_to(tmp_path),
            check=True,
        )
    )

    assert code == 0
    assert messages == ['Governance mapping skipped: cache hit.']


def test_run_check_mode_only_caches_success(monkeypatch, tmp_path: Path):
    output_json = tmp_path / 'docs' / '_generated' / 'governance_mapping.json'
    output_md = tmp_path / 'var' / 'reports' / 'governance_mapping.md'
    docs_output = tmp_path / 'docs' / '_generated' / 'governance_mapping.md'
    payload = {'generated_at_utc': '2026-04-01T00:00:00+00:00', 'summary': {}, 'policies': []}
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_compute_fingerprint', lambda _root: 'abc')
    monkeypatch.setattr(module, '_build_payload', lambda _root: payload)
    monkeypatch.setattr(module, '_render_markdown', lambda _payload: '# Governance Mapping\n')
    monkeypatch.setattr(module, '_format_markdown_output', lambda markdown, **kwargs: markdown)
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))

    def _fake_check(**kwargs):  # noqa: ANN001
        output_json.parent.mkdir(parents=True, exist_ok=True)
        write_json_mapping_file(output_json, {'summary': {}}, indent=None)
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text('# Governance Mapping\n', encoding='utf-8')
        docs_output.parent.mkdir(parents=True, exist_ok=True)
        docs_output.write_text('# Governance Mapping\n', encoding='utf-8')
        return 1

    monkeypatch.setattr(module, '_check_artifacts', _fake_check)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            output=output_json.relative_to(tmp_path),
            output_md=output_md.relative_to(tmp_path),
            docs_output=docs_output.relative_to(tmp_path),
            check=True,
        )
    )

    assert code == 1
    assert saved == []

    monkeypatch.setattr(module, '_check_artifacts', lambda **kwargs: 0)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            output=output_json.relative_to(tmp_path),
            output_md=output_md.relative_to(tmp_path),
            docs_output=docs_output.relative_to(tmp_path),
            check=True,
        )
    )

    assert code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key(output_json, output_md, docs_output)] == {  # noqa: SLF001
        'fingerprint': 'abc',
        'outputs': module._compute_output_fingerprints([output_json, output_md, docs_output]),  # noqa: SLF001
    }

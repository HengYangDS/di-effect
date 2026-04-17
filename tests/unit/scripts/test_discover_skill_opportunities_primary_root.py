"""Regression coverage for nested skill-discovery roots without checkout markers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import discover_skill_opportunities
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_build_report_ignores_primary_report_history_for_nested_non_checkout_root(
    tmp_path,
    monkeypatch,
):
    checkout_root = tmp_path / 'checkout'
    checkout_root.mkdir(parents=True, exist_ok=True)
    (checkout_root / '.git').mkdir(parents=True, exist_ok=True)
    (checkout_root / 'packages').mkdir(parents=True, exist_ok=True)
    (checkout_root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        checkout_root / 'pyproject.toml',
        '[project]\nname = "di-effect"\n',
    )

    sibling_reports = checkout_root / 'var' / 'reports' / 'tests' / 'sibling'
    sibling_reports.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        sibling_reports / 'summary.json',
        {'status': 'failed', 'exit_code': 1, 'outcomes': {'failed': 1}},
        indent=None,
        ensure_ascii=True,
    )
    (sibling_reports / 'coverage.xml').write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines><line number="1" hits="0"/></lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )
    runtime_reports = checkout_root / 'var' / 'reports' / 'tests' / 'runtime'
    runtime_reports.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        runtime_reports / 'summary.json',
        {'status': 'failed', 'exit_code': 1, 'outcomes': {'failed': 1}},
        indent=None,
        ensure_ascii=True,
    )
    (runtime_reports / 'coverage.xml').write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines><line number="1" hits="0"/></lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_TEST_REPORT_DIR', str(runtime_reports))
    monkeypatch.setenv('DI_EFFECT_COVERAGE_XML', str(runtime_reports / 'coverage.xml'))

    root = checkout_root / 'var' / 'reports' / 'tests' / 'pytest-temp' / 'case'
    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'task.add',
                'ts': '2099-01-01T00:00:00Z',
                'files': ['pipelines/risk_engine/build.py'],
            }
        ],
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=chronicle_path,
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    assert payload['opportunities'] == []
    diagnostics = payload['diagnostics']
    assert diagnostics['input_health']['tests_summary']['status'] == 'missing'
    assert diagnostics['input_health']['tests_summary']['resolution_source'] == 'configured'
    assert diagnostics['input_health']['coverage_xml']['status'] == 'missing'
    assert diagnostics['input_health']['coverage_xml']['resolution_source'] == 'configured'

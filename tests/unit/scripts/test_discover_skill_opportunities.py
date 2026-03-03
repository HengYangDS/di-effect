"""Tests for scripts.maintenance.discover_skill_opportunities."""

# ============================================================================
# Imports
# ============================================================================

import json

from scripts.maintenance import discover_skill_opportunities

# ============================================================================
# Tests
# ============================================================================


def test_classify_path_maps_known_domains():
    assert discover_skill_opportunities._classify_path('docs/ssot/README.md') == 'docs-governance'  # noqa: SLF001
    assert discover_skill_opportunities._classify_path('tools/mcp/config.json') == 'mcp-profile'  # noqa: SLF001
    assert (
        discover_skill_opportunities._classify_path('scripts/run/run_tests.py') == 'quality-gates'
    )  # noqa: SLF001
    assert discover_skill_opportunities._classify_path('skills/demo/SKILL.md') == 'skills-platform'  # noqa: SLF001


def test_extract_coverage_hotspots_reads_missed_lines(tmp_path):
    coverage_xml = tmp_path / 'coverage.xml'
    coverage_xml.write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines>',
                '            <line number="1" hits="1"/>',
                '            <line number="2" hits="0"/>',
                '            <line number="3" hits="0"/>',
                '          </lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )
    ratio, hotspots = discover_skill_opportunities._extract_coverage_hotspots(coverage_xml)  # noqa: SLF001
    assert ratio == 0.8
    assert hotspots == [{'file': 'packages/a.py', 'missed_lines': 2}]


def test_build_report_emits_create_and_update_with_trends(tmp_path):
    root = tmp_path
    skills_root = root / 'skills'
    quality_skill = skills_root / 'di-effect-quality-gate-triage'
    quality_skill.mkdir(parents=True, exist_ok=True)
    (quality_skill / 'SKILL.md').write_text(
        '\n'.join(
            [
                '---',
                'name: di-effect-quality-gate-triage',
                'description: quality checks',
                '---',
                '',
                '# Quality',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    events_path = root / 'var' / 'tools' / 'agents' / 'events.log'
    events_path.parent.mkdir(parents=True, exist_ok=True)
    events_path.write_text(
        json.dumps(
            {
                'type': 'task.add',
                'ts': '2099-01-01T00:00:00Z',
                'files': ['skills/new-skill/SKILL.md', 'scripts/run/run_tests.py'],
            }
        )
        + '\n',
        encoding='utf-8',
    )

    assumptions_path = root / 'var' / 'evidence' / 'run-1' / 'assumptions.json'
    assumptions_path.parent.mkdir(parents=True, exist_ok=True)
    assumptions_path.write_text(
        json.dumps(
            [
                {
                    'context': 'mcp profile mismatch',
                    'decision': 'retry',
                    'reason': 'needs profile guardrail',
                    'revisit': True,
                }
            ],
            ensure_ascii=True,
        ),
        encoding='utf-8',
    )

    tests_summary = root / 'var' / 'reports' / 'tests' / 'summary.json'
    tests_summary.parent.mkdir(parents=True, exist_ok=True)
    tests_summary.write_text(
        json.dumps(
            {'status': 'failed', 'exit_code': 1, 'outcomes': {'failed': 1}}, ensure_ascii=True
        ),
        encoding='utf-8',
    )

    coverage_xml = root / 'var' / 'reports' / 'tests' / 'coverage.xml'
    coverage_xml.write_text(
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

    previous_path = root / 'var' / 'artifacts' / 'skills' / 'opportunities.json'
    previous_path.parent.mkdir(parents=True, exist_ok=True)
    previous_path.write_text(
        json.dumps(
            {
                'opportunities': [
                    {'id': 'create:di-effect-skill-evolution-ops:skills-platform', 'score': 1},
                ]
            },
            ensure_ascii=True,
        ),
        encoding='utf-8',
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=skills_root,
        evidence_root=root / 'var' / 'evidence',
        events_path=events_path,
        tests_summary_path=tests_summary,
        coverage_xml_path=coverage_xml,
        previous_report_path=previous_path,
        window_days=36500,
        top=10,
        target_coverage=0.95,
    )

    opportunities = payload['opportunities']
    assert isinstance(opportunities, list)
    ids = [item['id'] for item in opportunities]
    assert 'update:di-effect-quality-gate-triage:quality-gates' in ids
    assert 'create:di-effect-skill-evolution-ops:skills-platform' in ids
    skill_item = next(
        item
        for item in opportunities
        if item['id'] == 'create:di-effect-skill-evolution-ops:skills-platform'
    )
    assert skill_item['trend'] == 'up'
    assert int(skill_item['delta']) >= 0

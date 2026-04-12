"""Tests for scripts.maintenance.generate_governance_scorecard."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import generate_governance_scorecard as module

# ============================================================================
# Tests
# ============================================================================


def test_section_score_penalizes_violations():
    score = module._section_score(  # noqa: SLF001
        {'summary': {'violations': 3, 'violating_files': 2, 'would_update_files': 1}}
    )
    assert score < 100
    assert score >= 0


def test_mapping_score_uses_coverage_enforcement_and_check_ratio():
    score = module._mapping_score(  # noqa: SLF001
        {
            'summary': {
                'total_policies': 10,
                'mapping_coverage_pct': 90.0,
                'policies_with_checks': 8,
                'policies_with_enforcement_surfaces': 9,
            }
        }
    )
    assert score == 88.0


def test_doc_score_accepts_string_health_categories():
    assert module._doc_score({'quality_indicators': {'documentation_health': 'excellent'}}) == 100.0  # noqa: SLF001
    assert module._doc_score({'quality_indicators': {'documentation_health': 'good'}}) == 90.0  # noqa: SLF001
    assert (
        module._doc_score({'quality_indicators': {'documentation_health': 'needs_improvement'}})
        == 80.0
    )  # noqa: SLF001


def test_ensure_doc_metrics_payload_generates_canonical_metrics(monkeypatch, tmp_path):
    target = tmp_path / 'var' / 'artifacts' / 'docs' / 'metrics.json'
    calls = []

    def _load_artifact_mapping(path, **_kwargs):  # noqa: ANN202
        if path == target and calls:
            return {'quality_indicators': {'documentation_health': 'good'}}
        return {}

    def _run_command(command, cwd):  # noqa: ANN202
        calls.append((command, cwd))

    monkeypatch.setattr(module, '_DOC_METRICS_PATH', target.relative_to(tmp_path))
    monkeypatch.setattr(module, 'load_artifact_mapping', _load_artifact_mapping)
    monkeypatch.setattr(module, 'run_command', _run_command)

    payload = module._ensure_doc_metrics_payload(tmp_path, target)  # noqa: SLF001

    assert payload == {'quality_indicators': {'documentation_health': 'good'}}
    assert calls == [
        ([module.sys.executable, 'scripts/checks/check_doc_metrics.py', '--json'], tmp_path)
    ]


def test_build_payload_marks_review_on_regression():
    payload = module._build_payload(  # noqa: SLF001
        section_atlas={
            'summary': {'violations': 0, 'violating_files': 0},
            'trend': {'has_regression': True},
        },
        doc_metrics={'quality_indicators': {'documentation_health': 100}},
        mapping_payload={
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100,
                'policies_with_checks': 1,
            }
        },
        quality_inventory_payload={
            'summary': {
                'uncovered_check_script_count': 0,
                'uncovered_run_script_count': 0,
                'launchable_tool_stack_count': 3,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 1,
                'delegated_launcher_tool_stack_count': 2,
                'multi_variant_tool_stack_count': 1,
                'readme_only_tool_stack_count': 0,
            },
            'tool_stacks': {
                'stack_count': 3,
                'default_enabled_count': 2,
                'launchable_count': 3,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 1,
                'delegated_launcher_count': 2,
                'multi_variant_count': 1,
                'launcher_counts': {
                    'compose': 1,
                    'runtime-manager': 1,
                    'module': 1,
                    'script': 0,
                    'readme-only': 0,
                },
                'tier_counts': {'primary': 2, 'extended': 1, 'exploratory': 0},
                'proof_lane_counts': {'default': 2, 'scheduled': 0, 'manual': 1},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 4,
                    'active_backend_count': 3,
                    'adapted_backend_count': 1,
                    'missing_backend_count': 0,
                    'backend_coverage_pct': 100.0,
                    'fully_covered_principle_count': 2,
                    'partially_covered_principle_count': 0,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': [],
                }
            },
        },
        quality_max_uncovered_checks=3,
        quality_max_uncovered_runs=21,
        minimum_score=95,
        weights={'section': 40, 'doc': 30, 'mapping': 30},
    )
    assert payload['scores']['status'] == 'review'


def test_build_payload_marks_review_when_quality_inventory_exceeds_threshold():
    payload = module._build_payload(  # noqa: SLF001
        section_atlas={
            'summary': {'violations': 0, 'violating_files': 0},
            'trend': {'has_regression': False},
        },
        doc_metrics={'quality_indicators': {'documentation_health': 100}},
        mapping_payload={
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100,
                'policies_with_checks': 1,
            }
        },
        quality_inventory_payload={
            'summary': {
                'uncovered_check_script_count': 5,
                'uncovered_run_script_count': 30,
                'launchable_tool_stack_count': 17,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 13,
                'delegated_launcher_tool_stack_count': 4,
                'multi_variant_tool_stack_count': 2,
                'readme_only_tool_stack_count': 0,
            },
            'tool_stacks': {
                'stack_count': 17,
                'default_enabled_count': 3,
                'launchable_count': 17,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 13,
                'delegated_launcher_count': 4,
                'multi_variant_count': 2,
                'launcher_counts': {
                    'compose': 13,
                    'runtime-manager': 1,
                    'module': 2,
                    'script': 1,
                    'readme-only': 0,
                },
                'tier_counts': {'primary': 3, 'extended': 11, 'exploratory': 3},
                'proof_lane_counts': {'default': 3, 'scheduled': 0, 'manual': 14},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 4,
                    'active_backend_count': 3,
                    'adapted_backend_count': 1,
                    'missing_backend_count': 0,
                    'backend_coverage_pct': 100.0,
                    'fully_covered_principle_count': 2,
                    'partially_covered_principle_count': 0,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': [],
                }
            },
        },
        quality_max_uncovered_checks=3,
        quality_max_uncovered_runs=21,
        minimum_score=95,
        weights={'section': 40, 'doc': 30, 'mapping': 30},
    )
    assert payload['scores']['status'] == 'review'
    assert payload['signals']['quality_inventory']['within_threshold'] is False


def test_quality_inventory_signal_includes_tool_stack_posture_summary():
    signal = module._quality_inventory_signal(  # noqa: SLF001
        {
            'summary': {
                'uncovered_check_script_count': 1,
                'uncovered_run_script_count': 2,
                'launchable_tool_stack_count': 17,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 13,
                'delegated_launcher_tool_stack_count': 4,
                'multi_variant_tool_stack_count': 2,
                'readme_only_tool_stack_count': 0,
            },
            'tool_stacks': {
                'stack_count': 17,
                'default_enabled_count': 3,
                'launchable_count': 17,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 13,
                'delegated_launcher_count': 4,
                'multi_variant_count': 2,
                'launcher_counts': {
                    'compose': 13,
                    'runtime-manager': 1,
                    'module': 2,
                    'script': 1,
                    'readme-only': 0,
                },
                'tier_counts': {'primary': 3, 'extended': 11, 'exploratory': 3},
                'proof_lane_counts': {'default': 3, 'scheduled': 0, 'manual': 14},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 5,
                    'active_backend_count': 3,
                    'adapted_backend_count': 1,
                    'missing_backend_count': 1,
                    'backend_coverage_pct': 80.0,
                    'fully_covered_principle_count': 1,
                    'partially_covered_principle_count': 1,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': ['semgrep'],
                }
            },
        },
        quality_max_uncovered_checks=3,
        quality_max_uncovered_runs=21,
    )

    assert signal['tool_stack_count'] == 17
    assert signal['primary_tool_stack_count'] == 3
    assert signal['exploratory_tool_stack_count'] == 3
    assert signal['default_enabled_tool_stack_count'] == 3
    assert signal['launchable_tool_stack_count'] == 17
    assert signal['launcher_coverage_pct'] == 100.0
    assert signal['compose_launcher_tool_stack_count'] == 13
    assert signal['delegated_launcher_tool_stack_count'] == 4
    assert signal['multi_variant_tool_stack_count'] == 2
    assert signal['readme_only_tool_stack_count'] == 0
    assert signal['runtime_surface_complete'] is True
    assert signal['default_proof_tool_stack_count'] == 3
    assert signal['manual_proof_tool_stack_count'] == 14
    assert signal['principle_backend_inventory_present'] is True
    assert signal['missing_principle_backend_count'] == 1
    assert signal['principle_backend_complete'] is False
    assert signal['missing_principle_backend_ids'] == ['semgrep']


def test_quality_inventory_signal_treats_excepted_backends_as_complete():
    signal = module._quality_inventory_signal(  # noqa: SLF001
        {
            'summary': {
                'uncovered_check_script_count': 0,
                'uncovered_run_script_count': 0,
                'launchable_tool_stack_count': 2,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 1,
                'delegated_launcher_tool_stack_count': 1,
                'multi_variant_tool_stack_count': 0,
                'readme_only_tool_stack_count': 0,
            },
            'tool_stacks': {
                'stack_count': 2,
                'default_enabled_count': 2,
                'launchable_count': 2,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 1,
                'delegated_launcher_count': 1,
                'multi_variant_count': 0,
                'launcher_counts': {
                    'compose': 1,
                    'runtime-manager': 0,
                    'module': 1,
                    'script': 0,
                    'readme-only': 0,
                },
                'tier_counts': {'primary': 2, 'extended': 0, 'exploratory': 0},
                'proof_lane_counts': {'default': 2, 'scheduled': 0, 'manual': 0},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 4,
                    'active_backend_count': 1,
                    'adapted_backend_count': 0,
                    'excepted_backend_count': 2,
                    'missing_backend_count': 0,
                    'backend_coverage_pct': 100.0,
                    'fully_covered_principle_count': 0,
                    'excepted_principle_count': 1,
                    'partially_covered_principle_count': 0,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': [],
                    'excepted_backend_ids': ['jscpd', 'semgrep'],
                }
            },
        },
        quality_max_uncovered_checks=0,
        quality_max_uncovered_runs=0,
    )

    assert signal['excepted_principle_backend_count'] == 2
    assert signal['excepted_principle_count'] == 1
    assert signal['principle_backend_complete'] is True
    assert signal['missing_principle_backend_ids'] == []


def test_build_payload_marks_review_when_runtime_surface_incomplete():
    payload = module._build_payload(  # noqa: SLF001
        section_atlas={
            'summary': {'violations': 0, 'violating_files': 0},
            'trend': {'has_regression': False},
        },
        doc_metrics={'quality_indicators': {'documentation_health': 100}},
        mapping_payload={
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100,
                'policies_with_checks': 1,
            }
        },
        quality_inventory_payload={
            'summary': {
                'uncovered_check_script_count': 0,
                'uncovered_run_script_count': 0,
                'launchable_tool_stack_count': 1,
                'launcher_coverage_pct': 50.0,
                'compose_launcher_tool_stack_count': 1,
                'delegated_launcher_tool_stack_count': 0,
                'multi_variant_tool_stack_count': 0,
                'readme_only_tool_stack_count': 1,
            },
            'tool_stacks': {
                'stack_count': 2,
                'default_enabled_count': 1,
                'launchable_count': 1,
                'launcher_coverage_pct': 50.0,
                'compose_launcher_count': 1,
                'delegated_launcher_count': 0,
                'multi_variant_count': 0,
                'launcher_counts': {
                    'compose': 1,
                    'runtime-manager': 0,
                    'module': 0,
                    'script': 0,
                    'readme-only': 1,
                },
                'tier_counts': {'primary': 1, 'extended': 1, 'exploratory': 0},
                'proof_lane_counts': {'default': 1, 'scheduled': 0, 'manual': 1},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 4,
                    'active_backend_count': 3,
                    'adapted_backend_count': 1,
                    'missing_backend_count': 0,
                    'backend_coverage_pct': 100.0,
                    'fully_covered_principle_count': 2,
                    'partially_covered_principle_count': 0,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': [],
                }
            },
        },
        quality_max_uncovered_checks=3,
        quality_max_uncovered_runs=21,
        minimum_score=95,
        weights={'section': 40, 'doc': 30, 'mapping': 30},
    )

    assert payload['scores']['status'] == 'review'
    assert payload['signals']['quality_inventory']['runtime_surface_complete'] is False


def test_build_payload_marks_review_when_principle_backend_coverage_is_incomplete():
    payload = module._build_payload(  # noqa: SLF001
        section_atlas={
            'summary': {'violations': 0, 'violating_files': 0},
            'trend': {'has_regression': False},
        },
        doc_metrics={'quality_indicators': {'documentation_health': 100}},
        mapping_payload={
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100,
                'policies_with_checks': 1,
            }
        },
        quality_inventory_payload={
            'summary': {
                'uncovered_check_script_count': 0,
                'uncovered_run_script_count': 0,
                'launchable_tool_stack_count': 3,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 1,
                'delegated_launcher_tool_stack_count': 2,
                'multi_variant_tool_stack_count': 1,
                'readme_only_tool_stack_count': 0,
            },
            'tool_stacks': {
                'stack_count': 3,
                'default_enabled_count': 2,
                'launchable_count': 3,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 1,
                'delegated_launcher_count': 2,
                'multi_variant_count': 1,
                'launcher_counts': {
                    'compose': 1,
                    'runtime-manager': 1,
                    'module': 1,
                    'script': 0,
                    'readme-only': 0,
                },
                'tier_counts': {'primary': 2, 'extended': 1, 'exploratory': 0},
                'proof_lane_counts': {'default': 2, 'scheduled': 0, 'manual': 1},
            },
            'principle_tool_backends': {
                'summary': {
                    'declared_backend_count': 4,
                    'active_backend_count': 2,
                    'adapted_backend_count': 1,
                    'missing_backend_count': 1,
                    'backend_coverage_pct': 75.0,
                    'fully_covered_principle_count': 1,
                    'partially_covered_principle_count': 1,
                    'uncovered_principle_count': 0,
                    'missing_backend_ids': ['semgrep'],
                }
            },
        },
        quality_max_uncovered_checks=3,
        quality_max_uncovered_runs=21,
        minimum_score=95,
        weights={'section': 40, 'doc': 30, 'mapping': 30},
    )

    assert payload['scores']['status'] == 'review'
    assert payload['signals']['quality_inventory']['principle_backend_complete'] is False
    assert payload['signals']['quality_inventory']['missing_principle_backend_ids'] == ['semgrep']

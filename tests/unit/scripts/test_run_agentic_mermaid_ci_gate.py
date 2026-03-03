"""Tests for scripts.run.run_agentic_mermaid_ci_gate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_agentic_mermaid_ci_gate

# ============================================================================
# Tests
# ============================================================================


def test_resolve_diff_refs_prefers_explicit(monkeypatch):
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'env-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'env-head')
    base, head = run_agentic_mermaid_ci_gate._resolve_diff_refs(  # noqa: SLF001
        base='explicit-base',
        head='explicit-head',
    )
    assert base == 'explicit-base'
    assert head == 'explicit-head'


def test_resolve_diff_refs_uses_ci_environment(monkeypatch):
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'mr-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'commit-head')
    base, head = run_agentic_mermaid_ci_gate._resolve_diff_refs(  # noqa: SLF001
        base=None,
        head=None,
    )
    assert base == 'mr-base'
    assert head == 'commit-head'


def test_select_scope_paths_filters_supported_markdown_scope(tmp_path):
    root = tmp_path
    docs_file = root / 'docs' / 'a.md'
    examples_file = root / 'examples' / 'b.md'
    readme_file = root / 'README.md'
    outside_file = root / 'src' / 'c.md'
    txt_file = root / 'docs' / 'ignore.txt'
    for path in [docs_file, examples_file, readme_file, outside_file, txt_file]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('content\n', encoding='utf-8')

    selected = run_agentic_mermaid_ci_gate._select_scope_paths(  # noqa: SLF001
        root=root,
        candidates=[docs_file, examples_file, readme_file, outside_file, txt_file, docs_file],
    )
    assert selected == ['README.md', 'docs/a.md', 'examples/b.md']


def test_build_pipeline_command_has_fast_gate_flags():
    command = run_agentic_mermaid_ci_gate._build_pipeline_command(  # noqa: SLF001
        compare_root=Path('.'),
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=2.5,
        run_workflow=True,
        workflow_skip_likec4=True,
        scope=['docs/a.md'],
    )
    assert 'scripts.run.run_agentic_mermaid_pipeline' in command
    assert '--run-workflow' in command
    assert '--workflow-skip-likec4' in command
    assert '--fail-on-pending' in command
    assert '--compare-cache' in command
    assert '--max-workflow-seconds' in command
    assert '2.5' in command
    assert 'docs/a.md' in command


def test_resolve_workflow_threshold_prefers_explicit(monkeypatch):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', '1.0')
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=3.0,
        compare_cache=True,
        history_samples=[1.0, 1.1, 1.2, 1.3, 1.4],
    )
    assert value == 3.0
    assert source == 'cli'


def test_resolve_workflow_threshold_uses_ci_default_when_cache_enabled(monkeypatch):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', raising=False)
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[],
    )
    assert value == 6.0
    assert source == 'default'


def test_resolve_workflow_threshold_skips_when_not_ci(monkeypatch):
    monkeypatch.delenv('CI', raising=False)
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[1.0, 1.1, 1.2, 1.3, 1.4],
    )
    assert value is None
    assert source == 'disabled_non_ci'


def test_resolve_workflow_threshold_uses_adaptive_history(monkeypatch):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_WINDOW', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO', raising=False)
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value is not None
    assert value > 6.0
    assert source == 'adaptive_history'


def test_resolve_workflow_threshold_prefers_env_over_history(monkeypatch):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', '4.2')
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value == 4.2
    assert source == 'env'


def test_resolve_workflow_threshold_invalid_env_falls_back_to_default(monkeypatch):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', 'bad')
    value, source = run_agentic_mermaid_ci_gate._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value == 6.0
    assert source == 'env_invalid_default'


def test_adaptive_threshold_requires_min_samples():
    value = run_agentic_mermaid_ci_gate._adaptive_threshold([1.0, 1.1, 1.2, 1.3])  # noqa: SLF001
    assert value is None


def test_adaptive_threshold_clamps_to_max(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS', '8')
    value = run_agentic_mermaid_ci_gate._adaptive_threshold(  # noqa: SLF001
        [10.0, 11.0, 12.0, 13.0, 14.0],
    )
    assert value == 8.0


def test_adaptive_threshold_winsorizes_outliers(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_WINDOW', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO', '0.2')
    value = run_agentic_mermaid_ci_gate._adaptive_threshold(  # noqa: SLF001
        [1.0, 1.0, 1.0, 1.0, 100.0],
    )
    assert value == 6.0


def test_record_workflow_history_appends_and_caps(tmp_path):
    history_path = tmp_path / 'workflow_seconds_history.json'
    report_path = tmp_path / 'agentic_pipeline_report.json'
    report_path.write_text(
        ('{"summary":{"durations":{"workflow_seconds":1.234}}}'),
        encoding='utf-8',
    )
    run_agentic_mermaid_ci_gate._write_workflow_history(  # noqa: SLF001
        history_path,
        [float(i) for i in range(70)],
    )
    run_agentic_mermaid_ci_gate._record_workflow_history(  # noqa: SLF001
        history_path=history_path,
        pipeline_report_path=report_path,
    )
    samples = run_agentic_mermaid_ci_gate._read_workflow_history(history_path)  # noqa: SLF001
    assert len(samples) == 60
    assert samples[-1] == 1.234


def test_record_workflow_history_respects_history_limit_env(monkeypatch, tmp_path):
    history_path = tmp_path / 'workflow_seconds_history.json'
    report_path = tmp_path / 'agentic_pipeline_report.json'
    report_path.write_text(
        '{"summary":{"durations":{"workflow_seconds":2.5}}}',
        encoding='utf-8',
    )
    run_agentic_mermaid_ci_gate._write_workflow_history(  # noqa: SLF001
        history_path,
        [float(i) for i in range(10)],
    )
    monkeypatch.setenv('DI_EFFECT_MERMAID_HISTORY_LIMIT', '8')
    run_agentic_mermaid_ci_gate._record_workflow_history(  # noqa: SLF001
        history_path=history_path,
        pipeline_report_path=report_path,
    )
    samples = run_agentic_mermaid_ci_gate._read_workflow_history(history_path)  # noqa: SLF001
    assert len(samples) == 8
    assert samples[-1] == 2.5

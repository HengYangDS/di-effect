"""Tests for scripts.generate.export_gitlab_branch_governance_admin."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.generate import export_gitlab_branch_governance_admin as module
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_render_export_json_is_machine_readable() -> None:
    rendered = module._render_export('json')  # noqa: SLF001
    payload = parse_json_mapping_text(rendered)

    assert payload['meta']['policy_path'] == '.config/tooling/repo/gitlab_branch_governance.toml'
    assert payload['review']['patterns'] == ['submit/*']
    assert payload['integration']['canonical_branch'] == 'dev'
    assert payload['merge_checks']['pipeline_must_pass'] is True


def test_render_export_markdown_includes_admin_checklist_title() -> None:
    rendered = module._render_export('markdown')  # noqa: SLF001

    assert rendered.startswith('# GitLab Branch Governance Admin Checklist\n')
    assert 'Export command:' in rendered
    assert '## Integration Branches' in rendered


def test_run_writes_output_file(monkeypatch, tmp_path: Path) -> None:
    messages = []
    output_path = tmp_path / 'gitlab-admin.md'
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(format_name='markdown', output=Path('gitlab-admin.md'), check=False)
    )

    assert exit_code == 0
    assert output_path.exists() is True
    assert output_path.read_text(encoding='utf-8').startswith(
        '# GitLab Branch Governance Admin Checklist\n'
    )
    assert messages == ['Wrote {0}'.format(output_path)]


def test_run_check_reports_stale_output(monkeypatch, tmp_path: Path) -> None:
    output_path = tmp_path / 'gitlab-admin.json'
    write_json_mapping_file(output_path, {}, indent=None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(format_name='json', output=Path('gitlab-admin.json'), check=True)
    )

    assert exit_code == 1


def test_run_requires_output_when_checking(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(format_name='json', output=None, check=True)
    )
    err = capsys.readouterr().err

    assert exit_code == 2
    assert '--check requires --output' in err


def test_run_streams_stdout_when_output_is_omitted(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(format_name='json', output=None, check=False)
    )
    out = capsys.readouterr().out

    assert exit_code == 0
    payload = parse_json_mapping_text(out)
    assert payload['release']['branches'] == ['master']

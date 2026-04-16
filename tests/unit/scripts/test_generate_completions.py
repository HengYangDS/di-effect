"""Tests for scripts.generate.generate_completions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.generate import generate_completions

# ============================================================================
# Tests
# ============================================================================


def _write_script(path: Path, content: str) -> None:
    """Write one temporary script."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def test_render_completion_executes_shell_complete_under_lock(monkeypatch):
    class _TrackingLock:
        def __init__(self):
            self.entered = False

        def __enter__(self):
            self.entered = True
            return self

        def __exit__(self, exc_type, exc, tb):  # noqa: ANN001
            self.entered = False
            return False

    lock = _TrackingLock()
    observed = {'inside_lock': False}

    def _fake_shell_complete(command, ctx_args, prog_name, complete_var, instruction):  # noqa: ANN001
        observed['inside_lock'] = lock.entered
        print(f'{prog_name}:{instruction}')  # noqa: T201

    monkeypatch.setattr(generate_completions, 'COMPLETION_RENDER_LOCK', lock)
    monkeypatch.setattr(generate_completions, 'get_command', lambda app: 'cmd')
    monkeypatch.setattr(
        generate_completions.click.shell_completion,
        'shell_complete',
        _fake_shell_complete,
    )

    rendered = generate_completions._render_completion(object(), 'fish', 'demo')  # noqa: SLF001
    assert observed['inside_lock'] is True
    assert rendered == 'demo:fish_source\n'


def test_render_completion_normalizes_bash_source(monkeypatch):
    def _fake_shell_complete(command, ctx_args, prog_name, complete_var, instruction):  # noqa: ANN001
        print(f'{prog_name}:{instruction}')  # noqa: T201

    monkeypatch.setattr(generate_completions, 'get_command', lambda app: 'cmd')
    monkeypatch.setattr(
        generate_completions.click.shell_completion,
        'shell_complete',
        _fake_shell_complete,
    )

    rendered = generate_completions._render_completion(  # noqa: SLF001
        object(),
        'bash',
        'demo-tool',
    )

    assert 'COMP_CWORD="${COMP_CWORD}"' in rendered
    assert 'IFS=\',\' read -r type value <<<"$completion"' in rendered
    assert 'COMPREPLY+=("$value")' in rendered
    assert 'complete -o nosort -F _demo_tool_completion demo-tool' in rendered


def test_render_completion_normalizes_zsh_source(monkeypatch):
    def _fake_shell_complete(command, ctx_args, prog_name, complete_var, instruction):  # noqa: ANN001
        print(f'{prog_name}:{instruction}')  # noqa: T201

    monkeypatch.setattr(generate_completions, 'get_command', lambda app: 'cmd')
    monkeypatch.setattr(
        generate_completions.click.shell_completion,
        'shell_complete',
        _fake_shell_complete,
    )

    rendered = generate_completions._render_completion(  # noqa: SLF001
        object(),
        'zsh',
        'demo-tool',
    )

    assert rendered.startswith('# shellcheck shell=bash disable=SC2154\n#compdef demo-tool\n')
    assert 'while IFS= read -r type && IFS= read -r key && IFS= read -r descr; do' in rendered
    assert 'compdef _demo_tool_completion demo-tool' in rendered


def test_load_script_app_supports_dataclass_annotations(tmp_path):
    script_path = tmp_path / 'dataclass_app.py'
    _write_script(
        script_path,
        (
            'from dataclasses import dataclass\n'
            '\n'
            '@dataclass(frozen=True)\n'
            'class Demo:\n'
            '    value: str\n'
            '\n'
            'app = Demo("ok")\n'
        ),
    )

    app = generate_completions._load_script_app(script_path)  # noqa: SLF001
    assert app.value == 'ok'


def test_shell_available_powershell_uses_shared_host_resolution(monkeypatch):
    monkeypatch.setattr(
        generate_completions,
        'resolve_windows_powershell_host',
        lambda *, required: 'C:/Program Files/PowerShell/7/pwsh.exe',
    )

    assert generate_completions._shell_available('powershell') is True  # noqa: SLF001


def test_shell_available_powershell_returns_false_without_host(monkeypatch):
    observed = {'required': None}

    def _fake_resolve_windows_powershell_host(*, required):
        observed['required'] = required
        return

    monkeypatch.setattr(
        generate_completions,
        'resolve_windows_powershell_host',
        _fake_resolve_windows_powershell_host,
    )

    assert generate_completions._shell_available('powershell') is False  # noqa: SLF001
    assert observed['required'] is False


def test_run_generation_uses_targeted_entry_builder(monkeypatch):
    def _fail_full_build(_root):
        raise AssertionError('full completion inventory should not run for targeted paths')

    monkeypatch.setattr(generate_completions, 'repo_root', Path.cwd)
    monkeypatch.setattr(generate_completions, '_ensure_sys_path', lambda root: None)
    monkeypatch.setattr(generate_completions, '_resolve_shells', lambda shells: (['powershell'], 0))
    monkeypatch.setattr(generate_completions, '_build_completion_entries', _fail_full_build)
    monkeypatch.setattr(
        generate_completions,
        '_build_completion_entries_for_paths',
        lambda root, paths: [
            generate_completions.CliEntry(
                command='python -m scripts.checks.demo',
                purpose='',
                source='scripts/checks/demo.py',
            )
        ],
    )
    monkeypatch.setattr(generate_completions, '_resolve_jobs', lambda entry_count, jobs: 1)
    monkeypatch.setattr(
        generate_completions,
        '_collect_completions',
        lambda root, entries, shells, output_root, jobs: ([], []),
    )
    monkeypatch.setattr(generate_completions, '_check_pending', lambda pending: 0)

    exit_code = generate_completions._run_generation(  # noqa: SLF001
        output_dir='var/completions',
        check=True,
        paths=[Path('scripts/checks/demo.py')],
    )

    assert exit_code == 0


def test_build_completion_entries_for_paths_uses_shared_target_normalizer(monkeypatch, tmp_path):
    script_path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    _write_script(script_path, 'import typer\napp = typer.Typer()\n')

    monkeypatch.setattr(
        generate_completions,
        'normalize_targets',
        lambda root, paths: ([('scripts/checks/', True)], False),
    )

    entries = generate_completions._build_completion_entries_for_paths(  # noqa: SLF001
        tmp_path,
        [Path('ignored')],
    )

    assert [(entry.command, entry.source) for entry in entries] == [
        ('python -m scripts.checks.demo', 'scripts/checks/demo.py'),
    ]


def test_build_completion_entries_for_paths_includes_targeted_script_and_doctor(tmp_path):
    script_path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    _write_script(script_path, 'import typer\napp = typer.Typer()\n')
    doctor_path = tmp_path / 'packages' / 'di-effect-cli' / 'src' / 'di_effect_cli' / 'doctor.py'
    _write_script(doctor_path, 'VALUE = 1\n')

    entries = generate_completions._build_completion_entries_for_paths(  # noqa: SLF001
        tmp_path,
        [
            Path('scripts/checks/demo.py'),
            Path('packages/di-effect-cli/src/di_effect_cli/doctor.py'),
        ],
    )

    assert [(entry.command, entry.source) for entry in entries] == [
        ('di-effect doctor', 'di_effect_cli.doctor'),
        ('di-effect init', 'di_effect_cli.doctor'),
        ('python -m scripts.checks.demo', 'scripts/checks/demo.py'),
    ]

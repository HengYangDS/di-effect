"""Tests for the diagram-design workflow package runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.automation.optimize.agentic.workflow.control as module
from tests._factories import capture_run_local_prepared_command
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app

# ============================================================================
# Private Helpers
# ============================================================================


def _args(**overrides: object) -> object:
    payload = {
        'models_dir': 'tools/likec4/models',
        'candidates_root': 'var/artifacts/docs/diagram-design/candidates',
        'selected_outdir': 'var/artifacts/docs/mermaid/likec4_best',
        'report_path': 'var/artifacts/docs/diagram-design/report.json',
        'showcase_path': 'var/artifacts/docs/diagram-design/SHOWCASE.md',
        'manifest_path': 'var/artifacts/docs/diagram-design/replacement_manifest.json',
        'compare_root': 'examples',
        'compare_jobs': None,
        'compare_cache': None,
        'use_dot': True,
        'skip_likec4': False,
        'skip_compare': True,
        'compare_scope': [],
    }
    payload.update(overrides)
    return TestNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_build_likec4_command_contains_expected_parts() -> None:
    command = module._build_likec4_command(  # noqa: SLF001
        models_dir=Path('tools/likec4/models'),
        outdir=Path('var/artifacts/docs/mermaid/likec4'),
        use_dot=True,
    )

    assert command[:3] == ['./di-effect', 'tools', 'likec4']
    assert '--' in command
    assert 'gen' in command
    assert 'mermaid' in command
    assert '--use-dot' in command
    assert any(item.replace('\\', '/').endswith('tools/likec4/models') for item in command)


def test_build_compare_command_contains_expected_parts() -> None:
    command = module._build_compare_command(  # noqa: SLF001
        compare_root=Path('examples'),
        compare_jobs=4,
        compare_cache=False,
        compare_scope=[Path('examples/README.md')],
    )

    assert command[:4] == ['di-effect', 'docs', 'mermaid', 'layout-compare']
    assert '--root' in command
    assert 'examples' in command
    assert '--jobs' in command
    assert '--no-cache' in command
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in command)


def test_run_builds_default_scope_when_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen_commands = []

    def _fake_run_labeled_command(
        _label: object, command: object, cwd: object, env: object = None
    ) -> int:  # noqa: ARG001
        seen_commands.append(command)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run_labeled_command)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _args(
            skip_likec4=True,
            skip_compare=False,
        )
    )

    assert exit_code == 0
    assert seen_commands
    compare_cmd = seen_commands[0]
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in compare_cmd)


def test_run_selects_best_candidate_and_writes_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path
    (repo / 'tools/likec4/models').mkdir(parents=True, exist_ok=True)
    calls = []

    def _fake_run_labeled_command(
        _label: object, command: object, cwd: object, env: object = None
    ) -> int:  # noqa: ARG001
        calls.append(command)
        assert cwd == repo
        outdir = Path(command[command.index('--outdir') + 1])
        outdir.mkdir(parents=True, exist_ok=True)
        if '--use-dot' in command:
            outdir.joinpath('index.mmd').write_text(
                '\n'.join(
                    [
                        'graph LR',
                        'A@{ shape: rectangle, label: "A" }',
                        'B@{ shape: rectangle, label: "B" }',
                        'C@{ shape: rectangle, label: "C" }',
                        'A --> B',
                        'B --> C',
                    ]
                )
                + '\n',
                encoding='utf-8',
            )
        else:
            outdir.joinpath('index.mmd').write_text(
                '\n'.join(
                    [
                        'graph LR',
                        'A@{ shape: rectangle, label: "This is a very long label beyond threshold" }',
                        'B@{ shape: rectangle, label: "B" }',
                        'C@{ shape: rectangle, label: "C" }',
                        'A --> B',
                        'B --> C',
                        'C --> A',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                    ]
                )
                + '\n',
                encoding='utf-8',
            )
        return 0

    monkeypatch.setattr(module, 'repo_root', lambda: repo)
    monkeypatch.setattr(
        module, 'resolve_graphviz_bin_dir', lambda: Path('C:/Program Files/Graphviz/bin')
    )
    monkeypatch.setattr(module, 'run_labeled_command', _fake_run_labeled_command)

    exit_code = module.run(_args())

    assert exit_code == 0
    assert len(calls) == 2
    report = load_json_mapping_file(repo / 'var/artifacts/docs/diagram-design/report.json')
    assert report['selected'] == 'likec4-dot'
    assert 'selection' in report
    showcase = repo / 'var/artifacts/docs/diagram-design/SHOWCASE.md'
    assert showcase.exists()
    best_file = repo / 'var/artifacts/docs/mermaid/likec4_best/index.mmd'
    assert best_file.exists()
    assert '-->' in best_file.read_text(encoding='utf-8')


def test_run_skips_dot_candidate_when_graphviz_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path
    (repo / 'tools/likec4/models').mkdir(parents=True, exist_ok=True)
    calls = []

    def _fake_run_labeled_command(
        _label: object, command: object, cwd: object, env: object = None
    ) -> int:  # noqa: ARG001
        calls.append(command)
        assert cwd == repo
        outdir = Path(command[command.index('--outdir') + 1])
        outdir.mkdir(parents=True, exist_ok=True)
        outdir.joinpath('index.mmd').write_text(
            'graph LR\nA@{ shape: rectangle, label: "A" }\nB@{ shape: rectangle, label: "B" }\nA --> B\n',
            encoding='utf-8',
        )
        return 0

    monkeypatch.setattr(module, 'repo_root', lambda: repo)
    monkeypatch.setattr(module, 'resolve_graphviz_bin_dir', lambda: None)
    monkeypatch.setattr(module, 'run_labeled_command', _fake_run_labeled_command)

    exit_code = module.run(_args())

    assert exit_code == 0
    assert len(calls) == 1
    report = load_json_mapping_file(repo / 'var/artifacts/docs/diagram-design/report.json')
    assert report['selected'] == 'likec4-wasm'
    assert (repo / 'var/artifacts/docs/diagram-design/SHOWCASE.md').exists()


def test_command_dispatches_to_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured),
    )

    code = module.command(
        ctx=TestNamespace(args=[]),
        models_dir='tools/likec4/models',
        candidates_root='var/artifacts/docs/diagram-design/candidates',
        selected_outdir='var/artifacts/docs/mermaid/likec4_best',
        report_path='var/artifacts/docs/diagram-design/report.json',
        showcase_path='var/artifacts/docs/diagram-design/SHOWCASE.md',
        manifest_path='var/artifacts/docs/diagram-design/replacement_manifest.json',
        compare_root='examples',
        compare_jobs=4,
        compare_cache=False,
        use_dot=True,
        skip_likec4=False,
        skip_compare=True,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        compare_scope=[Path('examples/README.md')],
    )

    assert code == 17
    assert captured['command_locals']['compare_scope'] == [Path('examples/README.md')]
    assert captured['command_locals']['compare_jobs'] == 4
    assert captured['kwargs']['runner'] is module.run
    assert captured['kwargs']['script_path'] == Path(module.__file__).resolve()


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_cli_smoke_uses_runtime_only_context_parameter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'run', lambda args: 0)
    result = CliRunner().invoke(module.app, ['run'])
    assert result.exit_code == 0

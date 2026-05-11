"""Tests for the benchmark package runtime."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.tests.benchmarks as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_benchmark_command_includes_repo_defaults(tmp_path: Path) -> None:
    command = module.build_benchmark_command(
        output_path=tmp_path / 'latest.json',
        benchmark_only=True,
        pytest_args=['-k', 'bench'],
        remainder=['-q'],
    )

    assert command == [
        sys.executable,
        '-m',
        'pytest',
        'tests/benchmarks',
        '-o',
        'addopts=',
        '--import-mode=importlib',
        '--benchmark-storage=file://./var/benchmarks',
        '--benchmark-json',
        str(tmp_path / 'latest.json'),
        '--benchmark-only',
        '-k',
        'bench',
        '-q',
    ]


def test_normalize_remainder_drops_launcher_tokens() -> None:
    assert module.normalize_remainder(['run', '--', '-q']) == ['-q']
    assert module.normalize_remainder(['--', '-q']) == ['-q']
    assert module.normalize_remainder(['-q']) == ['-q']


def test_run_prints_command_in_print_only_mode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'ensure_output_file', lambda path: path)

    exit_code = module.run(
        TestNamespace(
            output=tmp_path / 'var' / 'benchmarks' / 'latest.json',
            benchmark_only=True,
            pytest_args=['-k', 'bench'],
            remainder=['-q'],
            print_only=True,
        )
    )

    assert exit_code == 0
    assert emitted == [
        ' '.join(
            [
                sys.executable,
                '-m',
                'pytest',
                'tests/benchmarks',
                '-o',
                'addopts=',
                '--import-mode=importlib',
                '--benchmark-storage=file://./var/benchmarks',
                '--benchmark-json',
                str(tmp_path / 'var' / 'benchmarks' / 'latest.json'),
                '--benchmark-only',
                '-k',
                'bench',
                '-q',
            ]
        )
    ]


def test_run_executes_canonical_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    emitted = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'ensure_output_file', lambda path: path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'configured'})
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                    'env': env,
                }
            )
            or 7
        ),
    )

    exit_code = module.run(
        TestNamespace(
            output=tmp_path / 'var' / 'benchmarks' / 'latest.json',
            benchmark_only=True,
            pytest_args=['-k', 'bench'],
            remainder=['-q'],
            print_only=False,
        )
    )

    assert exit_code == 7
    assert captured == {
        'label': 'Running pytest benchmarks',
        'command': [
            sys.executable,
            '-m',
            'pytest',
            'tests/benchmarks',
            '-o',
            'addopts=',
            '--import-mode=importlib',
            '--benchmark-storage=file://./var/benchmarks',
            '--benchmark-json',
            str(tmp_path / 'var' / 'benchmarks' / 'latest.json'),
            '--benchmark-only',
            '-k',
            'bench',
            '-q',
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
    }
    assert emitted == ['Output: var/benchmarks/latest.json']

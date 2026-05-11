"""Tests for shared CLI command-runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.command import prepare_callback_args
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

_implicit_calls = {}

# ============================================================================
# Private Helpers
# ============================================================================


def prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
    """Capture one implicit runtime prepare invocation."""
    _implicit_calls['ctx'] = ctx_value
    _implicit_calls['prepare_kwargs'] = dict(kwargs)
    payload = {
        key: value
        for key, value in kwargs.items()
        if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
    }
    return TestNamespace(**payload)


def _run(args: object) -> int:  # noqa: ANN001
    """Capture one runtime dispatch."""
    _implicit_calls['run_args'] = args
    return 29


def run_public(args: object) -> int:  # noqa: ANN001
    """Deliberately public semantic runner used to prove boundary enforcement."""
    _implicit_calls['run_args'] = args
    return 41


def _invoke_explicit_run(ctx: object) -> object:  # noqa: ANN001
    """Invoke run_prepared_command with explicit runner and callsite defaults."""
    return run_prepared_command(
        {
            'ctx': ctx,
            'target': 'github',
            'check': True,
            'config_path': 'tooling.toml',
            'config_section': 'tools.sync',
            'log_json': True,
        },
        runner=_run,
    )


def _invoke_implicit_prepare(ctx: object) -> object:  # noqa: ANN001
    """Invoke prepare_callback_args with callsite defaults only."""
    return prepare_callback_args(
        {
            'ctx': ctx,
            'target': 'github',
            'config_path': 'tooling.toml',
            'config_section': 'tools.sync',
            'log_json': True,
        }
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_prepared_command_uses_callsite_namespace_and_script_path() -> None:
    _implicit_calls.clear()
    ctx = object()

    code = _invoke_explicit_run(ctx)

    assert code == 29
    assert _implicit_calls['ctx'] is ctx
    assert _implicit_calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'tools.sync',
        'log_json': True,
        'script_path': Path(__file__),
        'target': 'github',
        'check': True,
    }
    assert _implicit_calls['run_args'].target == 'github'
    assert _implicit_calls['run_args'].check is True


def test_build_check_command_uses_callsite_namespace_and_script_path() -> None:
    _implicit_calls.clear()
    ctx = object()

    code = _implicit_run(
        ctx=ctx,
        check=True,
        config_path='tooling.toml',
        config_section='tools.sync',
        log_json=True,
    )

    assert code == 29
    assert _implicit_calls['ctx'] is ctx
    assert _implicit_calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'tools.sync',
        'log_json': True,
        'script_path': Path(__file__),
        'check': True,
    }
    assert _implicit_calls['run_args'].check is True


def test_prepare_callback_args_defaults_to_callsite_namespace_and_script_path() -> None:
    _implicit_calls.clear()
    ctx = object()

    args = _invoke_implicit_prepare(ctx)

    assert _implicit_calls['ctx'] is ctx
    assert _implicit_calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'tools.sync',
        'log_json': True,
        'script_path': Path(__file__),
        'target': 'github',
    }
    assert args.target == 'github'


def test_run_prepared_command_projects_locals_into_prepare_kwargs() -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace(target=kwargs['target'], check=kwargs['check'])

    def _fake_run(args: object) -> int:  # noqa: ANN001
        calls['run_args'] = args
        return 17

    code = run_prepared_command(
        {
            'ctx': ctx,
            'target': 'github',
            'check': True,
            'config_path': 'tooling.toml',
            'config_section': 'tools.sync',
            'log_json': True,
        },
        script_path=Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py'
        ),
        namespace={
            'prepare_cli_args': _fake_prepare_cli_args,
            '_run': _fake_run,
        },
        runner_attr='_run',
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'tools.sync',
        'log_json': True,
        'script_path': Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py'
        ),
        'target': 'github',
        'check': True,
    }
    assert calls['run_args'].target == 'github'
    assert calls['run_args'].check is True


def test_prepare_callback_args_supports_rename_overrides_and_post_prepare() -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
        }
        return TestNamespace(**payload)

    def _post_prepare(args: object) -> object:  # noqa: ANN001
        return TestNamespace(config=args.config, files=[*list(args.files), 'pkg/final.py'])

    args = prepare_callback_args(
        {
            'ctx': 'ctx',
            'pre_commit_config': '.pre-commit-fast.yaml',
            'files': ['pkg/demo.py'],
            'config_path': None,
            'config_section': None,
            'log_json': False,
        },
        script_path=Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/pre_commit/cli/scoped.py'
        ),
        prepare_args=_fake_prepare_cli_args,
        rename={'pre_commit_config': 'config'},
        overrides={'files': ['pkg/demo.py', 'pkg/extra.py']},
        post_prepare=_post_prepare,
    )

    assert calls['ctx'] == 'ctx'
    assert calls['prepare_kwargs']['config'] == '.pre-commit-fast.yaml'
    assert calls['prepare_kwargs']['files'] == ['pkg/demo.py', 'pkg/extra.py']
    assert args.config == '.pre-commit-fast.yaml'
    assert args.files == ['pkg/demo.py', 'pkg/extra.py', 'pkg/final.py']


def test_run_prepared_command_supports_rename_overrides_post_prepare_and_runner_args() -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
        }
        return TestNamespace(**payload)

    def _fake_runner(args: object, marker: object) -> int:  # noqa: ANN001
        calls['runner_args'] = (args, marker)
        return 23

    def _post_prepare(args: object) -> None:  # noqa: ANN001
        args.files = [*list(args.files), 'pkg/final.py']
        calls['post_prepare_files'] = list(args.files)

    code = run_prepared_command(
        {
            'ctx': 'ctx',
            'pre_commit_config': '.pre-commit-fast.yaml',
            'files': ['pkg/demo.py'],
            'config_path': None,
            'config_section': None,
            'log_json': False,
        },
        script_path=Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/pre_commit/cli/scoped.py'
        ),
        prepare_args=_fake_prepare_cli_args,
        runner=_fake_runner,
        rename={'pre_commit_config': 'config'},
        overrides={'files': ['pkg/demo.py', 'pkg/extra.py']},
        post_prepare=_post_prepare,
        runner_args=('tail',),
    )

    assert code == 23
    assert calls['ctx'] == 'ctx'
    assert calls['prepare_kwargs']['config'] == '.pre-commit-fast.yaml'
    assert calls['prepare_kwargs']['files'] == ['pkg/demo.py', 'pkg/extra.py']
    assert calls['post_prepare_files'] == ['pkg/demo.py', 'pkg/extra.py', 'pkg/final.py']
    assert calls['runner_args'][0].files == ['pkg/demo.py', 'pkg/extra.py', 'pkg/final.py']
    assert calls['runner_args'][1] == 'tail'


def test_run_prepared_command_accepts_replacement_args_from_post_prepare() -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['ctx'] = ctx_value
        return TestNamespace(value=kwargs['value'], check=kwargs['check'])

    def _fake_runner(args: object) -> int:  # noqa: ANN001
        calls['run_args'] = args
        return 31

    def _replace_args(args: object) -> object:  # noqa: ANN001
        return TestNamespace(value=args.value + 1, check=args.check)

    code = run_prepared_command(
        {
            'ctx': 'ctx',
            'value': 4,
            'check': True,
            'config_path': None,
            'config_section': None,
            'log_json': False,
        },
        script_path=Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
        prepare_args=_fake_prepare_cli_args,
        runner=_fake_runner,
        post_prepare=_replace_args,
    )

    assert code == 31
    assert calls['ctx'] == 'ctx'
    assert calls['run_args'].value == 5
    assert calls['run_args'].check is True


def test_run_prepared_command_ignores_non_args_post_prepare_return() -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['ctx'] = ctx_value
        return TestNamespace(value=kwargs['value'])

    def _fake_runner(args: object) -> int:  # noqa: ANN001
        calls['run_args'] = args
        return 37

    code = run_prepared_command(
        {
            'ctx': 'ctx',
            'value': 4,
            'config_path': None,
            'config_section': None,
            'log_json': False,
        },
        script_path=Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
        prepare_args=_fake_prepare_cli_args,
        runner=_fake_runner,
        post_prepare=lambda args: (setattr(args, 'value', args.value + 2),),  # noqa: B023
    )

    assert code == 37
    assert calls['ctx'] == 'ctx'
    assert calls['run_args'].value == 6


def test_run_prepared_command_requires_ctx() -> None:
    with pytest.raises(ValueError, match='command_locals must include ctx'):
        run_prepared_command(
            {},
            script_path=Path(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
            ),
        )


def test_run_prepared_command_requires_explicit_runner() -> None:
    with pytest.raises(
        ValueError, match='command runner is required; pass runner= or runner_attr='
    ):
        run_prepared_command(
            {
                'ctx': 'ctx',
                'target': 'github',
                'check': True,
                'config_path': 'tooling.toml',
                'config_section': 'tools.sync',
                'log_json': True,
            },
            script_path=Path(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
            ),
        )


def test_build_check_command_requires_explicit_runner() -> None:
    _app, run = build_check_command(app_help='Missing runner command.')

    with pytest.raises(
        ValueError, match='command runner is required; pass runner= or runner_attr='
    ):
        run(
            ctx='ctx',
            check=True,
            config_path='tooling.toml',
            config_section='tools.sync',
            log_json=True,
        )


def test_prepare_callback_args_requires_ctx() -> None:
    with pytest.raises(ValueError, match='command_locals must include ctx'):
        prepare_callback_args(
            {},
            script_path=Path(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
            ),
        )


def test_run_prepared_command_rejects_same_module_public_semantic_runner() -> None:
    with pytest.raises(
        ValueError,
        match=(
            'same-module command runner must be private when using '
            'run_prepared_command/build_check_command'
        ),
    ):
        run_prepared_command(
            {
                'ctx': 'ctx',
                'target': 'github',
                'check': True,
                'config_path': 'tooling.toml',
                'config_section': 'tools.sync',
                'log_json': True,
            },
            script_path=Path(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
            ),
            namespace=globals(),
            runner=run_public,
        )


def test_build_check_command_rejects_same_module_public_semantic_runner() -> None:
    _app, run = build_check_command(app_help='Public runner command.', runner=run_public)

    with pytest.raises(
        ValueError,
        match=(
            'same-module command runner must be private when using '
            'run_prepared_command/build_check_command'
        ),
    ):
        run(
            ctx='ctx',
            check=True,
            config_path='tooling.toml',
            config_section='tools.sync',
            log_json=True,
        )


def test_run_local_prepared_command_allows_same_module_public_semantic_runner() -> None:
    _implicit_calls.clear()

    code = run_local_prepared_command(
        {
            'ctx': 'ctx',
            'target': 'github',
            'check': True,
            'config_path': 'tooling.toml',
            'config_section': 'tools.sync',
            'log_json': True,
        },
        script_path=Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
        namespace=globals(),
        runner=run_public,
    )

    assert code == 41
    assert _implicit_calls['run_args'].target == 'github'
    assert _implicit_calls['run_args'].check is True


# ============================================================================
# Module State
# ============================================================================

_implicit_app, _implicit_run = build_check_command(app_help='Implicit test command.', runner=_run)

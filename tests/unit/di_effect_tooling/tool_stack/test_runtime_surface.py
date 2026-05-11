"""Tests for di_effect_tooling.repo.tool_stack.runtime_surface."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.tool_stack.catalog import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack.catalog import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_compose_variant_name
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Private Helpers
# ============================================================================


def _profile(
    target: str,
    *,
    variant: str = '',
    actions: object = (),
    default_args: object = (),
    example_actions: object = (),
    passthrough_actions: object = False,
) -> object:
    return ToolStackLauncherProfile(
        variant=variant,
        target=target,
        actions=tuple(actions),
        default_args=tuple(default_args),
        example_actions=tuple(example_actions),
        passthrough_actions=passthrough_actions,
    )


def _entry(
    name: str,
    compose: object = (),
    launcher: object = 'readme-only',
    launcher_profiles: object = (),
) -> object:
    return ToolStackRegistryEntry(
        name=name,
        area='runtime_foundations',
        tier='extended',
        proof_lane='manual',
        default_enabled=False,
        readme=f'tools/{name}/README.md',
        compose=tuple(compose),
        launcher=launcher,
        launcher_profiles=tuple(launcher_profiles),
    )


# ============================================================================
# Tests
# ============================================================================


def test_tool_stack_compose_variant_name_normalizes_filename() -> None:
    assert (
        tool_stack_compose_variant_name('tools/bi/docker-compose.metabase.yml', 'bi') == 'metabase'
    )


def test_tool_stack_runtime_surface_compose_stack_is_launchable() -> None:
    surface = tool_stack_runtime_surface(
        _entry(
            'integration',
            compose=('tools/integration/docker-compose.integration.yml',),
            launcher='compose',
        )
    )

    assert surface.launcher == 'compose'
    assert surface.unified_launcher is True
    assert surface.compose_backed is True
    assert surface.variant_names == ('integration',)


def test_tool_stack_runtime_surface_autonomy_is_profiled_command() -> None:
    surface = tool_stack_runtime_surface(
        _entry(
            'autonomy',
            compose=(
                'tools/autonomy/docker-compose.autonomy-dev.yml',
                'tools/autonomy/docker-compose.temporal.yml',
            ),
            launcher='command',
            launcher_profiles=(
                _profile(
                    'di-effect repo autonomy runtime-manager',
                    variant='autonomy-dev',
                    actions=(
                        'start',
                        'stop',
                        'restart',
                        'status',
                        'doctor',
                        'recover',
                        'reap-orphans',
                    ),
                ),
                _profile(
                    'di-effect repo temporal runtime',
                    variant='temporal',
                    actions=('start', 'stop', 'restart', 'status', 'doctor', 'recover'),
                ),
            ),
        )
    )

    assert surface.launcher == 'command'
    assert surface.delegated_launcher is True
    assert surface.compose_backed is True
    assert surface.multi_variant is True
    assert surface.variant_names == ('autonomy-dev', 'temporal')


def test_tool_stack_runtime_surface_command_stack_uses_declared_target() -> None:
    surface = tool_stack_runtime_surface(
        _entry(
            'alpha',
            launcher='command',
            launcher_profiles=(
                _profile(
                    'di-effect demo cli',
                    example_actions=('doctor',),
                    passthrough_actions=True,
                ),
            ),
        )
    )

    assert surface.launcher == 'command'
    assert surface.launcher_targets == ('di-effect demo cli',)
    assert surface.unified_launcher is True
    assert surface.launcher_profiles[0].passthrough_actions is True


def test_tool_stack_runtime_surface_readme_only_marks_gap() -> None:
    surface = tool_stack_runtime_surface(_entry('alpha'))

    assert surface.launcher == 'readme-only'
    assert surface.unified_launcher is False
    assert surface.launcher_targets == ('tools/alpha/README.md',)

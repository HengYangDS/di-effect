"""Tests for di_effect_tooling.repo.tool_stack_runtime_surface."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_compose_variant_name
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Helpers
# ============================================================================


def _profile(
    target: str,
    *,
    variant: str = '',
    actions=(),
    action_aliases=(),
    default_args=(),
    example_actions=(),
    passthrough_actions=False,
    forward_action=True,
):
    return ToolStackLauncherProfile(
        variant=variant,
        target=target,
        actions=tuple(actions),
        action_aliases=tuple(action_aliases),
        default_args=tuple(default_args),
        example_actions=tuple(example_actions),
        passthrough_actions=passthrough_actions,
        forward_action=forward_action,
    )


def _entry(name: str, compose=(), launcher='readme-only', launcher_profiles=()):
    return ToolStackRegistryEntry(
        name=name,
        area='runtime_foundations',
        tier='extended',
        proof_lane='manual',
        default_enabled=False,
        readme='tools/{0}/README.md'.format(name),
        compose=tuple(compose),
        launcher=launcher,
        launcher_profiles=tuple(launcher_profiles),
    )


# ============================================================================
# Tests
# ============================================================================


def test_tool_stack_compose_variant_name_normalizes_filename():
    assert (
        tool_stack_compose_variant_name('tools/bi/docker-compose.metabase.yml', 'bi') == 'metabase'
    )


def test_tool_stack_runtime_surface_compose_stack_is_launchable():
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


def test_tool_stack_runtime_surface_autonomy_is_runtime_manager():
    surface = tool_stack_runtime_surface(
        _entry(
            'autonomy',
            compose=(
                'tools/autonomy/docker-compose.autonomy-dev.yml',
                'tools/autonomy/docker-compose.temporal.yml',
            ),
            launcher='runtime-manager',
            launcher_profiles=(
                _profile(
                    'scripts.maintenance.manage_autonomy_runtime',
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
                    'scripts.maintenance.manage_temporal_runtime',
                    variant='temporal',
                    actions=('start', 'stop', 'restart', 'status', 'doctor', 'recover'),
                ),
            ),
        )
    )

    assert surface.launcher == 'runtime-manager'
    assert surface.delegated_launcher is True
    assert surface.compose_backed is True
    assert surface.multi_variant is True
    assert surface.variant_names == ('autonomy-dev', 'temporal')


def test_tool_stack_runtime_surface_module_stack_uses_declared_target():
    surface = tool_stack_runtime_surface(
        _entry(
            'alpha',
            launcher='module',
            launcher_profiles=(
                _profile(
                    'demo.module.cli',
                    example_actions=('doctor',),
                    passthrough_actions=True,
                ),
            ),
        )
    )

    assert surface.launcher == 'module'
    assert surface.launcher_targets == ('demo.module.cli',)
    assert surface.unified_launcher is True
    assert surface.launcher_profiles[0].passthrough_actions is True


def test_tool_stack_runtime_surface_readme_only_marks_gap():
    surface = tool_stack_runtime_surface(_entry('alpha'))

    assert surface.launcher == 'readme-only'
    assert surface.unified_launcher is False
    assert surface.launcher_targets == ('tools/alpha/README.md',)

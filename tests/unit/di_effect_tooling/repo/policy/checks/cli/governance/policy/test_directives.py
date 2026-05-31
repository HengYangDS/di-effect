"""Tests for the agent-directives governance check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.fingerprint as fingerprint_surface
import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy as surface
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    build_required_autonomous_convergence_protocol,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    required_autonomous_convergence_rules_projection,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Test Data
# ============================================================================

_OWNER_MODULES = ('di_effect_cli.control_plane.commands.lease._runtime.boundary',)
_DELETED_MODULES = (
    'di_effect_cli.control_plane.commands.lease._runtime_facade',
    'di_effect_cli.control_plane.commands.lease._runtime.acquire',
)
_ROLLOUT_OWNER_MODULES = ('di_effect_tooling.repo.autonomy.rollout.planning.primitives.model',)
_ROLLOUT_DELETED_MODULES = ('di_effect_tooling.repo.autonomy.rollout.assembly.full.kinds.registry',)
_COMMAND_REGISTRY_OWNER_PATH = CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH.as_posix()
_COMMAND_REGISTRY_MANIFEST_PATH = CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()
_COMMAND_REGISTRY_EXTENSION_DIR = CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.as_posix()
_CLI_COMMAND_REGISTRY_CATALOG_PATH = CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH.as_posix()
_DIRECTIVE_PATH = Path('docs/_meta/agent_directives/command_plane_convergence.json')

# ============================================================================
# Private Helpers
# ============================================================================


def _write_module(root: Path, module_name: str, body: str = 'VALUE = 1\n') -> None:
    """Write one package source module."""
    rel = Path(*module_name.split('.')).with_suffix('.py')
    path = _source_root_for_module(root, module_name) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding='utf-8')


def _source_root_for_module(root: Path, module_name: str) -> Path:
    """Return the package source root for one fixture module."""
    if module_name.startswith('di_effect_cli.'):
        return root / 'packages' / 'di-effect-cli' / 'src'
    if module_name.startswith('di_effect_tooling.'):
        return root / 'packages' / 'di-effect-tooling' / 'src'
    return root


def _write_directive(root: Path, *, revision: int = 5) -> None:
    """Write one valid command-plane directive fixture."""
    directive_path = root / _DIRECTIVE_PATH
    directive_path.parent.mkdir(parents=True)
    write_json_mapping(
        directive_path,
        {
            'directive_id': 'repo.command_plane_convergence',
            'revision': revision,
            'end_state': {
                'public_entrypoint': COMMAND_PLANE_PUBLIC_ENTRYPOINT,
                'command_registry_path': _COMMAND_REGISTRY_OWNER_PATH,
                'projection_only_roots': [],
                'noncanonical_aliases': False,
            },
            'governed_path_prefixes': [
                'AGENTS.md',
                'README.md',
                '.githooks/',
                'docs/',
                'packages/di-effect-cli/',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/',
                'rules/agents/',
            ],
            'runtime_projection': {
                'python_module_governance': {
                    'policy_gates': [
                        'di-effect repo check layout governed-python',
                        'di-effect repo check layout module-layout',
                        'di-effect repo check layout githooks',
                        'di-effect repo check governance public-api-registry',
                    ],
                    'rules': [
                        'new Python files must be module-layout governed before merge',
                        (
                            '.githooks Python surfaces follow the same module-layout, '
                            'section-layout, and alias-boundary discipline as packages'
                        ),
                    ],
                },
                'sync_state_contract': {
                    'event_stream_role': 'event-bus',
                    'delivery': 'poll-cursor',
                    'poll_tool': 'control_plane_sync_state',
                    'ack_tool': 'control_plane_observe',
                    'mutation_preflight_gate': 'fail-closed',
                    'top_level_fields': [
                        'event_stream',
                        'token',
                        'agents',
                        'selected_agent',
                        'reasons',
                        'followups',
                    ],
                    'agent_state_fields': [
                        'agent_id',
                        'progress_phase',
                        'progress_summary',
                        'progress_next_step',
                        'progress_owned_paths',
                        'progress_revision',
                        'directive_id',
                        'directive_revision',
                        'unread_count',
                        'observed_event_id',
                        'observed_ts',
                    ],
                    'required_reasons': [
                        'selected-agent-unread',
                        'selected-agent-directive-drift',
                        'selected-agent-missing-heartbeat',
                        'selected-agent-stale-heartbeat',
                        'selected-agent-stale-progress',
                    ],
                    'refresh_followups': ['observe', 'pulse'],
                },
                'autonomous_convergence_protocol': (
                    build_required_autonomous_convergence_protocol()
                ),
                'collaboration_arbitration': {
                    'decision_authority': 'agent-owned',
                    'default_resolution': 'evaluate-then-absorb-compatible-peer-changes',
                    'required_sequence': [
                        'detect-peer-change',
                        'evaluate-against-tao-ssot-and-policy',
                        'accept-compatible-direction',
                        'integrate-without-overwriting-peer-work',
                        'record-evidence',
                    ],
                    'ask_user_only_when': [
                        'acceptance would overwrite peer or user work',
                        'directions are mutually exclusive after authority evaluation',
                        'available evidence is insufficient',
                        'security-sensitive authority changes',
                    ],
                    'evidence_required': [
                        'source diff',
                        'SSOT reference',
                        'policy gate evidence',
                    ],
                    'forbidden_patterns': [
                        'ask the Human to choose between compatible technical directions',
                        'pause only because a peer touched the same semantic surface',
                        'overwrite peer changes instead of integrating',
                        'create wrapper shells to avoid choosing a canonical owner',
                    ],
                },
                'module_boundaries': {
                    'lease_command_runtime': {
                        'owner_seams': list(_OWNER_MODULES),
                        'deleted_modules': list(_DELETED_MODULES),
                        'deleted_paths': [
                            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/_runtime/acquire.py'
                        ],
                        'import_scan_roots': [
                            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease'
                        ],
                        'owner_surface': (
                            'di_effect_cli.control_plane.commands.lease._runtime.boundary.'
                            'lease_support_dependencies'
                        ),
                    },
                    'autonomy_rollout_kernel': {
                        'owner_seams': list(_ROLLOUT_OWNER_MODULES),
                        'deleted_modules': list(_ROLLOUT_DELETED_MODULES),
                        'deleted_paths': [
                            (
                                'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/'
                                'rollout/assembly/full/kinds/registry.py'
                            )
                        ],
                        'import_scan_roots': [
                            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout'
                        ],
                        'owner_surfaces': [
                            (
                                'di_effect_tooling.repo.autonomy.rollout.planning.primitives.model.'
                                'StageCommandSpec'
                            )
                        ],
                    },
                },
            },
        },
        sort_keys=False,
    )


def _load_directive(root: Path) -> dict:
    return dict(surface.load_json_mapping(root / _DIRECTIVE_PATH))


def _write_directive_payload(root: Path, payload: dict) -> None:
    write_json_mapping(root / _DIRECTIVE_PATH, payload, sort_keys=False)


def _directive_issue(message: str) -> str:
    return f'{_DIRECTIVE_PATH.as_posix()}: {message}'


def _write_rules(
    root: Path,
    *,
    revision: int = 5,
    include_autonomous_convergence: bool = True,
) -> None:
    """Write one directive rules projection fixture."""
    rules_path = root / 'rules' / 'agents' / 'directives' / 'active.md'
    rules_path.parent.mkdir(parents=True, exist_ok=True)
    autonomous_projection = required_autonomous_convergence_rules_projection()
    rules_path.write_text(
        (
            f'# Active Agent Directives\n\n### `repo.command_plane_convergence` rev {revision}\n\n'
            f'{autonomous_projection if include_autonomous_convergence else ""}'
            'Collaboration arbitration: agents own the default technical decision.\n'
        ),
        encoding='utf-8',
    )


def _write_valid_owner_modules(root: Path) -> None:
    """Write all canonical lease owner seam modules."""
    for module_name in _OWNER_MODULES:
        body = 'def lease_support_dependencies():\n    return object()\n'
        _write_module(root, module_name, body)
    for module_name in _ROLLOUT_OWNER_MODULES:
        body = 'class StageCommandSpec:\n    pass\n'
        _write_module(root, module_name, body)


def _write_valid_directive_repo(root: Path) -> None:
    """Write one valid directive fixture tree."""
    _write_valid_owner_modules(root)
    _write_valid_command_registry_authority(root)
    _write_valid_sync_state_runtime_gates(root)
    _write_directive(root)
    _write_rules(root)


def _write_valid_command_registry_authority(root: Path) -> None:
    """Write minimal CLI-owned command registry authority fixtures."""
    _write_path(
        root,
        _CLI_COMMAND_REGISTRY_CATALOG_PATH,
        'def iter_command_plane_command_specs():\n    return ()\n',
    )
    _write_path(
        root,
        _COMMAND_REGISTRY_MANIFEST_PATH,
        (
            '{\n'
            '  "version": 1,\n'
            '  "authority": '
            f'"{_COMMAND_REGISTRY_MANIFEST_PATH}",\n'
            '  "public_entrypoint": '
            f'"{COMMAND_PLANE_PUBLIC_ENTRYPOINT}",\n'
            '  "command_defaults": {"kind": "callable", "load_module": "", "prefix": [], '
            '"app_attr": "app", "callable_attr": "main", "doc_module": "", "example": "", '
            '"changed_scope_guidance": null, "bound_module_aliases": []},\n'
            '  "groups": [],\n'
            '  "commands": [\n'
            '    {"path": ["docs", "release", "bump"], "module": "docs.release.bump", "help": "bump"},\n'
            '    {"path": ["docs", "release", "prepare"], "module": "docs.release.prepare", "help": "prepare"},\n'
            '    {"path": ["docs", "release", "scaffold"], "module": "docs.release.scaffold", "help": "scaffold"}\n'
            '  ]\n'
            '}\n'
        ),
    )
    _write_path(
        root,
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/'
            'command_plane_registry/catalog.py'
        ),
        'def iter_command_plane_command_specs():\n    return ()\n',
    )


def _write_valid_sync_state_runtime_gates(root: Path) -> None:
    """Write minimal runtime gate modules required by the directive policy."""
    _write_path(
        root,
        (
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
            'observation/command.py'
        ),
        (
            'def resolve_agent_mutation_gate():\n'
            '    _mutation_gate_sync_state()\n'
            '    return _sync_state_mutation_gate()\n\n'
            'def _mutation_gate_sync_state():\n'
            '    return sync_state_payload()\n\n'
            'def _sync_state_mutation_gate():\n'
            "    return sync_state.get('blocked') or sync_state.get('refresh_required') or "
            "sync_state.get('followups')\n"
        ),
    )
    _write_path(
        root,
        ('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/control_plane/preflight.py'),
        (
            'def mutation_preflight_payload():\n'
            '    _sync_state_preflight_blocking_reasons(sync_state={})\n'
            '    return _mutation_preflight_remediation(sync_state={})\n\n'
            'def _sync_state_preflight_blocking_reasons(sync_state):\n'
            "    return sync_state.get('blocked') or sync_state.get('refresh_required')\n\n"
            'def _mutation_preflight_remediation(sync_state):\n'
            '    return _sync_state_followups(sync_state)\n'
        ),
    )


def _write_path(root: Path, rel_path: str, body: str) -> None:
    """Write one repository-relative fixture file."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_agent_directive_issues_accepts_valid_projection(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)

    assert surface.collect_agent_directive_issues(tmp_path) == []


def test_agent_directives_fingerprint_tracks_registry_extensions(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    before = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)
    extension_path = tmp_path / _COMMAND_REGISTRY_EXTENSION_DIR / 'demo.json'
    extension_path.parent.mkdir(parents=True, exist_ok=True)
    extension_path.write_text(
        (
            '{\n'
            '  "version": 1,\n'
            f'  "authority": "{extension_path.relative_to(tmp_path).as_posix()}",\n'
            '  "groups": [],\n'
            '  "commands": []\n'
            '}\n'
        ),
        encoding='utf-8',
    )

    after = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)

    assert before is not None
    assert after is not None
    assert after != before


def test_agent_directives_fingerprint_tracks_import_scan_roots(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    before = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)
    _write_path(
        tmp_path,
        ('packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/scan_probe.py'),
        'VALUE = 1\n',
    )

    after = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)

    assert before is not None
    assert after is not None
    assert after != before


def test_agent_directives_fingerprint_ignores_runtime_cache_directories(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    before = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)
    pycache = (
        tmp_path
        / 'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/__pycache__'
    )
    pycache.mkdir()
    (pycache / 'scan_probe.cpython-312.pyc').write_bytes(b'cache')
    (pycache / 'shadow.py').write_text('VALUE = 2\n', encoding='utf-8')

    after = fingerprint_surface.compute_agent_directives_fingerprint(tmp_path)

    assert before is not None
    assert after == before


def test_agent_directives_fingerprint_is_worktree_neutral(tmp_path: Path) -> None:
    first_root = tmp_path / 'first'
    second_root = tmp_path / 'second'
    _write_valid_directive_repo(first_root)
    _write_valid_directive_repo(second_root)

    assert fingerprint_surface.compute_agent_directives_fingerprint(
        first_root
    ) == fingerprint_surface.compute_agent_directives_fingerprint(second_root)


def test_collect_agent_directive_issues_flags_command_registry_path_drift(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['end_state']['command_registry_path'] = 'packages/di-effect-tooling'
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(f'end_state.command_registry_path must be {_COMMAND_REGISTRY_OWNER_PATH}')
    ]


def test_collect_agent_directive_issues_flags_public_entrypoint_drift(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['end_state']['public_entrypoint'] = 'demo-cli'
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(f'end_state.public_entrypoint must be {COMMAND_PLANE_PUBLIC_ENTRYPOINT}')
    ]


def test_collect_agent_directive_issues_flags_tooling_registry_fragments(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_path(
        tmp_path,
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/'
            'command_plane_registry/fragments/public/docs.py'
        ),
        'DOCS_COMMAND_SPECS = ()\n',
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'tooling command registry fragment must not exist: '
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/'
            'command_plane_registry/fragments/public/docs.py'
        )
    ]


def test_collect_agent_directive_issues_flags_missing_cli_registry_manifest(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    (tmp_path / _COMMAND_REGISTRY_MANIFEST_PATH).unlink()

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            f'missing CLI command registry manifest: {_COMMAND_REGISTRY_MANIFEST_PATH}'
        )
    ]


def test_collect_agent_directive_issues_flags_incomplete_cli_registry_manifest(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_path(
        tmp_path,
        _COMMAND_REGISTRY_MANIFEST_PATH,
        (
            '{\n'
            '  "version": 1,\n'
            '  "authority": '
            f'"{_COMMAND_REGISTRY_MANIFEST_PATH}",\n'
            '  "public_entrypoint": '
            f'"{COMMAND_PLANE_PUBLIC_ENTRYPOINT}",\n'
            '  "command_defaults": {"kind": "callable", "load_module": "", "prefix": [], '
            '"app_attr": "app", "callable_attr": "main", "doc_module": "", "example": "", '
            '"changed_scope_guidance": null, "bound_module_aliases": []},\n'
            '  "groups": [],\n'
            '  "commands": [\n'
            '    {"path": ["docs", "release", "bump"], "module": "docs.release.bump", "help": "bump"}\n'
            '  ]\n'
            '}\n'
        ),
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue('CLI command registry manifest missing tool_id docs.release.prepare'),
        _directive_issue('CLI command registry manifest missing tool_id docs.release.scaffold'),
    ]


def test_collect_agent_directive_issues_flags_cli_registry_public_entrypoint_drift(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_path(
        tmp_path,
        _COMMAND_REGISTRY_MANIFEST_PATH,
        (
            '{\n'
            '  "version": 1,\n'
            '  "authority": '
            f'"{_COMMAND_REGISTRY_MANIFEST_PATH}",\n'
            '  "public_entrypoint": "demo-cli",\n'
            '  "commands": [\n'
            '    {"tool_id": "docs.release.bump"},\n'
            '    {"tool_id": "docs.release.prepare"},\n'
            '    {"tool_id": "docs.release.scaffold"}\n'
            '  ]\n'
            '}\n'
        ),
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            f'CLI command registry manifest public_entrypoint must be {COMMAND_PLANE_PUBLIC_ENTRYPOINT}'
        )
    ]


def test_collect_agent_directive_issues_flags_cli_check_registry_overrides(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    extension_path = f'{_COMMAND_REGISTRY_EXTENSION_DIR}/demo_checks.json'
    extension_authority = (tmp_path / extension_path).relative_to(Path.cwd()).as_posix()
    _write_path(
        tmp_path,
        extension_path,
        (
            '{\n'
            '  "version": 1,\n'
            f'  "authority": "{extension_authority}",\n'
            '  "command_defaults": {"kind": "callable", "prefix": [], '
            '"callable_attr": "CLI_CHECK"},\n'
            '  "groups": [],\n'
            '  "commands": []\n'
            '}\n'
        ),
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'CLI command registry JSON must not use callable_attr CLI_CHECK: '
            f'{extension_path}:$.command_defaults'
        )
    ]


def test_collect_agent_directive_issues_flags_invalid_json_payload(tmp_path: Path) -> None:
    directive_root = tmp_path / 'docs' / '_meta' / 'agent_directives'
    directive_root.mkdir(parents=True)
    (directive_root / 'command_plane_convergence.json').write_text(
        "{'directive_id': 'repo.command_plane_convergence'}\n",
        encoding='utf-8',
    )
    _write_rules(tmp_path)

    issues = surface.collect_agent_directive_issues(tmp_path)

    assert issues
    assert issues[0].startswith(_directive_issue('invalid JSON directive payload:'))


def test_collect_agent_directive_issues_flags_rules_revision_drift(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_rules(tmp_path, revision=4)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'rules/agents/directives/active.md is missing active directive heading '
            "'### `repo.command_plane_convergence` rev 5'"
        )
    ]


def test_collect_agent_directive_issues_flags_empty_rules_projection(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    (tmp_path / 'rules' / 'agents' / 'directives' / 'active.md').write_text(
        '',
        encoding='utf-8',
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'rules/agents/directives/active.md is missing active directive heading '
            "'### `repo.command_plane_convergence` rev 5'"
        ),
        _directive_issue(
            'rules/agents/directives/active.md is missing autonomous convergence projection'
        ),
        _directive_issue(
            'rules/agents/directives/active.md is missing collaboration arbitration projection'
        ),
    ]


def test_collect_agent_directive_issues_flags_missing_sync_state_contract(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['runtime_projection'].pop('sync_state_contract')
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue('missing runtime_projection.sync_state_contract')
    ]


def test_collect_agent_directive_issues_flags_incomplete_sync_state_contract(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['runtime_projection']['sync_state_contract']['agent_state_fields'].remove(
        'observed_event_id'
    )
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'runtime_projection.sync_state_contract.agent_state_fields missing observed_event_id'
        )
    ]


def test_collect_agent_directive_issues_flags_missing_collaboration_arbitration(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['runtime_projection'].pop('collaboration_arbitration')
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue('missing runtime_projection.collaboration_arbitration')
    ]


def test_collect_agent_directive_issues_flags_missing_autonomous_convergence_projection(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_rules(tmp_path, include_autonomous_convergence=False)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'rules/agents/directives/active.md is missing autonomous convergence projection'
        )
    ]


def test_collect_agent_directive_issues_flags_incomplete_collaboration_arbitration(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['runtime_projection']['collaboration_arbitration']['ask_user_only_when'] = [
        'acceptance would overwrite peer or user work',
    ]
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'runtime_projection.collaboration_arbitration.ask_user_only_when missing '
            'mutually exclusive, insufficient, security'
        )
    ]


def test_collect_agent_directive_issues_flags_missing_githooks_governed_prefix(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['governed_path_prefixes'].remove('.githooks/')
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue('governed_path_prefixes missing .githooks/')
    ]


def test_collect_agent_directive_issues_flags_missing_githooks_layout_gate(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    gates = payload['runtime_projection']['python_module_governance']['policy_gates']
    gates.remove('di-effect repo check layout githooks')
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'runtime_projection.python_module_governance.policy_gates missing '
            'di-effect repo check layout githooks'
        )
    ]


def test_collect_agent_directive_issues_flags_missing_githooks_parity_rule(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    payload['runtime_projection']['python_module_governance']['rules'] = [
        'new Python files must be module-layout governed before merge'
    ]
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'runtime_projection.python_module_governance.rules missing .githooks packages '
            'parity rule with module-layout or section-layout'
        )
    ]


def test_collect_agent_directive_issues_flags_sync_state_tool_drift(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    payload = _load_directive(tmp_path)
    contract = payload['runtime_projection']['sync_state_contract']
    contract['poll_tool'] = 'legacy_sync'
    contract.pop('ack_tool')
    contract.pop('mutation_preflight_gate')
    _write_directive_payload(tmp_path, payload)

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'runtime_projection.sync_state_contract.poll_tool must be control_plane_sync_state'
        ),
        _directive_issue(
            'runtime_projection.sync_state_contract.ack_tool must be control_plane_observe'
        ),
        _directive_issue(
            'runtime_projection.sync_state_contract.mutation_preflight_gate must be fail-closed'
        ),
    ]


def test_collect_agent_directive_issues_flags_cli_sync_state_gate_drift(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_path(
        tmp_path,
        (
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
            'observation/command.py'
        ),
        'def resolve_agent_mutation_gate():\n    return None\n\n'
        'def _mutation_gate_sync_state():\n'
        '    return sync_state_payload()\n\n'
        'def _sync_state_mutation_gate():\n'
        "    return sync_state.get('blocked') or sync_state.get('refresh_required') or "
        "sync_state.get('followups')\n",
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'sync-state runtime gate '
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
            'observation/command.py.resolve_agent_mutation_gate missing token '
            '_mutation_gate_sync_state'
        ),
        _directive_issue(
            'sync-state runtime gate '
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/'
            'observation/command.py.resolve_agent_mutation_gate missing token '
            '_sync_state_mutation_gate'
        ),
    ]


def test_collect_agent_directive_issues_flags_mcp_sync_state_gate_drift(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_path(
        tmp_path,
        ('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/control_plane/preflight.py'),
        (
            'def mutation_preflight_payload():\n'
            '    _sync_state_preflight_blocking_reasons(sync_state={})\n'
            '    return _mutation_preflight_remediation(sync_state={})\n\n'
            'def _sync_state_preflight_blocking_reasons(sync_state):\n'
            "    return sync_state.get('blocked')\n\n"
            'def _mutation_preflight_remediation(sync_state):\n'
            '    return _sync_state_followups(sync_state)\n'
        ),
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        _directive_issue(
            'sync-state runtime gate '
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/control_plane/'
            'preflight.py._sync_state_preflight_blocking_reasons missing token refresh_required'
        )
    ]


def test_collect_agent_directive_issues_flags_deleted_runtime_surface(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_module(
        tmp_path,
        'di_effect_cli.control_plane.commands.lease._runtime.acquire',
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        (
            'repo.command_plane_convergence.lease_command_runtime: deleted module exists at '
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/_runtime/acquire.py: '
            'di_effect_cli.control_plane.commands.lease._runtime.acquire'
        ),
        (
            'repo.command_plane_convergence.lease_command_runtime: deleted path exists: '
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/_runtime/acquire.py'
        ),
    ]


def test_collect_agent_directive_issues_flags_deleted_module_import(tmp_path: Path) -> None:
    _write_valid_directive_repo(tmp_path)
    _write_module(
        tmp_path,
        'di_effect_cli.control_plane.commands.lease.leases',
        'from di_effect_cli.control_plane.commands.lease._runtime import acquire\n',
    )

    assert surface.collect_agent_directive_issues(tmp_path) == [
        (
            'repo.command_plane_convergence.lease_command_runtime: deleted module import in '
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease/leases.py: '
            'di_effect_cli.control_plane.commands.lease._runtime.acquire -> '
            'di_effect_cli.control_plane.commands.lease._runtime.acquire'
        )
    ]


def test_collect_agent_directive_issues_accepts_generic_rollout_boundary(
    tmp_path: Path,
) -> None:
    _write_valid_directive_repo(tmp_path)

    assert surface.collect_agent_directive_issues(tmp_path) == []

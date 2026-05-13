# DEC Implementation Link Registry

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Scope**: authored DEC-to-implementation mapping and derived implementation-to-DEC mapping
- **Reference map**: [DEC Index](README.md)

Canonical registry used by
`packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/dec_code_links.py`
([source][ref-1]) to validate DEC and implementation linkage consistency in both directions. The
DEC-to-implementation table is authored; the implementation-to-DEC table is derived from it with
`--update-derived`.

---

## DEC to Implementation Mapping

| DEC     | Implementation Paths                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Impact                                |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| DEC-001 | [`openspec/specs`](../../openspec/specs)<br>[`openspec/changes`](../../openspec/changes)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change)                                                                                                                                                                                                   | Governs DEC-001 implementation paths. |
| DEC-003 | [`tools/likec4`](../../tools/likec4)<br>[`packages/di-effect-tooling/src/di_effect_tooling/tools/likec4`](../../packages/di-effect-tooling/src/di_effect_tooling/tools/likec4)                                                                                                                                                                                                                                                                                                                                                                                                                             | Governs DEC-003 implementation paths. |
| DEC-004 | [`.config/lint/python/import-linter.ini`](../../.config/lint/python/import-linter.ini)<br>[`packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py`](../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/architecture`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture)                                                                                                                                                                                             | Governs DEC-004 implementation paths. |
| DEC-008 | [`openspec/config.yaml`](../../openspec/config.yaml)<br>[`packages/di-effect-tooling/src/di_effect_tooling/openspec`](../../packages/di-effect-tooling/src/di_effect_tooling/openspec)<br>[`packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`](../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py)<br>[`tools/agentic`](../../tools/agentic)                                                                                                                                                                                                     | Governs DEC-008 implementation paths. |
| DEC-009 | [`.config/tooling/repo/work_tracking.toml`](../../.config/tooling/repo/work_tracking.toml)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree)<br>[`packages/di-effect-tooling/src/di_effect_tooling/work_tracking`](../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking)                                                                                                                                                                                                               | Governs DEC-009 implementation paths. |
| DEC-010 | [`system/tao.md`](../../system/tao.md)<br>[`packages/di-effect-governance/src/di_effect_governance/kernel`](../../packages/di-effect-governance/src/di_effect_governance/kernel)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py)                                                                                                                                                           | Governs DEC-010 implementation paths. |
| DEC-011 | [`rules/agents/directives.md`](../../rules/agents/directives.md)<br>[`docs/_meta/agent_directives/command_plane_convergence.json`](../_meta/agent_directives/command_plane_convergence.json)<br>[`packages/di-effect-cli/src/di_effect_cli/command_plane`](../../packages/di-effect-cli/src/di_effect_cli/command_plane)<br>[`packages/di-effect-cli/src/di_effect_cli/control_plane`](../../packages/di-effect-cli/src/di_effect_cli/control_plane)<br>[`packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane) | Governs DEC-011 implementation paths. |

## Implementation to DEC Mapping

| Implementation Path                                                                                                                                                                                                                                          | DECs    |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------- |
| [`.config/lint/python/import-linter.ini`](../../.config/lint/python/import-linter.ini)                                                                                                                                                                       | DEC-004 |
| [`.config/tooling/repo/work_tracking.toml`](../../.config/tooling/repo/work_tracking.toml)                                                                                                                                                                   | DEC-009 |
| [`docs/_meta/agent_directives/command_plane_convergence.json`](../_meta/agent_directives/command_plane_convergence.json)                                                                                                                                     | DEC-011 |
| [`openspec/changes`](../../openspec/changes)                                                                                                                                                                                                                 | DEC-001 |
| [`openspec/config.yaml`](../../openspec/config.yaml)                                                                                                                                                                                                         | DEC-008 |
| [`openspec/specs`](../../openspec/specs)                                                                                                                                                                                                                     | DEC-001 |
| [`packages/di-effect-cli/src/di_effect_cli/command_plane`](../../packages/di-effect-cli/src/di_effect_cli/command_plane)                                                                                                                                     | DEC-011 |
| [`packages/di-effect-cli/src/di_effect_cli/control_plane`](../../packages/di-effect-cli/src/di_effect_cli/control_plane)                                                                                                                                     | DEC-011 |
| [`packages/di-effect-governance/src/di_effect_governance/kernel`](../../packages/di-effect-governance/src/di_effect_governance/kernel)                                                                                                                       | DEC-010 |
| [`packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py`](../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py)                                                                                             | DEC-004 |
| [`packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`](../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py)                                                                                           | DEC-008 |
| [`packages/di-effect-tooling/src/di_effect_tooling/openspec`](../../packages/di-effect-tooling/src/di_effect_tooling/openspec)                                                                                                                               | DEC-008 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/architecture`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture)                                                                                                             | DEC-004 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane)                                                                                                           | DEC-011 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change)                                                                                                       | DEC-001 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec)                                                                                                           | DEC-001 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py) | DEC-010 |
| [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree)                                                                                                           | DEC-009 |
| [`packages/di-effect-tooling/src/di_effect_tooling/tools/likec4`](../../packages/di-effect-tooling/src/di_effect_tooling/tools/likec4)                                                                                                                       | DEC-003 |
| [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking`](../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking)                                                                                                                     | DEC-009 |
| [`rules/agents/directives.md`](../../rules/agents/directives.md)                                                                                                                                                                                             | DEC-011 |
| [`system/tao.md`](../../system/tao.md)                                                                                                                                                                                                                       | DEC-010 |
| [`tools/agentic`](../../tools/agentic)                                                                                                                                                                                                                       | DEC-008 |
| [`tools/likec4`](../../tools/likec4)                                                                                                                                                                                                                         | DEC-003 |

## Maintenance Notes

- Edit the DEC-to-implementation table only.
- Regenerate the implementation-to-DEC table with
  `di-effect docs check quality dec-code-links --update-derived`.
- Prefer stable package, config, spec, tool, or rules paths over transient artifacts.
- Keep DEC IDs canonical (`DEC-###`).

---

## Version History

| Version | Date       | Change                                   |
| ------- | ---------- | ---------------------------------------- |
| 1.0     | 2026-05-12 | Initial DEC implementation link registry |

[ref-1]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/dec_code_links.py

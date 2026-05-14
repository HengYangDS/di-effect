# Studies Archive

- **Last Updated**: 2026-05-14
- **Status**: Archival note
- **Purpose**: record retired studies topology without preserving it as active navigation.

The previous `docs/studies` corpus was retired during the research-kernel rewrite. It contained a
large DolphinDB evaluation tree, a large platform governance tree, a creative-mode template, one
format-template example, and a prior control-plane operating-model archive note.

## Retired Topology

| Retired path                                  | Replacement                                                                                                      |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `vendors/dolphindb/**`                        | [DolphinDB Evaluation Dossier](../dossiers/dolphindb-evaluation.md)                                              |
| `platform/governance/**`                      | [Platform Governance Patterns Dossier](../dossiers/platform-governance-patterns.md)                              |
| `creative-mode-template.md`                   | [Research Lifecycle](../research-lifecycle.md) and [Research Dossier Template](../templates/research-dossier.md) |
| `format_templates/config.example.toml`        | retained as a governed format-template schema fixture, not as study content                                      |
| `archive/control-plane-operating-model-v1.md` | no active replacement under studies; control-plane truth belongs outside exploratory research                    |

## Retirement Reason

The old tree carried useful research, but its form created excessive entropy:

- hundreds of thin files for two research topics;
- stale manual counts and broken navigation;
- exploratory findings written like binding platform standards;
- compatibility pressure to preserve paths that were not owner truth.

The replacement is extraction, not forwarding. Recover retired material through git history only
when new evidence justifies reopening a dossier.

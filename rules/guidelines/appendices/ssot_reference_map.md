# SSOT Reference Map

Stable, high-value pointers for policies and registries referenced in this guide.

Note: This appendix is distinct from the SSOT metadata Reference map field. Metadata Reference map
points to the domain map (or the parent document for split sections).

---

## Reference Map

- SSOT root: `docs/`
- ADR-032 Compatibility Base Boundary: `docs/adr/accepted/\1.md`
- Package Metadata Policy:
  [`docs/guides/reference/package-metadata-policy.md`](../../../docs/guides/reference/package-metadata-policy.md)
- CLI Config Precedence:
  [`docs/guides/reference/cli-config-precedence.md`](../../../docs/guides/reference/cli-config-precedence.md)
- Runbook Registry:
  [`docs/guides/reference/runbook-registry.md`](../../../docs/guides/reference/runbook-registry.md)
- Module layout check: RUN-95 (`scripts/checks/check_module_layout.py`)
- Autonomy defaults registry:
  [`rules/agents/autonomy.md`](../../agents/autonomy.md)
- Ecosystem Plan (tier boundaries):
  [`docs/planning/ecosystem/eco-001-ecosystem-plan.md`](../../../docs/planning/ecosystem/eco-001-ecosystem-plan.md)
- REGISTRY: [`docs/operations/registry-guide.md`](../../../docs/operations/registry-guide.md)
- Design Style Guide:
  [`docs/guides/design/design-style-guide.md`](../../../docs/guides/design/design-style-guide.md)
- TypeVar registry: `packages/di-effect-core/src/di_effect_core/types.py`

### Key Policy Details (Project-Specific)

#### Compatibility boundary specifics:

- Compat boundary module: `di_effect_compat`.
- Non-canonical compat path is banned: `di_effect_compat.patches`.
- Map backend selection: `di_effect_compat.map_backend`.
- Project attrs wrapper: `di_effect_compat.attrs.frozen`.
- Key compat entrypoints: `attrs`, `cache`, `contextlib`, `datetime`, `dispatch`, `metadata`,
  `pathlib`, `resources`, `strings`, `toml`, `zoneinfo`, `constants`, `map_backend`.
- Typing backports: `typing_extensions` (Protocol/Literal/ParamSpec).
- Process execution compat: use `di_effect_tooling.process.commands.run_command` on repo Python
  surfaces; use `stdout/stderr=subprocess.PIPE` plus `universal_newlines=True` in self-contained
  hooks/tests that cannot rely on repo imports.

#### SSOT lint rules (SSOT-07/17/18/25):

- No CJK in SSOT docs.
- Do not use `<br>`, trailing `\\`, or unseparated thematic breaks.
- Keep heading levels consistent; tables require valid separators and 2-9 columns;
  escape `\\|` in table cells.
- No BOM; UTF-8 only.

#### SSOT metadata checks:

- SSOT-26 (metadata fields).
- SSOT-03 (REGISTRY).
- SSOT-09 (doc counts).

#### Package metadata specifics:

- Build system: `hatchling`.
- `requires-python`: `>=3.6,<3.14`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

#### Dependency import policy:

- SSOT-16 (internal imports require declared pyproject deps).

#### TypeVar registry policy:

- SSOT-13 (central TypeVar registry).

#### Persistent map implementation:

- `pyrsistent` (structural sharing, used for immutable complex data).

#### Optional dependency helpers & updates:

- Helpers: `optional()` and `require_optional`.
- Requirement updates: RUN-61..63.

#### CLI shared options & prefix:

- `apply_cli_options` includes `--config`, `--config-section`, `--log-json`.
- Env prefix derives from script path (per CLI policy).
- CLI policy: SSOT-10 (Typer required; argparse banned).

#### Runbook gate map (Before Commit):

- Policy gate: RUN-01.
- Tests: RUN-10.
- Fast iteration: RUN-11 (no coverage, maxfail=1).
- Diff selection: RUN-12.
- Matrix: RUN-13 (3.6-3.13).
- Python 3.6 syntax: RUN-06.
- Type check: RUN-90 (mypy).
- Lint: RUN-91 (ruff).
- Format: RUN-92 (ruff format --check).
- Coverage: RUN-94.
- Layout: RUN-95 (module layout lint).

#### Conditional gates & checks:

- SSOT docs edits: SSOT-01/02/03/09/18/19/25/26 (or RUN-01).
- Dependencies/pyproject: RUN-02..05, RUN-08; internal deps -> SSOT-15/16.
- Dependency sync helpers: RUN-65..67.
- CLI scripts/options: SSOT-10/10A/10D/10E; RUN-37.
- Diff coverage gate: RUN-07 (requires `coverage.json`).
- Mutation gate: RUN-14 (mutmut).
- Repo hygiene: RUN-50/51/52.
- Docs build: RUN-16.

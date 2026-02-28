# Appendix D: SSOT Reference Map

Stable, high-value pointers for policies and registries referenced in this guide.

Note: This appendix is distinct from the SSOT metadata Reference map field. Metadata Reference map
points to the domain map (or the parent document for split sections).

---

## Reference Map

- SSOT root: `docs/ssot/`
- ADR-032 Compatibility Base Boundary:
  `docs/ssot/adr/ADR-032-COMPATIBILITY_BASE_BOUNDARY/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md`
- Package Metadata Policy: `docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md`
- CLI Config Precedence: `docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md`
- Runbook Registry: `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- Module layout check: RUN-95 (`scripts/checks/check_module_layout.py`)
- Autonomy defaults registry: `rules/agents/AUTONOMY.md`
- Ecosystem Plan (tier boundaries): `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md`
- REGISTRY: `docs/ssot/REGISTRY.md`
- Design Style Guide: `docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md`
- TypeVar registry: `packages/di-effect-core/src/di_effect_core/types.py`

### Key Policy Details (Project-Specific)

#### Compatibility boundary specifics:

- Compat boundary module: `di_effect_compat`.
- Non-canonical compat path is banned: `di_effect_compat.patches`.
- Map backend selection: `di_effect_compat.map_backend`.
- Project attrs wrapper: `di_effect_compat.attrs.frozen`.
- Key compat entrypoints: `attrs`, `cache`, `contextlib`, `dispatch`, `resources`, `toml`,
  `zoneinfo`, `metadata`, `constants`, `map_backend`.
- Typing backports: `typing_extensions` (Protocol/Literal/ParamSpec).

##### SSOT lint rules (SSOT-07/17/18/25):

- No CJK in SSOT docs.
- Do not use `<br>`, trailing `\\`, or unseparated thematic breaks.
- Keep heading levels and table columns consistent; escape `\\|` in table cells.
- No BOM; UTF-8 only.

###### SSOT metadata checks:

- SSOT-26 (metadata fields).
- SSOT-03 (REGISTRY).
- SSOT-09 (doc counts).

###### Package metadata specifics:

- Build system: `hatchling`.
- `requires-python`: `>=3.6,<3.14`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

###### Dependency import policy:

- SSOT-16 (internal imports require declared pyproject deps).

###### TypeVar registry policy:

- SSOT-13 (central TypeVar registry).

###### Persistent map implementation:

- `pyrsistent` (structural sharing, used for immutable complex data).

###### Optional dependency helpers & updates:

- Helpers: `optional()` and `require_optional`.
- Requirement updates: RUN-61..63.

###### CLI shared options & prefix:

- `apply_cli_options` includes `--config`, `--config-section`, `--log-json`.
- Env prefix derives from script path (per CLI policy).
- CLI policy: SSOT-10 (Typer required; argparse banned).

###### Runbook gate map (Before Commit):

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

###### Conditional gates & checks:

- SSOT docs edits: SSOT-01/02/03/09/18/19/25/26 (or RUN-01).
- Dependencies/pyproject: RUN-02..05, RUN-08; internal deps -> SSOT-15/16.
- Dependency sync helpers: RUN-65..67.
- CLI scripts/options: SSOT-10/10A/10D/10E; RUN-37.
- Diff coverage gate: RUN-07 (requires `coverage.json`).
- Mutation gate: RUN-14 (mutmut).
- Repo hygiene: RUN-50/51/52.
- Docs build: RUN-16.

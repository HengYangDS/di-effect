# ADR Audit Report: Decision Precedence

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../ADR_INDEX.md)

Resolve conflicts in this order:

1. [Guidelines](../../../../rules/guidelines.md)
1. ADR SSOTs in `docs/adr/`
1. Policy registry (`di_effect_data/pkgdata/policy/registry.toml`) for metadata keys (SSOT);
   Policy DSL - Metadata Keys in `guides/data-platform/90_APPENDIX.md` is the documentation
   mirror; optional machine-readable exports are derived from the policy registry.
1. `pyproject.toml` for dependency ranges and extras; `tox.ini` for the Python support matrix.
1. [Ecosystem Plan (Monorepo + Extensions)](../../../planning/ecosystem/01_ECOSYSTEM_PLAN.md)
1. Core docs in `docs/architecture/`
1. Guides in `docs/guides/`

Guides are human-facing mirrors; the data-platform guide set
(`guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `01_DSL.md`, `03_ADAPTERS.md`,
`90_APPENDIX.md`) is the intended source for pipeline DSL and orchestration usage and mirrors
ADR-034/ADR-035. If a consolidated `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is introduced later,
it must be derived from this set and must not introduce new semantics. The policy registry
(`di_effect_data/pkgdata/policy/registry.toml`) is the key-level SSOT for metadata keys; Policy
DSL - Metadata Keys in `guides/data-platform/90_APPENDIX.md` is the generated documentation mirror
and must not be edited by hand. ADR-034/ADR-035 own schema, precedence, and validation mode.
Application-layer minimization patterns are documented in
`guides/usage/03_ENTERPRISE_POSITIONING.md` (Section 9) and `guides/usage/01_CODE_EXAMPLES.md`; they
are operational guidance aligned to ADRs. Machine-readable exports are optional and derived from the
policy registry.

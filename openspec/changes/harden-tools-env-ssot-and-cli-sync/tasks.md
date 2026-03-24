# Tasks: Harden tools env SSOT and CLI sync boundaries

## Status

- State: ready-for-implementation
- Progress: 3/7 completed
- Last Updated: 2026-03-24

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in `specs/governance/spec.md`
- [x] 1.3 Capture technical approach in `design.md`

## 2. SSOT Defaults and CLI Boundaries

- [ ] 2.1 Replace duplicated tracked tool default literals with SSOT-backed env resolution in the affected scripts and tool entrypoints
- [ ] 2.2 Extend config-layout checks to catch repo-wide tracked env default duplication
- [ ] 2.3 Align doc check CLIs with the standard framework surface and regenerate tracked completions

## 3. Validation

- [ ] 3.1 Restrict CLI inventory sync to the generated block and verify the fast policy lane

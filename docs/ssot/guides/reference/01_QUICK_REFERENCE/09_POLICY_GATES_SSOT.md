# Policy Gates (SSOT)

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [01_QUICK_REFERENCE.md](../01_QUICK_REFERENCE.md)

- Full policy gate: RUN-01 in [05_RUNBOOK_REGISTRY.md](../05_RUNBOOK_REGISTRY.md).

- Preview gate list: `python -m scripts.run.run_policy --list` (`--json` for machine output).

- Build target gate: RUN-08 (Hatch wheel include/sources).

- Metadata sync: RUN-66 (package metadata) and RUN-67 (build targets).

- Script literal guard: `python -m scripts.checks.check_script_literals`.

- Format selection guard: `python -m scripts.checks.check_format_selection`.

- Metadata block lint: SSOT-26 (`check_ssot_metadata.py`) in
  [05_RUNBOOK_REGISTRY.md](../05_RUNBOOK_REGISTRY.md).

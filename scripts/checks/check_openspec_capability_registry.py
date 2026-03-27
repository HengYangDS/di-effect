#!/usr/bin/env python
"""Backward-compatible wrapper for capability-local profile validation."""

from pathlib import Path

from di_effect_tooling.repo.bootstrap import bootstrap_script

SCRIPT_ROOT = bootstrap_script(Path(__file__))

from scripts.checks.check_openspec_capability_profiles import main  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(main())

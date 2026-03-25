#!/usr/bin/env python
"""Backward-compatible wrapper for capability-local profile validation."""

from scripts.checks.check_openspec_capability_profiles import main

if __name__ == '__main__':
    raise SystemExit(main())

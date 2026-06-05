# Design: Fast Pre-Commit Execution Boundary Selector

---

## Decision

Keep the fast pre-commit `check-execution-boundary` selector byte-for-byte aligned with the
canonical full pre-commit selector. The fast lane remains the default local and hosted pre-commit
optimization, but it must not own a second selector for the same execution-boundary proof surface.
CI runtime policy also consumes the tracked hosted-template shared-token contract so the hosted
policy and fast pre-commit entrypoints cannot drift out of the templates or generated CI surfaces.
Local `just` quality recipes use the same non-daemon mypy invocation as the canonical pre-commit and
policy proof lanes so local reproduction does not depend on daemon heuristics. Full and fast
pre-commit Ruff hook revisions stay tied to the root dev-requirement Ruff pin.

## Rationale

The selector controls whether execution-boundary validation runs for changes to runtime and
collaboration policy surfaces. A stale fast selector can skip the check exactly where hosted CI uses
the fast pre-commit config. Mirroring the full selector preserves fast-lane performance while
removing a split-authority trigger list. Reusing the existing CI template token policy avoids
hard-coding another entrypoint matrix while making the previously advisory token list enforceable.
Mypy daemon selection is useful for ad hoc large local runs, but recipe-level proof lanes should
prefer deterministic non-daemon execution because pre-commit and policy cache probes already own the
repeatability and performance tradeoff. Ruff upgrades touch both the executable package pin and the
pre-commit hook repository revision; testing that parity keeps either lane from silently lagging the
tooling SSOT.

## Boundaries

- Do not add heavy type or doc checks to `.pre-commit-fast.yaml`.
- Do not change `di-effect repo check boundaries execution` behavior.
- Keep GitHub ownership and PR guidance pointed at the same current unattended git policy path.
- Keep hosted CI entrypoint token ownership in `.config/tooling/repo/ci_template_consistency.toml`.
- Do not change mypy strictness, target selection, or wrapper daemon defaults.
- Do not change Ruff rule selection, formatting style, or upgrade cadence.

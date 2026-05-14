# Proposal: release-0.4.0

---

## Why

The repository is cutting the next tracked release train after `0.3.1`. Package metadata,
package-generated requirements, central release history, and release notes must advance together so
operators do not see split package versions or stale release documentation.

The change touches package metadata surfaces under `packages/`, so it needs an OpenSpec delta even
though it does not introduce a new runtime API behavior.

---

## What Changes

In scope:

- Advance the repo-root tooling version from `0.3.1` to `0.4.0`.
- Advance all tracked package versions from `0.3.1` to `0.4.0`.
- Align internal release-train dependency floors to `>=0.4.0`.
- Regenerate package requirements from package metadata.
- Add the `0.4.0` Changelog section and release notes.
- Refresh DocOS registry, catalog, release hub, and generated docs toctree surfaces for the release
  notes.

Out of scope:

- Adding new runtime API behavior.
- Changing Python support policy or package topology.
- Building or publishing package artifacts.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: subject=release-train-version-alignment; reuse=extend; change=tracked package
  release metadata, internal dependency floors, generated package requirements, and central
  release-history surfaces advance atomically for a release train; facet:lifecycle=release,
  validation; facet:surface=metadata,docs

---

## Impact

- Affected release and package metadata:

  - `pyproject.toml`
  - `packages/*/pyproject.toml`
  - `packages/*/requirements.txt`
  - `docs/operations/release/CHANGELOG.md`
  - `docs/operations/release/release-notes-v0.4.0.md`
  - `docs/operations/release/README.md`
  - `docs/_meta/registry.toml`
  - `docs/_meta/catalog.json`
  - `docs/_generated/all_docs.rst`

- Interfaces, migrations, or operational risks:

  - No runtime API migration is required for callers already on `0.3.1`.
  - Operators must use release tag `v0.4.0` for this train.
  - Package build/publish is intentionally left to the existing release guide.

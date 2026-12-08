# Proposal

## Why

The repository grants Apache-2.0, as its `LICENSE` file states, but no manifest names that licence in
the form the packaging standard now defines. The root `pyproject.toml` declares no licence at all,
and ETHOS, from 0.2.0-beta.14, reports a tracked `LICENSE` without a declaration in the root
manifest. The nine package manifests declare `license = { text = "Apache-2.0" }`, the table form that
PEP 639 deprecates in favour of one SPDX expression, so their built metadata carries the licence as
free text rather than as a `License-Expression`.

## What Changes

- The root `[project]` table declares `license = "Apache-2.0"`.
- Each package manifest replaces `license = { text = "Apache-2.0" }` with `license = "Apache-2.0"`.
- Each `[build-system]` requires `hatchling>=1.27.0`, the first release that writes the expression
  as `License-Expression`; an earlier release accepts the string but writes it as free text. Builds
  through uv keep the pinned Hatchling 1.33.0, which already satisfies the floor.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: a new requirement that every manifest names the repository's licence by one
  SPDX expression, the same one in each.

## Impact

- `pyproject.toml`, the nine `packages/*/pyproject.toml`, and a new unit test,
  `tests/unit/repository/test_license_declaration.py`.
- Built wheels and source distributions carry `License-Expression: Apache-2.0` in their metadata.
- No dependency, version, public API or licence changes. Breaking changes: none.
- Out of scope: naming a copyright holder in a `NOTICE` file or in file headers, which is the
  repository owner's choice; and shipping the licence text inside each package's distribution.

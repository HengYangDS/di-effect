# Proposal: Python 3.12 Native Root Surfaces

---

## Why

The Python 3.12-native modernization gate correctly blocked root-level active Python surfaces during
pre-push full policy. `conftest.py` and `sitecustomize.py` are runtime/test bootstrap surfaces, so
leaving them outside the syntax cleanup would make the new quality contract incomplete.

---

## What Changes

In scope:

- Convert root-level active Python bootstrap surfaces from retired typing annotations to Python
  3.12-native annotation syntax.
- Clarify that default Python modernization applies to governed root/test bootstrap surfaces as well
  as package and hook modules.

Out of scope:

- CLI framework migration.
- Dependency version upgrades.
- Pydantic optionality or model ownership changes.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=python312-native-modernization; reuse=extend; change=default Python
  quality covers governed root/test bootstrap Python surfaces when enforcing Python 3.12-native
  annotation syntax; facet:surface=cli,schema; facet:lifecycle=validation

---

## Impact

- Affected code:

  - `conftest.py`
  - `sitecustomize.py`

- Affected spec:

  - `openspec/specs/proof-baseline/spec.md`

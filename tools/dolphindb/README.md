# DolphinDB Tooling

Purpose: bootstrap helpers for local or external DolphinDB runtimes.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Usage

```bash
di-effect tools dolphindb bootstrap-admin --help
```

Stack registry delegation resolves to the same command-plane surface:

```bash
di-effect tools stacks run dolphindb bootstrap-admin
```

---

## State

- `var/tools/dolphindb/`

---

## Notes

- No compose stack is tracked here; this subtree carries operator helpers and supporting
  configuration only.
- Bootstrap implementation lives in `di_effect_tooling.tools.dolphindb.admin.bootstrap`; the public
  command remains `di-effect tools dolphindb bootstrap-admin`.

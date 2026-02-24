# LikeC4 Default Output Directory

## Date

2026-02-24

---

## Summary

- Default LikeC4 Mermaid output to `var/artifacts/likec4` when using the wrapper.

---

## Impacted Modules

- `scripts/run/run_likec4.py`
- `tools/likec4/README.md`

---

## Spec Delta

- None.

---

## Risks

- Low: wrapper injects `--outdir` only for `gen mermaid` when not already set.

---

## Validation

- `python -m scripts.run.run_likec4 -- gen mermaid --cwd tools/likec4/models`

---

## Migration Notes

- None.

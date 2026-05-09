# LikeC4

Config-only home for LikeC4 models and configuration. Runtime state installs in `var/tools/likec4`.

---

## Usage

- Node version: see [`.node-version`](../../.node-version) (LikeC4 requires Node >= 22.22; baseline
  is 24 LTS).
- Models live under the [`tools/likec4/models/`](models/) subtree.
- Run the CLI through the command plane:

```bash
di-effect tools likec4 --cwd tools/likec4/models -- gen mermaid
```

Generated Mermaid files default to `var/artifacts/likec4`. Override with `--outdir`. Set
`DI_EFFECT_LIKEC4_CLEAN=0` to keep existing outputs between runs. Pass `--cwd <dir>` to point at a
directory containing `.c4` models.

---

## State

- npm cache: `var/tools/npm-cache`
- install root: `var/tools/likec4`

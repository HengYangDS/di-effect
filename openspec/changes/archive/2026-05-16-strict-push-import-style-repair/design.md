# Design: strict-push-import-style-repair

---

## Approach

The repair is a direct import-form rewrite. Each failing test keeps its local alias while replacing
`from package import module as alias` with `import package.module as alias`.

## Alternatives

- Adding import-style allowlists was rejected because the changed tests can use the canonical form
  without behavioral impact.

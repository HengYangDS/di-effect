# Design: config-tml-alias-removal

---

## Boundary

The change removes only the retired `.tml` extension alias. Canonical TOML support remains `.toml`,
and JSON machine mapping support remains available where loaders intentionally accept `.json`.

The shared config loader keeps custom loader injection for tests and explicitly owned integrations:
callers may still provide a custom extension through the `loaders=` argument. The repository default
loader set no longer advertises or accepts `.tml`.

## Guardrail

Residue-boundary gains a narrow active-source marker for quoted `.tml` extension literals. This
keeps active package and tool code from reintroducing the alias while allowing negative tests to
keep the retired literal as evidence.

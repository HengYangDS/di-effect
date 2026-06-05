# Design: config-json-section-compat-removal

The change keeps JSON support at the config file boundary, but makes section resolution
format-specific. `load_config_mapping` already knows the resolved suffix after dispatch, so it can
reject any non-TOML file when `section` is present before calling `resolve_config_section`.

`resolve_config_section` remains a mapping helper for already-loaded data. The format rule belongs
at `load_config_mapping` because that is the point where the loader has path, suffix, and diagnostic
context. Custom loaders also fail closed for section use unless they are attached to `.toml`.

Doctor template/export rendering is tightened separately so the tool cannot generate JSON payloads
that imply section-scoped JSON remains usable. JSON template/export output remains top-level.

Residue-boundary gains a narrow marker for the old JSON section compatibility wording. The marker
does not reject JSON loader support or top-level JSON config references.

# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Companion Page Splits Retire Filename-Based Size Waivers

Governed guides MUST retire filename-based doc-size waivers once companion pages split detailed
sections into same-named section folders and the parent page keeps the stable entry anchors.

#### Scenario: hard-threshold guide is split into companion pages

- GIVEN a governed guide exceeds the hard doc-size threshold
- WHEN maintainers move detailed sections into child pages under a same-named section folder
- THEN the parent guide MUST remain the canonical entry point with stable section links
- AND the filename-based doc-size exemption MUST be removed from tracked doc-size policy

#### Scenario: companion pages remain governed documentation

- GIVEN a guide introduces companion pages under `docs/guides/**/<parent>/`
- WHEN document lifecycle gates scan registry, naming, links, and size
- THEN the companion pages MUST be registered and link-valid
- AND the parent plus companion pages MUST remain on canonical governed paths

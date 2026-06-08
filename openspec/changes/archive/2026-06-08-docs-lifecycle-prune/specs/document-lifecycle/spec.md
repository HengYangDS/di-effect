# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Docs Lifecycle Pruning Preserves Authority And Removes Dead Compatibility

Governed documentation lifecycle cleanup MUST preserve current authority and high-value evidence
while deleting low-value historical residue and stale compatibility mappings that no longer resolve
to existing owner surfaces.

#### Scenario: obsolete historical templates can be deleted

- GIVEN a historical document is archived, superseded, and only preserves an obsolete template or
  cadence artifact
- AND current authority or retained evidence already explains the replacement boundary
- WHEN maintainers run a docs lifecycle cleanup
- THEN the obsolete template MAY be deleted instead of retained as another archive page
- AND active navigation MUST route to the current authority or retained evidence owner

#### Scenario: redirect rows must resolve to existing authority or evidence

- GIVEN `docs/_meta/redirects.toml` contains a compatibility mapping
- WHEN the redirect target no longer exists in the governed docs tree
- THEN maintainers MUST either retarget the row to an existing owner surface or remove the row
- AND redirect metadata MUST NOT preserve compatibility for retired corpora whose archive policy
  declares git history as the recovery path

#### Scenario: redirect metadata remains compatibility authority

- GIVEN docs registry synchronization, semantic link normalization, or docs governance checks need
  historical path compatibility
- WHEN maintainers evaluate whether `docs/_meta/redirects.toml` is still needed
- THEN they MUST treat the file as a current compatibility metadata surface
- AND they MUST prune stale rows instead of deleting the redirect mechanism unless all consuming
  checks and specifications are removed in the same governed change

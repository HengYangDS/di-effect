# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, MUST
keep optional dependency catalog metadata aligned with tracked package release metadata, and MUST
enforce canonical text, JSON, TOML, and external decode boundaries before branch synchronization
proceeds. Strict push proof fixtures MUST also avoid retired responsible-agent alias terminology in
opportunity and skill-proof scopes so the full policy residue boundary can run as part of
publication.

#### Scenario: examples notebook catalog parses JSON through test helpers

- GIVEN examples notebook catalog tests inspect tracked `.ipynb` JSON documents
- WHEN the strict push text-boundary proof evaluates those tests
- THEN the tests MUST parse notebook documents through the canonical `tests._json` helper boundary
- AND they MUST NOT parse notebook files through direct `json.loads(path.read_text(...))` calls

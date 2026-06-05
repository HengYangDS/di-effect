# Design: OpenSpec SDD Control Plane Audit Residual Disposition

---

## Residual Disposition

Residual rows stay review evidence, but each row now states its bounded disposition:

- archived invalid facet diagnostics are retained archive evidence reviewed through routing signals
- no-history live capability signals are adoption evidence reviewed through routing signals
- stale generated projection signals are handled by the owning projection regeneration command
- workspace lifecycle residue is handled by lifecycle closeout or commit completion

The audit payload publishes the disposition token, the resolution channel token, and a short closure
action. These fields are evidence hints, not mutation authority.

## Integrity

The existing audit integrity object gains one additional check for residual disposition metadata. A
row classified as `residual_signal` must publish a known residual disposition and a known resolution
channel. Missing or unknown values move the integrity status to `review` without making the command
fail.

## Rendering

Markdown keeps the existing boundary-class sections and adds a Disposition column. Non-residual rows
render an empty disposition cell; residual rows render their bounded disposition token.

# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Markdown Formatting Preserves YAML Frontmatter

Repository Markdown formatting helpers MUST preserve one valid leading YAML frontmatter block as
frontmatter and MUST NOT reinterpret that block as ordinary body headings, paragraphs, or thematic
breaks.

#### Scenario: formatter receives a valid leading frontmatter block

- GIVEN a Markdown document begins with `---`, contains YAML metadata lines, and closes that leading
  block with `---`
- WHEN the repo `format_markdown` helper formats the document through `mdformat`
- THEN the opening and closing frontmatter delimiters MUST remain intact
- AND the frontmatter key/value lines MUST be restored byte-for-byte
- AND body content after the frontmatter MAY still be reformatted

#### Scenario: opening thematic break without closing delimiter is not treated as frontmatter

- GIVEN a Markdown document begins with `---`
- AND no closing `---` exists for a leading YAML block
- WHEN the repo markdown formatter evaluates frontmatter protection
- THEN it MUST leave the content unprotected as ordinary Markdown input
- AND it MUST NOT synthesize a frontmatter block that was not present

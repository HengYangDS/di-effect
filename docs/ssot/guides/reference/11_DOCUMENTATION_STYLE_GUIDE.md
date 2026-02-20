# Documentation Style Guide

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**: [../data-platform/00_INTRO/02_OVERVIEW.md](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## 1. Purpose

> **Section Goal**: Define documentation standards for consistency and quality.

This guide establishes conventions for writing, formatting, and organizing documentation in the di-effect project. Following these standards ensures:

- **Consistency**: Uniform style across all documentation
- **Readability**: Clear and accessible content
- **Maintainability**: Easy to update and refactor
- **Automation**: Compatible with validation tools

---

## 2. General Principles

### 2.1 Fidelity, Clarity, Elegance

All documentation should embody the three principles of excellent translation:

1. **Fidelity**: Accurate, truthful content
  - Technical correctness is paramount
  - Code examples must work
  - Links must be valid

2. **Clarity**: Clear, understandable expression
  - Simple language preferred
  - Complex concepts explained step-by-step
  - Examples support understanding

3. **Elegance**: Refined, professional presentation
  - Consistent formatting
  - Proper grammar and spelling
  - Visual appeal and organization

---

## 3. File Organization

### 3.1 File Naming

**Standard**: Use descriptive, numbered names with uppercase words

```
01_QUICK_START.md          ✅ Good
02_ADVANCED_FEATURES.md    ✅ Good
guide.md                   ❌ Too vague
my-guide.md               ❌ Lowercase
```

**Conventions**:
- Numbers for ordering (01, 02, etc.)
- Uppercase words separated by underscores
- Descriptive names that indicate content
- `.md` extension for all markdown files

### 3.2 Directory Structure

**Standard**: Follow SSOT hierarchy

```
docs/ssot/
  core/          # Core design and specifications
  adr/           # Architecture decision records
  guides/        # Usage guides and tutorials
  planning/      # Planning and roadmap docs
```

### 3.3 File Size Limits

**Soft Threshold**: 500 lines
**Hard Threshold**: 750 lines

**Guidelines**:
- Keep documents under 500 lines when possible
- Split large documents by topic or section
- Reference documents (glossaries, appendices) may exceed limits
- Use the size checker: `python scripts/checks/check_doc_size.py`

---

## 4. Document Structure

### 4.1 Frontmatter

**Required Fields**:
```markdown
# Document Title

- **Status**: Active|Draft|Deprecated
- **Last Updated**: YYYY-MM-DD
- **Reference map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao → Fa → Shu → Yong)
```

**Optional Fields**:
```markdown
- **Version**: X.Y
- **Owner**: Team Name
- **Related**: DOC-XXX-###
```

### 4.2 Section Structure

**Standard**: Use consistent heading hierarchy

```markdown
# Title (H1) - Once per document

## Section (H2) - Major sections

### Subsection (H3) - Subsections

#### Detail (H4) - Fine details
```

**Rules**:
- Only one H1 per document
- Don't skip levels (H1 → H3 is incorrect)
- Use H2 for major sections
- Limit to H4 depth for readability

### 4.3 Section Goals

**Standard**: Include section goals for clarity

```markdown
## 2. Configuration

> **Section Goal**: Explain how to configure the injector for different environments.

Content starts here...
```

**Purpose**:
- Helps readers understand section purpose
- Improves scannability
- Guides writers to stay focused

---

## 5. Formatting Standards

### 5.1 Headings

**Format**:
```markdown
# H1 Heading          ✅ Space after #
## H2 Heading         ✅ Space after ##
###No Space          ❌ Missing space
```

**Capitalization**: Use title case
```markdown
## Basic Configuration        ✅ Title case
## basic configuration        ❌ Lowercase
## BASIC CONFIGURATION        ❌ All caps
```

### 5.2 Lists

**Indentation**: Use 2 spaces for nested lists

```markdown
- Item 1
  - Nested item (2 spaces)
    - Deeper nesting (4 spaces)
```

**Markers**:
- Use `-` for unordered lists
- Use `1.`, `2.`, etc. for ordered lists
- Be consistent within a document

**Formatting**:
```markdown
- Item with **bold**
- Item with `code`
- Item with [link](http://example.com)

✅ Proper formatting

-Item without space      ❌ No space after marker
  - Odd indentation      ❌ Not 2-space multiple
```

### 5.3 Code Blocks

**Standard**: Always specify language

````markdown
```python
def example():
    return "Hello"
```

```bash
python script.py
```

```
Plain text (no language)
```
````

**Languages**:
- `python` - Python code
- `bash` - Shell commands
- `yaml` - YAML configuration
- `json` - JSON data
- `toml` - TOML configuration
- `mermaid` - Diagrams
- No tag for plain text

### 5.4 Inline Code

**Usage**: Wrap code elements with backticks

```markdown
Use the `injector.get()` method     ✅ Good
Call the function `run()`           ✅ Good
The run() function                  ❌ Missing backticks
Use the `multi-line
code` snippet                       ❌ Newline in inline code
```

### 5.5 Tables

**Format**: Align columns with pipes

```markdown
| Column 1 | Column 2 | Column 3 |
|----------|----------|----------|
| Value A  | Value B  | Value C  |
| Value D  | Value E  | Value F  |
```

**Rules**:
- Header row required
- Separator row with dashes
- Consistent column count
- Space padding for alignment (optional but preferred)

### 5.6 Links

**Internal Links**: Use relative paths

```markdown
[Quick Start](../../core/00/01_QUICK_START.md)     ✅ Relative
[Guide](../README.md)                              ✅ Relative
<!-- Avoid absolute paths like /docs/ssot/file.md -->
```

**External Links**: Use full URLs

```markdown
[Python Docs](https://docs.python.org/)            ✅ Full URL
[GitHub](http://github.com)                        ❌ Missing https
```

**Anchor Links**: Use lowercase with hyphens

```markdown
[See Section](#basic-configuration)                ✅ Lowercase
[See Section](#Basic-Configuration)                ❌ Title case
[See Section](#basic_configuration)                ❌ Underscores
```

---

## 6. Content Guidelines

### 6.1 Voice and Tone

**Style**: Professional but approachable

```markdown
✅ "Use the `get()` method to retrieve dependencies"
❌ "You should probably use get() I guess"
❌ "ALWAYS USE GET()!!!"
```

**Perspective**: Second person (you) or imperative

```markdown
✅ "Configure the injector before use"
✅ "You can configure the injector"
❌ "We configure the injector"
❌ "One configures the injector"
```

### 6.2 Technical Accuracy

**Requirements**:
- All code examples must be tested
- API references must match implementation
- Version information must be current
- External links must be verified

**Validation**:
```bash
# Check links
python scripts/lint/check_doc_links.py

# Test code examples
pytest --doctest-modules docs/
```

### 6.3 Examples

**Standard**: Provide complete, runnable examples

```python
# ✅ Complete example
from di_effect_core import Injector

injector = Injector()
injector.register(MyService)
service = injector.get(MyService)

# ❌ Incomplete example
injector.register(...)
service = injector.get(...)
```

### 6.4 CJK-English Spacing

**Standard**: Add spaces between CJK and English text

```markdown
✅ CJK text Python example
❌ CJKtextPython example

✅ Use `get()` to fetch dependencies
❌ Use`get()`to fetch dependencies
```

**Exception**: No spaces in code or technical terms
```markdown
✅ Configure injector object
✅ Use DI framework
```

---

## 7. Mermaid Diagrams

### 7.1 Diagram Types

**Flowcharts**: For processes and flows

```mermaid
flowchart LR
  A[Start] --> B{Decision}
  B -->|Yes| C[Action]
  B -->|No| D[End]
```

**Sequence Diagrams**: For interactions

```mermaid
sequenceDiagram
  Client->>Server: Request
  Server-->>Client: Response
```

**State Diagrams**: For state machines

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Running
  Running --> [*]
```

### 7.2 Diagram Standards

**Best Practices**:
- Use descriptive node labels
- Keep diagrams simple (< 15 nodes)
- Use consistent styling
- Add comments for complex diagrams

**Example**:
````markdown
```mermaid
%%{init: {"theme": "neutral", "flowchart": {"curve": "basis"}}}%%
flowchart LR
  Start[Start Process] --> Check{Valid?}
  Check -->|Yes| Process[Process Data]
  Check -->|No| Error[Error Handler]
  Process --> End[Complete]
  Error --> End
```
````

---

## 8. Special Elements

### 8.1 Admonitions

**Types**: Note, Warning, Important

```markdown
> **Note**: This is a note block for additional information.

> **Warning**: This is a warning about potential issues.

> **Important**: This is critical information.
```

### 8.2 Code References

**Format**: Use `file:line` notation

```markdown
See the implementation in `injector.py:145`
The logic is in `core/resolver.py:230-250`
```

### 8.3 Status Badges

**Usage**: Indicate document status

```markdown
**Status**: Active     ✅ Current
**Status**: Draft      📝 Work in progress
**Status**: Deprecated ⚠️ Outdated
```

---

## 9. Validation and Testing

### 9.1 Pre-commit Checks

**Automated**: Run before each commit

```bash
# Install pre-commit hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

**Checks**:
- Link validation
- Size limits
- Format validation
- Trailing whitespace
- Line endings (LF)

### 9.2 CI/CD Pipeline

**Automated**: Run on pull requests

```yaml
# .github/workflows/documentation-quality.yml
- Validate links (100% required)
- Check size limits (warnings)
- Generate metrics
- Format validation (warnings)
```

### 9.3 Manual Review

**Checklist**:
- [ ] Headings follow hierarchy (no level skips)
- [ ] All links are valid
- [ ] Code examples are tested
- [ ] Tables are properly formatted
- [ ] Lists use 2-space indentation
- [ ] Language tags on code blocks
- [ ] Section goals included
- [ ] Frontmatter complete

---

## 10. Common Mistakes

### 10.1 Heading Issues

```markdown
# Title
### Section           ❌ Skipped H2
## Section            ✅ Proper hierarchy

##No Space           ❌ Missing space
## With Space        ✅ Correct
```

### 10.2 List Formatting

```markdown
- Item
  - Nested          ❌ 3 spaces (odd)
  - Nested           ✅ 2 spaces

-No space            ❌ Missing space
- With space         ✅ Correct
```

### 10.3 Code Blocks

````markdown
```
code without language     ⚠️ Acceptable but prefer language
```

```python
print("Hello")            ✅ With language tag
```
````

### 10.4 Links

**Common Issues**:
- Dead links to non-existent files
- Absolute paths instead of relative
- Missing protocols on external URLs

**Solution**: Use validation tools to catch these issues

---

## 11. Tools and Resources

### 11.1 Validation Tools

**Available Scripts**:
```bash
# Link validation (critical)
python scripts/lint/check_doc_links.py

# Size checking (warnings)
python scripts/checks/check_doc_size.py

# Metrics dashboard
python scripts/checks/check_doc_metrics.py

# Format validation
python scripts/checks/check_doc_format.py
```

### 11.2 Editor Configuration

**VSCode**: Install extensions
- Markdown All in One
- Markdown Lint
- Code Spell Checker

**Settings** (`.vscode/settings.json`):
```json
{
  "markdown.preview.breaks": true,
  "markdown.extension.toc.levels": "2..4",
  "[markdown]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode",
    "editor.tabSize": 2
  }
}
```

### 11.3 Reference Documents

**Read First**:
- [REGISTRY.md](../../REGISTRY.md) - Document catalog
- [00_HOW_TO_READ.md](../../00_HOW_TO_READ.md) - Navigation guide
- [00_STRUCTURE.md](../../00_STRUCTURE.md) - Organization structure

**Templates**:
- [ADR_TEMPLATE.md](../../adr/ADR_TEMPLATE.md) - Architecture decisions
- This guide - General documentation

---

## 12. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-20 | Initial documentation style guide |

---

## 13. Questions and Feedback

**Issues**: Report at repository issue tracker
**Discussions**: Use GitHub Discussions
**Updates**: Submit PRs with improvements

**Maintained by**: Documentation Team
**Next Review**: 2026-Q2

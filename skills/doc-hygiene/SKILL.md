---
name: doc-hygiene
description: >-
  Maintain project documentation integrity, scan and update in-place directory trees between markers
  (ASCII or Mermaid treeView-beta), verify relative markdown links, lint KaTeX/LaTeX math and image links,
  and validate edit targets before modifying files.
  Use when generating or updating repository structure trees in markdown files containing `<!-- TREE_START -->` markers,
  checking for broken doc links, linting KaTeX math delimiters, or verifying unique string matches before editing.
---

# `doc-hygiene` - Documentation Integrity & Tree Controller

This skill equips the agent with automated documentation hygiene tools. It keeps project directory trees up-to-date without manual ASCII typing, detects broken relative markdown links before commits, and verifies target search strings before executing file edits.

---

## 1. When to Use

Reach for `doc-hygiene` when:
1. **Generating or Refreshing Repository Trees**: Update directory structures in any markdown file that already contains `<!-- TREE_START -->` / `<!-- TREE_END -->` markers (do not inject trees into files that don't opt in with markers).
2. **Interactive Visual Trees**: Render directory trees using native Mermaid `treeView-beta` syntax.
3. **Auditing Relative Links**: Check `tasks/`, `docs/`, and `README.md` for broken relative file links before milestone releases.
4. **Linting KaTeX & Images**: Catch broken local images, unresolved `![][ref]` placeholders, and KaTeX/LaTeX delimiter or brace errors in Markdown files.
5. **Pre-Flight Edit Verification**: Verify that a multi-line code snippet exists and is unique before calling `edit_file`.

---

## 2. Global Tool Execution

**Script Path**:  
`$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py`

### CLI Quick Reference

```bash
# -------------------------------------------------------------
# 1. FILE TREE GENERATION & IN-PLACE UPDATING
# -------------------------------------------------------------

# Direct to AI/Terminal (ASCII tree to stdout)
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" tree

# In-Place Overwrite between <!-- TREE_START --> and <!-- TREE_END --> in README.md
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" tree --doc README.md

# Render as native Mermaid treeView-beta diagram into documentation
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" tree --format mermaid --doc README.md

# Export standalone tree snapshot with timestamp
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" tree --output docs/structure.txt --timestamp

# -------------------------------------------------------------
# 2. MARKDOWN RELATIVE LINK VERIFICATION
# -------------------------------------------------------------

# Audit all markdown files in current project for dead relative links
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" links

# Audit a specific subdirectory (e.g. tasks/ or docs/)
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" links tasks/

# -------------------------------------------------------------
# 3. EDIT PRE-FLIGHT STRING VERIFIER
# -------------------------------------------------------------

# Verify a target string is unique (1 match) before editing
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" verify path/to/file.py --target "def calculate_crc("

# -------------------------------------------------------------
# 4. KATEX / LATEX & IMAGE LINTER
# -------------------------------------------------------------

# Lint a single Markdown file for KaTeX delimiter/brace errors and broken images
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" katex docs/spec.md

# Lint all Markdown files in a directory (respects .gitignore)
python "$HOME/.gemini/config/skills/doc-hygiene/scripts/doc_ctl.py" katex docs/
```

---

## 3. In-Place Marker Syntax

Place these HTML comment markers in any markdown file where you want an auto-generated tree (e.g. `README.md` or an architecture doc). The tool replaces only the content between the markers, leaving all surrounding text untouched:

```markdown
## Repository Structure

<!-- TREE_START -->
(auto-generated tree lives here)
<!-- TREE_END -->
```

---

## 4. Supported Tree Formats

### A. ASCII Tree (`--format ascii`, default)
```text
my-project/
├── src/
│   ├── main.py
│   └── utils.py
├── docs/
│   └── guide.md
└── README.md
```

### B. Mermaid `treeView-beta` (`--format mermaid`)
Renders an interactive, visual tree widget on GitHub and in Markdown previewers:
````markdown
```mermaid
treeView-beta
"my-project"
    "src"
        "main.py"
        "utils.py"
    "docs"
        "guide.md"
    "README.md"
```
````

### C. Markdown List (`--format markdown`)
* **my-project/**
  * **src/**
    * `main.py`
    * `utils.py`
  * `README.md`

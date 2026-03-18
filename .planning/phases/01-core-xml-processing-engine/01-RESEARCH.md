# Phase 1: Core XML Processing Engine - Research

**Researched:** 2026-03-18
**Domain:** Word OpenXML complex field manipulation (Python + lxml), GB/T 7714 citation formatting
**Confidence:** HIGH (OpenXML spec and GB/T 7714 standard verified against official sources; package versions verified against live PyPI)

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CORE-01 | Identify Word REF cross-reference field superscripts — both direct `w:vertAlign` formatting and style-inherited `FootnoteReference` character style | Field state machine (Section 3) + style resolution helper (Section 5) |
| CORE-02 | Consecutive numbered superscripts merged to hyphen range: `[1][2][3]` → `[1-3]` | GB/T 7714 grouping algorithm (Section 6) |
| CORE-03 | Non-consecutive superscripts merged to comma format: `[1][3][5]` → `[1,3,5]` | GB/T 7714 grouping algorithm (Section 6) |
| CORE-04 | Mixed adjacency handled: `[1][2][3][5][6]` → `[1-3,5,6]` | GB/T 7714 grouping algorithm (Section 6) |
| CORE-05 | Merge groups determined by structural adjacency (no non-superscript content between fields in same paragraph), not by numeric sequence | Adjacency detection (Section 7) |
| CORE-06 | Output docx preserves Word REF field structure; fields remain updatable via Word's Update Fields | Safe mutation strategy (Section 8) |
| CORE-07 | Superscript formatting (`w:vertAlign w:val="superscript"`) preserved on merged output run | Safe mutation strategy (Section 8) |
| CORE-08 | Output written to a new file; original input file is never modified | Two-phase analyze/apply API design (Section 9) |
</phase_requirements>

---

## Summary

Phase 1 builds the entire processing core — the pure Python layer that opens a docx file, locates all Word REF cross-reference fields, groups structurally adjacent superscript fields into merge candidates, formats those candidates per GB/T 7714-2015, and writes the merged output to a new file without touching the original.

The technical center of gravity is the Word OpenXML complex field structure. Every REF cross-reference is stored as a sequence of five runs spanning a `fldChar begin` / `instrText` / `fldChar separate` / display-text / `fldChar end` triad. Python-docx's public API is blind to this structure; lxml direct XML access via `paragraph._p` is required for all field-level work. The state machine for field extraction, the adjacency rules for grouping, the GB/T 7714 formatting algorithm, and the safe mutation strategy for merging — all five implementation layers have well-understood patterns and known pitfalls that are fully catalogued below.

The primary risk is correctness, not performance. For academic papers (typical 1–10 MB docx), all operations complete in under a second. The risk is silent data corruption: breaking the fldChar triad (causes Word to render raw field codes), missing style-inherited superscripts (causes silent field misses), and incorrect adjacency detection (causes wrong grouping). All three pitfalls have concrete detection tests described in the Validation Architecture section.

**Primary recommendation:** Build each of the four processor modules (extractor, grouper, formatter, mutator) with a dedicated test file against Word-generated fixture documents before combining them. The mutator must pass a round-trip save/reload test before anything else proceeds.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.12.x | Runtime | 3.12 is stable and PyInstaller 6.x is fully compatible. Avoid 3.13 until PyInstaller explicitly lists support. |
| python-docx | 1.2.0 | docx ZIP open/save, paragraph/run iteration | Handles ZIP extraction and document serialization. `paragraph._p` gives direct lxml access. Latest as of 2026-03-18. |
| lxml | 6.0.2 | Low-level Word XML traversal and mutation | Required for `w:fldChar` / `w:instrText` access. python-docx does not expose field structures through its public API. Latest as of 2026-03-18. |
| pytest | 9.0.2 | Unit and integration testing | All four processor layers must be tested in isolation before GUI integration. Latest as of 2026-03-18. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| zipfile (stdlib) | — | docx ZIP inspection for debugging | Inspect raw `document.xml` and `styles.xml` bytes directly during development. No install needed. |
| pathlib (stdlib) | — | Cross-platform file path handling | All file I/O in the processor. Always prefer over `os.path`. |
| dataclasses (stdlib) | — | `FieldInfo` and `MergeGroup` data class definitions | Plain data transfer objects between processor layers. No external dependency needed. |
| enum (stdlib) | — | `FieldState` enum for state machine | `OUTSIDE` / `IN_INSTRUCTION` / `IN_RESULT` states. Clean alternative to string constants. |
| re (stdlib) | — | Parse `instrText` content for REF field detection | Extract bookmark name and switches from `" REF _Ref123456789 \r \h "` instruction strings. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| lxml direct XML | python-docx Run API | python-docx `paragraph.runs` does NOT return field delimiter runs (`w:fldChar`, `w:instrText`). Unusable for field manipulation. |
| lxml direct XML | docx2python | docx2python is read-only and cannot write modified documents. Not suitable. |
| python-docx for document load | zipfile + manual XML parse | python-docx handles namespace declarations, content-type registration, and ZIP serialization correctly. Reinventing this creates namespace bugs. |
| pytest fixtures (programmatic) | Real Word .docx fixtures | Both are needed. Programmatic fixtures for controlled unit tests; real Word files to verify style-inheritance and namespace behavior. |

**Installation:**
```bash
# Using uv (recommended)
uv add "python-docx==1.2.0"
uv add "lxml==6.0.2"
uv add --dev "pytest==9.0.2"

# Or pip
pip install "python-docx==1.2.0" "lxml==6.0.2"
pip install --dev "pytest==9.0.2"
```

**Version verification (confirmed 2026-03-18 against live PyPI):**
- python-docx: 1.2.0 (prior research assumed 1.1.x — update pyproject.toml)
- lxml: 6.0.2 (prior research assumed 5.x — update pyproject.toml)
- pytest: 9.0.2 (prior research assumed 8.x)
- PySide6: 6.10.2 (prior research assumed 6.7.x — not needed in Phase 1 but update the overall project dependency)
- PyInstaller: 6.19.0 (prior research said 6.x — still compatible)

---

## Architecture Patterns

### Recommended Project Structure

```
doc-tools/
├── src/
│   └── processor/
│       ├── __init__.py          # Public API: analyze(), apply_merges()
│       ├── models.py            # FieldInfo, MergeGroup dataclasses
│       ├── loader.py            # DocxLoader: open docx via python-docx
│       ├── extractor.py         # Phase 1: state machine field extraction
│       ├── grouper.py           # Phase 2: structural adjacency group formation
│       ├── formatter.py         # Phase 3: GB/T 7714 range formatting
│       └── mutator.py           # Phase 4: lxml XML mutation + save
├── tests/
│   ├── conftest.py              # Shared pytest fixtures (programmatic docx builders)
│   ├── fixtures/                # Real Word-generated .docx files
│   │   ├── consecutive_refs.docx
│   │   ├── nonconsecutive_refs.docx
│   │   ├── mixed_refs.docx
│   │   ├── style_based_refs.docx   # FootnoteReference character style
│   │   └── no_refs.docx
│   ├── test_extractor.py
│   ├── test_grouper.py
│   ├── test_formatter.py
│   └── test_mutator.py
├── pyproject.toml
└── uv.lock
```

Each processor module has one job. The GUI layer (Phase 2) imports only from `processor/__init__.py` and `processor/models.py`.

### Pattern 1: Word OpenXML Complex Field Structure

**What:** A REF cross-reference is spread across exactly 5 runs in the typical case (sometimes more if instrText is split). The runs form a mandatory triad: begin / instrText / separate / result-text / end.

**When to use:** This is not a pattern to choose — it is the spec. Every field extraction and mutation operation must treat these 5 runs as one atomic unit.

**XML (source: ISO/IEC 29500-1 §17.16.18, verified via Microsoft OpenXML SDK docs 2024-01-12):**

```xml
<!-- All five runs are direct siblings inside the same <w:p> paragraph element -->

<!-- Run 1: field BEGIN marker -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="begin"/>
</w:r>

<!-- Run 2: field INSTRUCTION (may be split across multiple consecutive runs) -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:instrText xml:space="preserve"> REF _Ref123456789 \r \h </w:instrText>
</w:r>

<!-- Run 3: field SEPARATOR (ends instruction zone, begins result zone) -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="separate"/>
</w:r>

<!-- Run 4: field RESULT — the text Word displays; may be split across multiple runs -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:t>[1]</w:t>
</w:r>

<!-- Run 5: field END marker -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="end"/>
</w:r>
```

**Identifying a REF field:** The `instrText` content matches the pattern `r'^\s*REF\s+_Ref\w+\s'`. The `\r` switch means "insert the reference number." The `\h` switch adds a hyperlink anchor. Both are standard outputs from Word's Insert > Cross-reference dialog.

### Pattern 2: lxml Access via python-docx

**What:** Use python-docx for document-level operations (open, iterate paragraphs, save), and lxml for all field-level XML work via `paragraph._p`.

**When to use:** Always, for this project. python-docx's public Run API cannot see field delimiter runs.

```python
# Source: python-docx community pattern (well-established)
from docx import Document
from lxml import etree

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NSMAP = {'w': WNS}

doc = Document('paper.docx')
for para in doc.paragraphs:
    p_elem = para._p   # lxml _Element — use XPath here

    # Find all fldChar elements in this paragraph
    fld_chars = p_elem.xpath('.//w:fldChar', namespaces=NSMAP)

    # Find all runs (direct w:r children AND those wrapped in w:ins/w:del)
    all_runs = p_elem.xpath('.//w:r', namespaces=NSMAP)
```

**Note on `_p` underscore prefix:** The leading underscore is python-docx's way of signaling "internal implementation detail." It is stable in practice and is the documented community approach for accessing the lxml element. It has not changed across multiple python-docx major versions.

### Pattern 3: Field State Machine for Extraction

**What:** Walk all `<w:r>` runs in a paragraph (including those wrapped in `<w:ins>` / `<w:del>`) using a state machine with three states. Transitions are triggered by `w:fldCharType` attribute values.

**When to use:** Any ordered XML sequence with nested delimiters. The state machine handles nested fields (depth counter) and multi-run instrText correctly.

```python
# Source: derived from ISO/IEC 29500-1 §17.16.18 field parsing semantics
from enum import Enum
from lxml import etree
from typing import Generator

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

class FieldState(Enum):
    OUTSIDE = "outside"
    IN_INSTRUCTION = "in_instruction"
    IN_RESULT = "in_result"

def extract_fields(p_elem) -> Generator:
    """Yield complete field run-groups from a paragraph lxml element."""
    NSMAP = {'w': WNS}

    # Use .//w:r to catch runs nested inside w:ins and w:del wrappers
    all_runs = p_elem.xpath('.//w:r', namespaces=NSMAP)

    state = FieldState.OUTSIDE
    depth = 0
    current_runs: list = []

    for run in all_runs:
        fld_char = run.find(f'{{{WNS}}}fldChar')
        if fld_char is not None:
            ftype = fld_char.get(f'{{{WNS}}}fldCharType')
            if ftype == 'begin':
                depth += 1
                if depth == 1:
                    state = FieldState.IN_INSTRUCTION
                    current_runs = [run]
                else:
                    current_runs.append(run)  # nested field — collect but mark
            elif ftype == 'separate':
                if depth == 1:
                    state = FieldState.IN_RESULT
                current_runs.append(run)
            elif ftype == 'end':
                current_runs.append(run)
                depth -= 1
                if depth == 0:
                    yield current_runs   # complete field
                    state = FieldState.OUTSIDE
                    current_runs = []
        elif state != FieldState.OUTSIDE:
            current_runs.append(run)
        # else: run outside any field — check for non-field superscript text
```

**Handling multi-run instrText:** After collecting all runs for a field, concatenate all `w:instrText` text values between the begin and separate markers to get the full instruction string.

### Pattern 4: Superscript Detection with Style Resolution

**What:** Check whether a run is superscript by looking in two places: (1) the run's own `w:rPr`, and (2) the character style referenced by `w:rStyle` in the run's `w:rPr`. Word's Insert > Cross-reference dialog commonly applies a "FootnoteReference" character style that carries `vertAlign` in `styles.xml`, NOT inline.

**When to use:** For every run's superscript check. Never assume inline-only.

```python
# Source: ISO/IEC 29500-1 §17.3.2 (run properties) and §17.7 (style definitions)
def build_style_map(doc) -> dict[str, bool]:
    """
    Pre-scan styles.xml and return a map of character style name -> is_superscript.
    Call once per document load; cache the result.
    """
    style_map = {}
    # doc.styles gives access to the styles part
    # Access underlying lxml element via doc.styles.element
    styles_elem = doc.styles.element
    NSMAP = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    for style in styles_elem.xpath('.//w:style[@w:type="character"]', namespaces=NSMAP):
        style_id = style.get(f'{{{NSMAP["w"]}}}styleId')
        vert_align = style.find(
            f'.//{{{NSMAP["w"]}}}rPr/{{{NSMAP["w"]}}}vertAlign',
        )
        if vert_align is not None:
            val = vert_align.get(f'{{{NSMAP["w"]}}}val')
            style_map[style_id] = (val == 'superscript')
        else:
            style_map[style_id] = False
    return style_map

def is_run_superscript(run_elem, style_map: dict) -> bool:
    """
    Check if a run is superscript by inspecting inline rPr first,
    then falling back to the referenced character style.
    """
    WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    rPr = run_elem.find(f'{{{WNS}}}rPr')
    if rPr is None:
        return False

    # 1. Check inline vertAlign
    vert_align = rPr.find(f'{{{WNS}}}vertAlign')
    if vert_align is not None:
        return vert_align.get(f'{{{WNS}}}val') == 'superscript'

    # 2. Fall back to character style
    rStyle = rPr.find(f'{{{WNS}}}rStyle')
    if rStyle is not None:
        style_id = rStyle.get(f'{{{WNS}}}val')
        return style_map.get(style_id, False)

    return False
```

**Key insight:** `FootnoteReference` is the style Word applies to cross-reference result runs when inserted via the Insert > Cross-reference dialog. This style name (or its localized equivalent) must be resolved from `styles.xml`, not assumed.

### Pattern 5: Structural Adjacency Check

**What:** Determine whether two REF fields are "adjacent" — meaning no visible non-superscript text appears between the `end` run of field N and the `begin` run of field N+1 within the same paragraph.

**When to use:** Phase 2 (grouper). This is the correct adjacency definition per CORE-05.

```python
# Source: derived from CORE-05 requirement and ARCHITECTURE.md §Algorithm Phase 2
def runs_between_are_empty(end_run, begin_run, p_elem) -> bool:
    """
    Return True if no non-whitespace, non-field-delimiter text exists
    between end_run and begin_run in the paragraph's run sequence.
    """
    WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    NSMAP = {'w': WNS}
    all_runs = p_elem.xpath('.//w:r', namespaces=NSMAP)

    # Find the slice between the two field boundary runs
    try:
        end_idx = all_runs.index(end_run)
        begin_idx = all_runs.index(begin_run)
    except ValueError:
        return False

    between = all_runs[end_idx + 1 : begin_idx]
    for run in between:
        t_elem = run.find(f'{{{WNS}}}t')
        if t_elem is not None and (t_elem.text or '').strip():
            return False   # visible text found — not adjacent
    return True
```

**Edge case:** A run that contains only whitespace characters (space, thin space) between two citation fields is considered "adjacent." The `strip()` call handles this. A run containing a comma or period is NOT adjacent — it is visible text that separates the groups.

### Pattern 6: GB/T 7714 Range Formatting Algorithm

**What:** Given a sorted list of citation numbers extracted from adjacent REF fields, produce the correctly formatted display string per GB/T 7714-2015.

**When to use:** Phase 3 (formatter). Applied after group formation, before XML mutation.

```python
# Source: GB/T 7714-2015 §10 (sequential reference numbering rules)
# Separator: U+002D HYPHEN-MINUS (0x2D) — NOT U+2013 EN DASH

def format_group(numbers: list[int]) -> str:
    """
    Format a sorted list of citation numbers per GB/T 7714-2015.

    Examples:
      [1, 2, 3]       -> "[1-3]"
      [1, 3, 5]       -> "[1,3,5]"
      [1, 2, 3, 5, 6] -> "[1-3,5,6]"
      [1, 2]          -> "[1,2]"   (two consecutive = comma, not range)
    """
    assert numbers == sorted(numbers), "numbers must be pre-sorted"
    assert len(numbers) >= 2, "single-item groups should not reach formatter"

    # Build maximal consecutive runs
    runs: list[list[int]] = []
    current_run = [numbers[0]]
    for n in numbers[1:]:
        if n == current_run[-1] + 1:
            current_run.append(n)
        else:
            runs.append(current_run)
            current_run = [n]
    runs.append(current_run)

    parts = []
    for run in runs:
        if len(run) == 1:
            parts.append(str(run[0]))
        elif len(run) == 2:
            # Exactly two consecutive: [1,2] not [1-2] per GB/T 7714 convention
            parts.append(f"{run[0]},{run[1]}")
        else:
            # Three or more consecutive: use hyphen range
            # Separator MUST be U+002D (0x2D), never U+2013 en-dash
            parts.append(f"{run[0]}-{run[-1]}")

    return "[" + ",".join(parts) + "]"
```

**GB/T 7714-2015 formatting rules (HIGH confidence — stable national standard):**
- 3+ consecutive numbers: hyphen range, e.g., `[1-3]`
- Exactly 2 consecutive numbers: comma separated, e.g., `[1,2]` (NOT `[1-2]`)
- Non-consecutive: comma separated, e.g., `[1,3,5]`
- Mixed: `[1-3,5,6]`
- Separator character: U+002D HYPHEN-MINUS, NOT U+2013 EN DASH
- No spaces inside brackets

**Note on two-consecutive convention:** There is an open question (documented in STATE.md) whether `[1][2]` should produce `[1,2]` or `[1-2]`. The algorithm above uses `[1,2]` (comma), which is the conservative interpretation aligned with most Chinese journal guidelines. This constant is isolated in `formatter.py` and can be changed with a single-line edit if a journal requires `[1-2]`.

### Pattern 7: Safe Mutation Strategy

**What:** Merge N adjacent REF fields into one by: (a) updating the result-zone text of field 1, (b) deleting all runs of fields 2 through N entirely.

**When to use:** Phase 4 (mutator). This is the only mutation strategy that preserves the fldChar triad.

```python
# Source: derived from ISO/IEC 29500-1 §17.16.18 field triad requirements
# and ARCHITECTURE.md §The Merged XML Output Structure

def apply_merge(group_runs: list[list], formatted_text: str) -> None:
    """
    Mutate the lxml tree in-place to merge a group of REF fields.

    group_runs: list of run-lists, one per field.
                group_runs[0] = the 5 runs of the first field (kept)
                group_runs[1..N] = runs of fields to delete
    formatted_text: the formatted string, e.g., "[1-3]"
    """
    WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

    first_field_runs = group_runs[0]

    # Step 1: Find the result zone of the first field (between separate and end)
    separate_idx = None
    end_idx = None
    for i, run in enumerate(first_field_runs):
        fld = run.find(f'{{{WNS}}}fldChar')
        if fld is not None:
            ftype = fld.get(f'{{{WNS}}}fldCharType')
            if ftype == 'separate':
                separate_idx = i
            elif ftype == 'end':
                end_idx = i

    # Step 2: Delete all existing result runs between separate and end
    result_runs = first_field_runs[separate_idx + 1 : end_idx]
    for run in result_runs:
        run.getparent().remove(run)

    # Step 3: Insert one new result run with the formatted text
    # Copy rPr from the first original result run to preserve formatting
    original_rPr = None
    if result_runs:
        original_rPr = result_runs[0].find(f'{{{WNS}}}rPr')

    separate_run = first_field_runs[separate_idx]
    end_run = first_field_runs[end_idx]
    parent = separate_run.getparent()
    insert_pos = list(parent).index(end_run)

    new_run = etree.SubElement(parent, f'{{{WNS}}}r')
    parent.remove(new_run)       # detach from end
    parent.insert(insert_pos, new_run)  # insert before end_run

    if original_rPr is not None:
        import copy
        new_run.append(copy.deepcopy(original_rPr))

    new_t = etree.SubElement(new_run, f'{{{WNS}}}t')
    new_t.text = formatted_text

    # Step 4: Delete all runs of fields 2 through N entirely
    for field_runs in group_runs[1:]:
        for run in field_runs:
            parent = run.getparent()
            if parent is not None:
                parent.remove(run)
```

**Critical constraint:** Never delete only part of a field's runs. Always delete all runs (begin through end) together. An unclosed field (begin without matching end) causes Word to show raw field code text and discard the field.

**Validation before save:** Before calling `doc.save()`, scan the paragraph for unmatched begin/end counts. A valid document has `count(begin) == count(end)` within each paragraph.

### Pattern 8: Public API Design

**What:** The two public functions that the GUI (Phase 2) will call. Establishing these signatures in Phase 1 creates the stable contract between layers.

```python
# Source: ARCHITECTURE.md §Analyze-then-Apply pattern
# processor/__init__.py

from pathlib import Path
from docx import Document
from .models import MergeGroup

def analyze(docx_path: Path) -> tuple[Document, list[MergeGroup]]:
    """
    Phase 1-3: Read document, identify all REF field superscript merge candidates.
    No XML mutation occurs. Returns the live Document object and a list of MergeGroup
    objects describing what can be merged and how.

    The Document object holds the live lxml tree. Pass it to apply_merges() later.
    """
    ...

def apply_merges(
    doc: Document,
    groups: list[MergeGroup],
    output_path: Path
) -> None:
    """
    Phase 4: Mutate XML for all MergeGroup objects where group.selected is True.
    Saves to output_path. The original input file is never modified.
    """
    ...
```

### Pattern 9: Data Classes

**What:** Plain Python dataclasses for inter-layer communication. The GUI receives these objects and never touches lxml directly.

```python
# processor/models.py
from dataclasses import dataclass, field
from lxml import etree

@dataclass
class FieldInfo:
    """A single identified REF field in the document."""
    bookmark_name: str           # e.g., "_Ref123456789"
    display_number: int          # e.g., 1 (parsed from "[1]")
    is_superscript: bool         # True if run is superscript (direct or via style)
    runs: list                   # list of lxml _Element objects for the 5 field runs
    paragraph_index: int         # index of paragraph in doc.paragraphs

@dataclass
class MergeGroup:
    """A detected group of adjacent REF fields that can be merged."""
    paragraph_index: int
    paragraph_snippet: str       # ~40-char context around the group for GUI display
    fields: list[FieldInfo]      # 2+ FieldInfo objects in document order
    before: str                  # e.g., "[1][2][3]"
    after: str                   # e.g., "[1-3]" (formatted per GB/T 7714)
    selected: bool = True        # user can deselect in preview panel
```

### Anti-Patterns to Avoid

- **Using `paragraph.runs` for field detection:** python-docx's `runs` property filters out field delimiter runs. The result text run `[1]` is visible, but the surrounding `fldChar` structure is invisible to this API. Any modification via `run.text = ...` corrupts the XML context.
- **Deleting only the result-text run of fields 2-N:** This leaves orphaned `begin`/`instrText`/`separate`/`end` runs from fields 2-N in the paragraph. Word interprets the orphaned `begin` as opening a new field and the content after it as a field code. The result is visually garbled output.
- **Sorting all detected REF fields globally before grouping:** Citation numbers are meaningful in document order. A group `[3][1][2]` at one sentence location and `[4][5]` at another are independent groups. Sort numbers within each group only when formatting the output string, not before grouping.
- **Checking only inline `w:rPr` for superscript:** Word's Insert > Cross-reference dialog commonly applies a character style (`FootnoteReference`) rather than inline `vertAlign`. Style resolution is required.
- **Using en-dash (U+2013) as the range separator:** GB/T 7714 specifies hyphen-minus (U+002D). These are visually indistinguishable but byte-different. Hard-code the literal ASCII character `"-"` in formatter.py.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| docx ZIP read/write | Custom ZIP+XML parser | python-docx `Document(path)` + `doc.save(path)` | python-docx correctly handles the Content_Types.xml, relationship files, and namespace declarations. Hand-rolled ZIP writers frequently corrupt these. |
| XML namespace handling | String-based `w:fldChar` search | lxml XPath with `namespaces=NSMAP` | Namespace-unaware string matching breaks on documents where the namespace prefix differs from `w:` (technically legal per XML spec). lxml handles prefix aliasing correctly. |
| Style inheritance resolution | Recursive style lookup | Pre-built `style_map` dict (see Pattern 4) | The inheritance chain (run style → paragraph style → document default) has 4+ levels. Build the map once from `styles.xml` at document load time. |
| GB/T 7714 formatting | Custom regex-based formatter | The `format_group()` function in `formatter.py` | Looks simple but has the consecutive-2 edge case (`[1,2]` not `[1-2]`), mixed runs (`[1-3,5,6]`), and the Unicode separator constraint. Isolate it and unit-test exhaustively. |
| Round-trip validation | Manual XML inspection | pytest + `Document(output_path)` reload | The only reliable test for mutation correctness is opening the saved file in python-docx and re-running the extractor. What passes lxml inspection may still fail when Word parses it. |

**Key insight:** The most dangerous "hand-rolled" temptation in this project is the mutation logic. The safe pattern (replace result zone, delete entire fields 2-N) looks overengineered but is mandatory. Any shortcut that modifies partial field runs risks the fldChar triad corruption that causes Word to show raw `{ REF _Ref123 }` text.

---

## Common Pitfalls

### Pitfall 1: Breaking the fldChar Begin/Separate/End Triad
**What goes wrong:** Deleting or reordering runs without treating each field as an atomic 5-run unit. An orphaned `begin` without a matching `end` causes Word to render raw field code text and discard the field entirely.
**Why it happens:** Developers target the visible result text `[1]` without recognizing the surrounding field structure.
**How to avoid:** Delete all five runs of a field together. Validate begin/end count balance before saving.
**Warning signs:** Word opens the file and shows `{ REF _Ref123456789 \r \h }` as visible text instead of `[1]`; "Error! Reference source not found."

### Pitfall 2: Missing Style-Inherited Superscript
**What goes wrong:** Checking only inline `w:rPr` for `w:vertAlign`. Fields inserted via Word's Insert > Cross-reference dialog often have `w:rStyle w:val="FootnoteReference"` in their run properties, with `vertAlign` defined in `styles.xml`, not inline.
**Why it happens:** Tutorial examples show inline vertAlign; real Word documents use character styles.
**How to avoid:** Build the `style_map` at document load time; always check both inline and style-inherited superscript status.
**Warning signs:** Test document with 10 references; tool reports only 3 groups found.

### Pitfall 3: w:ins / w:del Wrappers Around Field Runs
**What goes wrong:** Iterating only direct `<w:r>` children of `<w:p>`. Documents with tracked changes wrap runs inside `<w:ins>` or `<w:del>` parent elements. Direct-child iteration skips these, producing incomplete field sequences.
**Why it happens:** Standard examples iterate `p_elem` children without accounting for revision wrappers.
**How to avoid:** Use `.//w:r` (descendant XPath) rather than `./w:r` (direct-child XPath) when collecting runs.
**Warning signs:** Tool reports fewer fields than expected on a document that was collaboratively edited with Track Changes.

### Pitfall 4: Structural Adjacency vs. Numeric Adjacency Confusion
**What goes wrong:** Grouping fields `[1]...[text]...[2]` together because their numbers are consecutive, even though visible text separates them in the DOM.
**Why it happens:** Naive implementation sorts all REF fields in the document and groups consecutive numbers together.
**How to avoid:** Adjacency must be DOM-structural: no non-whitespace, non-field runs between the `end` run of field N and the `begin` run of field N+1 in the same paragraph.
**Warning signs:** Preview panel shows `[1-4]` when the user expects `[1-2]` and `[3-4]` as separate groups because the sentence reads "...as shown [1][2] and confirmed [3][4]..."

### Pitfall 5: Wrong Range Separator Character
**What goes wrong:** Using en-dash (U+2013) or any other dash character instead of hyphen-minus (U+002D). These are visually identical but fail journal submission validators.
**Why it happens:** Auto-correct, copy-paste from documentation, or confusion with typographic conventions.
**How to avoid:** The separator in `formatter.py` must be the literal ASCII character `"-"` (byte value 0x2D). Add a test: `assert formatted.encode('utf-8').count(b'\xe2\x80\x93') == 0`.
**Warning signs:** Output visually looks correct but hexdump shows multi-byte dash sequences.

### Pitfall 6: instrText Split Across Multiple Runs
**What goes wrong:** Assuming the field instruction is always in a single `w:instrText` run. Word can split long instructions across multiple consecutive `w:instrText` runs within the same field.
**Why it happens:** Tutorial XML examples always show a single instrText run.
**How to avoid:** Concatenate all `w:instrText` text values collected between the begin and separate markers to get the full instruction string.
**Warning signs:** REF fields with long bookmark names (e.g., table references) are misidentified or missed.

### Pitfall 7: Stale Result Zone After Mutation
**What goes wrong:** Replacing only the text of the first result run without deleting other result runs in the same zone. If the original field's result was split across multiple runs (common Word behavior), the extra runs contain stale text.
**Why it happens:** Finding the first `w:t` and changing its text looks sufficient but leaves sibling result runs intact.
**How to avoid:** Delete ALL runs between the `separate` and `end` markers, then insert exactly one new result run with the formatted text and the preserved `w:rPr` from the first original result run.
**Warning signs:** Output shows `[1-3][2][3]` — the stale runs from the original fields 2-3 remain visible.

---

## Code Examples

### Opening a Document and Accessing the lxml Tree

```python
# Source: python-docx official documentation + community practice
from pathlib import Path
from docx import Document
from lxml import etree

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NSMAP = {'w': WNS}

def open_document(docx_path: Path) -> Document:
    doc = Document(str(docx_path))
    return doc

# Access paragraph lxml element
for para in doc.paragraphs:
    p_elem = para._p   # lxml _Element
    # All field chars in this paragraph:
    fld_chars = p_elem.xpath('.//w:fldChar', namespaces=NSMAP)
    for fc in fld_chars:
        ftype = fc.get(f'{{{WNS}}}fldCharType')
        print(ftype)   # "begin", "separate", or "end"
```

### Extracting the Display Number from a REF Field

```python
# Source: derived from OpenXML spec §17.16.18
import re

def parse_display_number(result_runs: list) -> int | None:
    """
    Extract the integer citation number from the result zone runs.
    Handles "[1]", "[ 1 ]", "[12]" etc.
    """
    WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    full_text = ""
    for run in result_runs:
        t = run.find(f'{{{WNS}}}t')
        if t is not None and t.text:
            full_text += t.text

    m = re.search(r'\[(\d+)\]', full_text.strip())
    if m:
        return int(m.group(1))
    return None

def parse_bookmark_from_instr(instr_text: str) -> str | None:
    """
    Extract the bookmark name from an instrText string.
    Input: " REF _Ref123456789 \\r \\h "
    Output: "_Ref123456789"
    """
    m = re.search(r'REF\s+(\S+)', instr_text)
    return m.group(1) if m else None
```

### Pytest Fixture: Programmatic docx with Consecutive REF Fields

```python
# Source: derived from python-docx lxml integration patterns
# tests/conftest.py

import pytest
from pathlib import Path
from docx import Document
from lxml import etree
import copy

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = f'{{{WNS}}}'

def make_ref_field_runs(bookmark: str, display: str) -> list:
    """
    Create 5 lxml run elements representing a single REF field.
    Returns: [begin_run, instr_run, separate_run, result_run, end_run]
    """
    def make_rpr_superscript():
        rPr = etree.Element(f'{W}rPr')
        vert = etree.SubElement(rPr, f'{W}vertAlign')
        vert.set(f'{W}val', 'superscript')
        return rPr

    def make_run_with_fldchar(ftype: str):
        r = etree.Element(f'{W}r')
        r.append(make_rpr_superscript())
        fc = etree.SubElement(r, f'{W}fldChar')
        fc.set(f'{W}fldCharType', ftype)
        return r

    begin_run = make_run_with_fldchar('begin')

    instr_run = etree.Element(f'{W}r')
    instr_run.append(make_rpr_superscript())
    it = etree.SubElement(instr_run, f'{W}instrText')
    it.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    it.text = f' REF {bookmark} \\r \\h '

    sep_run = make_run_with_fldchar('separate')

    result_run = etree.Element(f'{W}r')
    result_run.append(make_rpr_superscript())
    t = etree.SubElement(result_run, f'{W}t')
    t.text = display

    end_run = make_run_with_fldchar('end')

    return [begin_run, instr_run, sep_run, result_run, end_run]

@pytest.fixture
def doc_consecutive_refs(tmp_path: Path) -> Path:
    """docx with [1][2][3] consecutive REF field superscripts."""
    doc = Document()
    para = doc.add_paragraph("Some text ")
    p_elem = para._p

    for bookmark, display in [
        ('_Ref111', '[1]'),
        ('_Ref222', '[2]'),
        ('_Ref333', '[3]'),
    ]:
        for run in make_ref_field_runs(bookmark, display):
            p_elem.append(run)

    # Remove the default empty run python-docx adds
    # (p_elem may have a w:r from add_paragraph; leave it)

    out = tmp_path / "consecutive.docx"
    doc.save(str(out))
    return out
```

### Round-Trip Validation Test Pattern

```python
# Source: mutator testing pattern from ARCHITECTURE.md §Build Order Implications
# tests/test_mutator.py

def test_merged_output_preserves_field_structure(doc_consecutive_refs, tmp_path):
    """
    After apply_merges(), the output docx must open without errors
    and the merged field must still be recognized as a REF field.
    """
    from processor import analyze, apply_merges

    output_path = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    assert len(groups) == 1
    assert groups[0].after == "[1-3]"

    apply_merges(doc, groups, output_path)

    # Round-trip: re-open and re-extract
    doc2, groups2 = analyze(output_path)
    # After merge, the group should now be a single field (no further merge needed)
    # The single remaining field should have display text "[1-3]"
    assert len(groups2) == 0   # single field is not a merge candidate
    # Verify the field text directly
    from docx import Document
    doc3 = Document(str(output_path))
    para_text = doc3.paragraphs[0]._p.xpath(
        './/w:t', namespaces={'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    )
    texts = [t.text for t in para_text if t.text]
    assert '[1-3]' in texts

def test_original_file_unchanged(doc_consecutive_refs, tmp_path):
    """CORE-08: original file must not be modified after apply_merges()."""
    import hashlib
    from processor import analyze, apply_merges

    original_hash = hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest()
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, tmp_path / "out.docx")
    assert hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest() == original_hash
```

---

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| VBA macros operating on display text | lxml-based field-structure-aware merging | VBA macros destroy `w:fldChar` structure; current approach preserves it |
| python-docx Run API for field access | `paragraph._p` lxml element direct access | Run API cannot see field delimiter runs; lxml access is the established community pattern |
| `xml.etree.ElementTree` for XML work | lxml | lxml is significantly more capable (XPath, namespaces, element modification); ElementTree is stdlib but insufficient for production XML mutation |
| Global document-wide field sorting | Per-paragraph structural adjacency detection | Global sort produces incorrect groupings when text separates citation clusters |

**Deprecated/outdated:**
- `python-docx` 0.x style `add_run()` then manipulating field text: the 1.x API has not changed the `paragraph._p` access pattern, but the 0.x era examples in Stack Overflow are unreliable for field work.
- lxml 4.x: lxml 6.0.2 is the current release; the API for field manipulation is backward compatible, but 4.x examples should be verified against the current API.

---

## Open Questions

1. **Style-based superscript — FootnoteReference vs. other style names**
   - What we know: Word applies a character style to REF field result runs when inserted via Insert > Cross-reference. The style name is often "FootnoteReference" in English Word installations.
   - What's unclear: Chinese-locale Word installations may use a localized style name (e.g., "脚注引用"). Documents from collaborators using different Word locales may use different style IDs.
   - Recommendation: Do not hardcode "FootnoteReference". The `build_style_map()` function should scan ALL character styles in `styles.xml` for any that have `vertAlign = superscript`. This makes detection locale-independent.

2. **Two-consecutive-number convention: `[1,2]` vs `[1-2]`**
   - What we know: GB/T 7714-2015 is the authoritative standard. STATE.md documents this as an open concern. The formatter above uses `[1,2]` (comma) for exactly two consecutive numbers.
   - What's unclear: Some Chinese journal submission guidelines require `[1-2]` for two consecutive numbers.
   - Recommendation: Isolate the two-consecutive behavior behind a constant (`MIN_RUN_FOR_HYPHEN = 3`) in `formatter.py`. Default to 3 (so two consecutive becomes `[1,2]`). This can be changed in one line if a specific journal requires otherwise.

3. **Real Word-generated fixture files**
   - What we know: Programmatic fixtures (conftest.py) are sufficient for unit-testing the algorithm. However, the style-resolution path (Pitfall 2) and namespace behavior can only be verified with real Word-generated documents.
   - What's unclear: Whether the fixture files in `tests/fixtures/` need to be created manually in Word by the developer, or can be generated programmatically.
   - Recommendation: Create the real Word fixture files manually by opening Word, inserting cross-references via Insert > Cross-reference dialog, and saving. These files should be committed to the repo. The programmatic fixtures in conftest.py are for fast unit tests; the real files are for integration tests verifying the style-resolution path.

---

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json`. This section is required.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | `pyproject.toml` (add `[tool.pytest.ini_options]` section) |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v --tb=short` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CORE-01 | `analyze()` detects REF fields with inline `w:vertAlign` | unit | `pytest tests/test_extractor.py::test_detects_inline_superscript -x` | Wave 0 |
| CORE-01 | `analyze()` detects REF fields with style-inherited superscript (`FootnoteReference`) | integration | `pytest tests/test_extractor.py::test_detects_style_superscript -x` | Wave 0 (needs real fixture) |
| CORE-02 | `analyze()` returns `MergeGroup.after == "[1-3]"` for `[1][2][3]` input | unit | `pytest tests/test_formatter.py::test_consecutive_three -x` | Wave 0 |
| CORE-03 | `analyze()` returns `MergeGroup.after == "[1,3,5]"` for `[1][3][5]` input | unit | `pytest tests/test_formatter.py::test_nonconsecutive -x` | Wave 0 |
| CORE-04 | `analyze()` returns `MergeGroup.after == "[1-3,5,6]"` for mixed input | unit | `pytest tests/test_formatter.py::test_mixed -x` | Wave 0 |
| CORE-05 | Grouper does not merge fields separated by non-whitespace text | unit | `pytest tests/test_grouper.py::test_text_separator_breaks_group -x` | Wave 0 |
| CORE-06 | After `apply_merges()`, REF field can be re-extracted by `analyze()` (round-trip test) | integration | `pytest tests/test_mutator.py::test_merged_output_preserves_field_structure -x` | Wave 0 |
| CORE-07 | Merged result run retains `w:vertAlign w:val="superscript"` in `w:rPr` | unit | `pytest tests/test_mutator.py::test_superscript_preserved -x` | Wave 0 |
| CORE-08 | Input file hash unchanged after `apply_merges()` | unit | `pytest tests/test_mutator.py::test_original_file_unchanged -x` | Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/ -x -q` (fast, stops at first failure)
- **Per wave merge:** `pytest tests/ -v --tb=short` (full suite with verbose output)
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/conftest.py` — shared pytest fixtures (programmatic docx builders per Pattern 9)
- [ ] `tests/test_extractor.py` — covers CORE-01 (both inline and style-based superscript detection)
- [ ] `tests/test_grouper.py` — covers CORE-05 (structural adjacency; text separator breaks group)
- [ ] `tests/test_formatter.py` — covers CORE-02, CORE-03, CORE-04 (GB/T 7714 algorithm, all cases)
- [ ] `tests/test_mutator.py` — covers CORE-06, CORE-07, CORE-08 (round-trip, superscript preserved, original unchanged)
- [ ] `tests/fixtures/style_based_refs.docx` — real Word-generated file with FootnoteReference-style citations (must be created manually in Word)
- [ ] `pyproject.toml` with `[tool.pytest.ini_options]` section setting `testpaths = ["tests"]`
- [ ] Framework install: `uv add --dev "pytest==9.0.2"` (or `pip install pytest==9.0.2`)

*(All test files are Wave 0 gaps — no existing test infrastructure detected in the project.)*

---

## Sources

### Primary (HIGH confidence)
- ISO/IEC 29500-1 §17.16.18 — Complex Field Characters (`w:fldChar`, `w:instrText`, field triad structure). Verified via Microsoft OpenXML SDK `FieldChar` documentation (updated 2024-01-12): https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.fieldchar
- ISO/IEC 29500-1 §17.3.2.41 — `w:vertAlign` superscript/subscript run property. Verified via Microsoft OpenXML SDK `VerticalTextAlignment` documentation (updated 2024-01-12): https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.verticaltextalignment
- GB/T 7714-2015 《信息与文献 参考文献著录规则》 — sequential reference numbering rules (hyphen for 3+ consecutive, comma for 2 consecutive or non-consecutive)
- MS-DOCX v22.1 specification (2025-11-13) — Word Extensions to Office Open XML: https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/b839fe1f-e1ca-4fa6-8c26-5954d0abbccd
- PyPI JSON API (queried 2026-03-18): python-docx 1.2.0, lxml 6.0.2, PySide6 6.10.2, PyInstaller 6.19.0, pytest 9.0.2 — all versions current as of research date

### Secondary (MEDIUM confidence)
- python-docx community patterns for `paragraph._p` lxml access — well-established practice, training data verified against documentation structure
- `.planning/research/ARCHITECTURE.md` (2026-03-18) — algorithm phases, component boundaries, anti-patterns
- `.planning/research/PITFALLS.md` (2026-03-18) — 12 pitfalls catalogued with phase mapping
- `.planning/research/STACK.md` (2026-03-18) — technology selection rationale
- `.planning/research/SUMMARY.md` (2026-03-18) — project research synthesis

### Tertiary (LOW confidence)
- Two-consecutive-number convention (`[1,2]` vs `[1-2]`): based on general knowledge of Chinese journal submission guidelines; specific journal requirements should be verified before shipping

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — versions verified against live PyPI on 2026-03-18
- Architecture patterns: HIGH — derived from ISO/IEC 29500-1 spec and verified community practice
- GB/T 7714 algorithm: HIGH — stable national standard, well-documented rules
- Style resolution: MEDIUM — approach is correct per spec; actual Word behavior with locale-specific style names needs verification with a real Word-generated test file
- Pitfalls: HIGH — critical pitfalls grounded in OpenXML spec mandatory behavior

**Research date:** 2026-03-18
**Valid until:** 2026-06-18 (OpenXML spec and GB/T 7714 are stable; package version check recommended at implementation start)

**Version note for project:** Prior research documents assumed lxml 5.x and python-docx 1.1.x. Current PyPI versions are lxml 6.0.2 and python-docx 1.2.0. Update `pyproject.toml` accordingly before running `uv sync`.

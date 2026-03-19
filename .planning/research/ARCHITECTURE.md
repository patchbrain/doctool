# Architecture Research

**Domain:** Cross-platform desktop tool for Word docx cross-reference field manipulation
**Researched:** 2026-03-18
**Confidence:** HIGH — XML structure from ISO/IEC 29500-1 (via Microsoft OpenXML SDK official docs). GUI/pipeline component boundaries from established Python desktop tool patterns.

---

## Word XML Structure: How Cross-Reference Fields Work

This section is the foundation of everything. Before designing any component boundary, the processor must understand what it is manipulating.

### The docx File Format

A `.docx` file is a ZIP archive. The primary content lives in `word/document.xml`. That file contains `<w:body>` → `<w:p>` (paragraph) → `<w:r>` (run) elements. Paragraphs are the unit of text blocks; runs are sequences of characters sharing the same formatting.

### Complex Fields: The Core Mechanism

Word stores cross-references as **complex fields** (as opposed to simple fields). A complex field is split across multiple runs in the same paragraph using three delimiter runs:

| Element | Attribute | Purpose |
|---------|-----------|---------|
| `w:fldChar` | `w:fldCharType="begin"` | Opens the field |
| `w:instrText` | — | Contains the field instruction code (e.g., `REF _Ref123456789 \r \h`) |
| `w:fldChar` | `w:fldCharType="separate"` | Separates instruction from result |
| `w:t` | — | The displayed field result (e.g., `[1]`) |
| `w:fldChar` | `w:fldCharType="end"` | Closes the field |

Source: ISO/IEC 29500-1 §17.16.18, confirmed via [Microsoft OpenXML SDK docs](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.fieldchar) (updated 2024-01-12).

### Complete XML for a Single Cross-Reference Superscript `[1]`

```xml
<!-- All runs below are siblings inside the same <w:p> paragraph element -->

<!-- Run 1: field BEGIN marker (with superscript formatting) -->
<w:r>
  <w:rPr>
    <w:vertAlign w:val="superscript"/>
  </w:rPr>
  <w:fldChar w:fldCharType="begin"/>
</w:r>

<!-- Run 2: field INSTRUCTION (REF bookmark \r = insert reference number, \h = hyperlink) -->
<w:r>
  <w:rPr>
    <w:vertAlign w:val="superscript"/>
  </w:rPr>
  <w:instrText xml:space="preserve"> REF _Ref123456789 \r \h </w:instrText>
</w:r>

<!-- Run 3: field SEPARATOR (begin of result area) -->
<w:r>
  <w:rPr>
    <w:vertAlign w:val="superscript"/>
  </w:rPr>
  <w:fldChar w:fldCharType="separate"/>
</w:r>

<!-- Run 4: field RESULT (the text Word displays in the document) -->
<w:r>
  <w:rPr>
    <w:vertAlign w:val="superscript"/>
  </w:rPr>
  <w:t>[1]</w:t>
</w:r>

<!-- Run 5: field END marker -->
<w:r>
  <w:rPr>
    <w:vertAlign w:val="superscript"/>
  </w:rPr>
  <w:fldChar w:fldCharType="end"/>
</w:r>
```

**Key observations for the processor:**
1. Each field spans exactly **5 runs** in the typical case (begin, instrText, separate, result, end). Word may occasionally split instrText across multiple runs if the instruction is long — the processor must handle this.
2. The bookmark name in `w:instrText` (`_Ref123456789`) is Word's internal identifier. The `\r` switch tells Word to display the reference number. The `\h` switch makes it a hyperlink anchor.
3. The **displayed number** (e.g., `[1]`) lives in the `<w:t>` element of the result run — this is what the processor reads to determine the citation number.
4. Superscript formatting is applied **per run** via `<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>`. It is present on all five runs of a REF field cross-reference.

### Superscript Formatting: `w:vertAlign`

Source: ISO/IEC 29500-1 §17.3.2.41, confirmed via [Microsoft OpenXML SDK docs](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.verticaltextalignment) (updated 2024-01-12).

```xml
<w:rPr>
  <w:vertAlign w:val="superscript"/>
</w:rPr>
```

`w:vertAlign` is a leaf element inside `w:rPr` (run properties). Valid values are `superscript`, `subscript`, and `baseline`. The processor uses this to:
1. **Identify** REF field runs as superscripts (necessary but not sufficient — cross-reference fields typically have this, but plain-text superscripts do as well).
2. **Preserve** it on the merged output run.

Detection of cross-reference fields must use `w:fldChar` + `w:instrText` (the field structure), not just `w:vertAlign`. A run can be superscript without being a REF field.

### Consecutive Cross-References in the Same Paragraph

When a user inserts `[1][2][3]` as consecutive Word cross-references, they appear as three sequential field blocks within the same `<w:p>`. There is typically no text between them — the `end` run of field N is immediately followed by the `begin` run of field N+1.

```xml
<w:p>
  <!-- ... earlier text runs ... -->

  <!-- Field [1]: 5 runs -->
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:instrText> REF _Ref111 \r \h </w:instrText></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:t>[1]</w:t></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="end"/></w:r>

  <!-- Field [2]: 5 runs -->
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:instrText> REF _Ref222 \r \h </w:instrText></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:t>[2]</w:t></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="end"/></w:r>

  <!-- Field [3]: 5 runs -->
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:instrText> REF _Ref333 \r \h </w:instrText></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>
  <w:r><w:rPr>...</w:rPr><w:t>[3]</w:t></w:r>
  <w:r><w:rPr>...</w:rPr><w:fldChar w:fldCharType="end"/></w:r>

  <!-- ... later text runs ... -->
</w:p>
```

### The Merged XML Output Structure

After merging `[1][2][3]` → `[1-3]`, the processor must produce a single REF field (retaining the first field's bookmark) with an updated display text:

```xml
<!-- After merge: single field with updated display text -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="begin"/>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:instrText xml:space="preserve"> REF _Ref111 \r \h </w:instrText>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="separate"/>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:t>[1-3]</w:t>  <!-- updated display text -->
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="end"/>
</w:r>
<!-- fields [2] and [3] are removed entirely -->
```

**Design decision:** Keep the first field's bookmark (`_Ref111`). When users later update fields in Word, this field will refresh to the correct number. Fields for `[2]` and `[3]` are deleted. The display text `[1-3]` represents all three — it cannot be "live-updated" for all three simultaneously from a single REF anchor, but this is the correct tradeoff: the user ran this tool on a near-final draft, accepting that the display text is now static for the range.

---

## Algorithm: Detecting and Merging Consecutive Reference Superscripts

### Phase 1: Field Extraction

For each paragraph (`w:p`) in the document body:

1. Walk all child runs (`w:r`) in document order.
2. Track a **field stack** using the fldCharType markers:
   - `begin` → push a new field context onto the stack
   - `separate` → transition current context from "instruction" to "result"
   - `end` → pop and finalize the current field context
3. During traversal, collect for each complete field:
   - All constituent run elements (for later deletion/replacement)
   - The `instrText` content (to confirm it is a `REF ... \r` field)
   - The display text from the `<w:t>` in the result section (to extract the number)
   - Whether the runs carry `w:vertAlign = superscript`

**Output:** A list of `FieldInfo` objects per paragraph, each with: `bookmark_name`, `display_number` (int), `is_superscript` (bool), `runs` (list of lxml elements), `paragraph_index`.

### Phase 2: Group Formation (Adjacency Detection)

For each paragraph's `FieldInfo` list:

1. Identify "adjacent" fields: two fields are adjacent if no non-whitespace, non-field text runs appear between the last run of field N and the first run of field N+1.
2. Build **merge candidate groups** — maximal sequences of adjacent superscript REF fields.
3. A group of size 1 (a single citation not adjacent to others) is not a merge candidate.

**Edge cases to handle:**
- A field group where the numbers are NOT in sorted order (e.g., `[3][1][2]`) — sort the group before formatting.
- A field group interrupted by text (e.g., `[1] and [2]`) — these are two separate groups.
- Nested fields (rare in Word cross-references, but possible in some template-generated docs) — detect via stack depth > 1 and skip; do not process nested fields.

### Phase 3: Range Formatting (GB/T 7714)

For each merge candidate group of sorted numbers `[n1, n2, ..., nk]`:

```
runs_of_consecutive = []
current_run = [n1]

for i in range(1, len(numbers)):
    if numbers[i] == numbers[i-1] + 1:
        current_run.append(numbers[i])
    else:
        runs_of_consecutive.append(current_run)
        current_run = [numbers[i]]
runs_of_consecutive.append(current_run)

formatted_parts = []
for run in runs_of_consecutive:
    if len(run) == 1:
        formatted_parts.append(f"{run[0]}")
    elif len(run) == 2:
        formatted_parts.append(f"{run[0]},{run[1]}")   # [1,2] not [1-2] per convention
    else:
        formatted_parts.append(f"{run[0]}-{run[-1]}")  # [1-3]

display_text = "[" + ",".join(formatted_parts) + "]"
```

**GB/T 7714 formatting rules (HIGH confidence):**
- Consecutive 3+ numbers: hyphen range (`[1-3]`)
- Consecutive 2 numbers: comma separated (`[1,2]`) — a range of two is conventionally written as two discrete numbers, not a range
- Non-consecutive: comma separated (`[1,3,5]`)
- Mixed: `[1-3,5,6]`
- No spaces, square brackets, plain hyphen-minus (U+002D)

### Phase 4: XML Mutation

For each confirmed merge group (user has not deselected it):

1. Identify the **first field** in the group — its 5 runs become the merged output.
2. Update the `<w:t>` element text in the result section to the formatted display string.
3. Delete all runs belonging to fields 2 through N in the group (using lxml `element.getparent().remove(element)`).
4. Do NOT modify the `instrText` of the surviving field — it keeps its original bookmark and switches.
5. Preserve `w:rPr` including `w:vertAlign` on all surviving runs.

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        GUI Layer (PySide6)                       │
├──────────────┬──────────────────────────────┬───────────────────┤
│  FilePanel   │      PreviewPanel            │   ActionPanel     │
│              │                              │                   │
│  [Open File] │  [Merge Group 1] [x]         │  [Run Merge]      │
│  [File path] │  "研究表明[1][2][3]中..."     │  [Save As...]     │
│              │  → [1-3]                     │                   │
│              │  [Merge Group 2] [x]         │                   │
│              │  "如图所示[4][5]中..."        │                   │
│              │  → [4,5]                     │                   │
│              │                              │                   │
│              │  Plain-text superscripts     │                   │
│              │  found but not processed: 2  │                   │
└──────────────┴──────────────────────────────┴───────────────────┘
                              |
                    (function calls, pure Python)
                              |
┌─────────────────────────────────────────────────────────────────┐
│                     Processing Layer (Pure Python)               │
├───────────────────────┬─────────────────────────────────────────┤
│   DocxLoader          │   FieldProcessor                        │
│                       │                                         │
│   Document → lxml     │   Phase 1: extract FieldInfo objects    │
│   paragraphs          │   Phase 2: form adjacency groups        │
│                       │   Phase 3: format per GB/T 7714         │
│                       │   Phase 4: mutate XML (lxml)            │
└───────────────────────┴─────────────────────────────────────────┘
                              |
                    (python-docx Document.save())
                              |
┌─────────────────────────────────────────────────────────────────┐
│                         File System                              │
│  input.docx  ──────────────────────────>  input_merged.docx     │
└─────────────────────────────────────────────────────────────────┘
```

---

## Component Responsibilities

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `FilePanel` (GUI) | File selection dialog, display selected path | `MainWindow` → `FieldProcessor` |
| `PreviewPanel` (GUI) | Render merge candidate groups, checkboxes for selective merge | Reads from `FieldProcessor.analyze()` result |
| `ActionPanel` (GUI) | Trigger analysis, trigger merge+save | Calls `FieldProcessor.analyze()` and `FieldProcessor.apply_merges()` |
| `DocxLoader` (processing) | Open docx with python-docx, expose document and lxml paragraph elements | Called by `FieldProcessor` |
| `FieldProcessor` (processing) | All 4 phases: extract, group, format, mutate | Called by GUI, calls `DocxLoader` |
| `MergeGroup` (data model) | Represents one detected group: paragraph index, fields, formatted result, user-selected flag | Used by `FieldProcessor` output, consumed by `PreviewPanel` |

### Critical Boundary: GUI Has No XML Knowledge

The GUI layer (`FilePanel`, `PreviewPanel`, `ActionPanel`) must not manipulate lxml elements directly. It receives data models (`MergeGroup` objects with plain Python attributes like `paragraph_snippet: str`, `before: str`, `after: str`, `selected: bool`) from the processing layer. This boundary makes the processing logic independently testable.

---

## Recommended Project Structure

```
doc-tools/
├── src/
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── main_window.py      # QMainWindow, orchestrates panels
│   │   ├── file_panel.py       # File picker UI component
│   │   ├── preview_panel.py    # Merge group list with checkboxes
│   │   └── action_panel.py     # Run/Save buttons
│   ├── processor/
│   │   ├── __init__.py
│   │   ├── loader.py           # DocxLoader: open docx, expose lxml elements
│   │   ├── extractor.py        # Phase 1: FieldInfo extraction from XML
│   │   ├── grouper.py          # Phase 2: adjacency group formation
│   │   ├── formatter.py        # Phase 3: GB/T 7714 range formatting
│   │   ├── mutator.py          # Phase 4: lxml XML mutation
│   │   └── models.py           # FieldInfo, MergeGroup data classes
│   └── main.py                 # Entry point: QApplication + MainWindow
├── tests/
│   ├── fixtures/               # Sample .docx files for testing
│   │   ├── consecutive_refs.docx
│   │   ├── nonconsecutive_refs.docx
│   │   ├── mixed_refs.docx
│   │   └── no_refs.docx
│   ├── test_extractor.py
│   ├── test_grouper.py
│   ├── test_formatter.py
│   └── test_mutator.py
├── assets/
│   ├── icon.icns               # macOS app icon
│   └── icon.ico                # Windows app icon
├── DocTools.spec               # PyInstaller build spec (committed)
├── pyproject.toml
└── uv.lock
```

### Structure Rationale

- **`src/processor/` is split into 4 modules (one per algorithm phase):** Each phase has distinct concerns and can be tested independently. The mutator (Phase 4) is the most destructive — isolating it means bugs there cannot affect extraction or grouping logic.
- **`src/gui/` has no imports from lxml:** Enforces the component boundary. GUI only imports from `processor/models.py` (data classes) and calls `processor/__init__.py` public functions.
- **`tests/fixtures/` contains real docx files:** The XML manipulation logic must be tested against actual Word-generated files, not hand-crafted XML, because Word's output has namespace declarations and run-splitting behavior that hand-crafted XML may not replicate.

---

## Architectural Patterns

### Pattern 1: Analyze-then-Apply (Two-Phase Execution)

**What:** Separate the read/analysis pass (which produces `MergeGroup` objects) from the write/mutation pass (which modifies XML). The GUI shows analysis results to the user before any mutation occurs.

**When to use:** Any tool where user confirmation is required before destructive operations. This is the whole point of the preview step.

**Trade-offs:** Requires holding the entire document in memory between the two phases. For academic papers (1-10 MB), this is not a concern. The benefit is that the user can deselect groups without re-parsing the document.

```python
# Public API of processor module:
def analyze(docx_path: Path) -> tuple[Document, list[MergeGroup]]:
    """Phase 1-3: read document, return merge candidates. No mutation."""
    ...

def apply_merges(doc: Document, groups: list[MergeGroup], output_path: Path) -> None:
    """Phase 4: mutate XML for selected groups, save to output_path."""
    ...
```

### Pattern 2: lxml XPath for Field Discovery

**What:** Use `paragraph._p.xpath(...)` with the WordprocessingML namespace to locate `w:fldChar` elements, rather than iterating all runs with Python for-loops.

**When to use:** Whenever you need to find elements by type across a tree. XPath is more readable and less error-prone than manual iteration for structural queries.

**Trade-offs:** Requires namespace mapping setup, which is a one-time boilerplate cost.

```python
WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NSMAP = {'w': WNS}

# Find all fldChar elements in a paragraph's lxml element
fld_chars = p_elem.xpath('.//w:fldChar', namespaces=NSMAP)

# Find all instrText elements
instr_texts = p_elem.xpath('.//w:instrText', namespaces=NSMAP)
```

### Pattern 3: Field State Machine for Extraction

**What:** Parse the ordered list of runs in a paragraph using a state machine with states: `OUTSIDE`, `IN_INSTRUCTION`, `IN_RESULT`. Transitions are triggered by `fldCharType` values.

**When to use:** Any ordered sequence with delimiters that must be tracked across multiple elements.

**Trade-offs:** A little more code than ad-hoc parsing but handles nested fields and edge cases without special-casing.

```python
class FieldState(Enum):
    OUTSIDE = "outside"
    IN_INSTRUCTION = "in_instruction"
    IN_RESULT = "in_result"

state = FieldState.OUTSIDE
current_field: list[Element] = []
depth = 0  # for nested field support

for run in paragraph_runs:
    fld_char = run.find(f'{{{WNS}}}fldChar')
    if fld_char is not None:
        ftype = fld_char.get(f'{{{WNS}}}fldCharType')
        if ftype == 'begin':
            depth += 1
            if depth == 1:
                state = FieldState.IN_INSTRUCTION
                current_field = [run]
        elif ftype == 'separate' and depth == 1:
            state = FieldState.IN_RESULT
            current_field.append(run)
        elif ftype == 'end':
            depth -= 1
            if depth == 0:
                current_field.append(run)
                yield finalize_field(current_field)
                state = FieldState.OUTSIDE
                current_field = []
    elif state != FieldState.OUTSIDE:
        current_field.append(run)
```

---

## Data Flow

### Analysis Flow (User Selects File → Preview)

```
User clicks "Open File"
    |
QFileDialog → returns path
    |
analyze(path)
    |
DocxLoader.open(path) → python-docx Document object
    |
for each paragraph:
    FieldExtractor.extract(paragraph) → list[FieldInfo]
    FieldGrouper.group(field_infos) → list[MergeGroup]
    FieldFormatter.format(group) → MergeGroup.after populated
    |
return (document, merge_groups) to GUI
    |
PreviewPanel.render(merge_groups) → checkbox list shown to user
```

### Mutation Flow (User Clicks "Run Merge")

```
User reviews preview, unchecks groups to skip, clicks "Run Merge"
    |
apply_merges(document, selected_groups, output_path)
    |
for each selected MergeGroup:
    FieldMutator.mutate(group) → modifies lxml elements in-memory
    |
document.save(output_path)
    |
"Saved as: input_merged.docx" shown in GUI
```

---

## Anti-Patterns

### Anti-Pattern 1: Modifying Display Text Without Preserving Field Structure

**What people do:** Read the `<w:t>` content of each superscript run, pattern-match `[N]`, replace with merged text, delete adjacent runs.

**Why it's wrong:** This finds ALL superscript `[N]` patterns including plain-text ones, not just REF fields. It destroys the `w:fldChar` / `w:instrText` structure. The resulting text can no longer be updated by Word's "Update Fields" feature. This is what every existing VBA macro approach does.

**Do this instead:** Locate fields by their `w:fldChar` structure. Only modify the `<w:t>` in the result section. Never remove the begin/instrText/separate/end runs.

### Anti-Pattern 2: Using python-docx Run API for Field Manipulation

**What people do:** Iterate `paragraph.runs` and look for `run.text == "[1]"`.

**Why it's wrong:** `paragraph.runs` only returns runs that python-docx considers "normal" text runs. Field delimiter runs (`w:fldChar`, `w:instrText`) are invisible to the `runs` property. You will see the result text `[1]` but not the surrounding field structure, and any modification via `run.text = ...` operates on an object that is detached from the correct XML context.

**Do this instead:** Use `paragraph._p` (the lxml element) and traverse it with XPath or direct child iteration. python-docx is used for document-level access (opening the ZIP, iterating paragraphs); lxml is used for all field-level XML manipulation.

### Anti-Pattern 3: Assuming One Run = One Field Section

**What people do:** Assume the instrText is always in a single run, or the display text is always a single run.

**Why it's wrong:** Word can split a long instruction across multiple consecutive `w:instrText` runs within the same field. After XML round-trips or merge operations, runs can also be split at unexpected boundaries. Collecting all `w:instrText` content between begin and separate markers (concatenating them) is the correct approach.

**Do this instead:** Accumulate all `w:instrText` elements between `begin` and `separate`. Concatenate their text values to get the full instruction string.

### Anti-Pattern 4: Sorting Groups Globally Before Processing

**What people do:** Sort all detected REF fields by citation number across the entire document, then process them.

**Why it's wrong:** Citation numbers are meaningful in document order, not sorted order. A group `[3][1][2]` appearing at one sentence location and `[4][5]` at another are independent groups. Processing needs to be per-paragraph, adjacency-based, not globally number-sorted.

**Do this instead:** Form groups per paragraph based on adjacency. Sort numbers within each group only when formatting the output string.

---

## Integration Points

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| GUI → Processor | Function calls: `analyze(path)`, `apply_merges(doc, groups, output)` | Processor returns pure data (`MergeGroup` list), no GUI objects |
| Processor → python-docx | `Document(path)` for open, `doc.save(path)` for write | python-docx handles ZIP extraction and serialization |
| Processor → lxml | `paragraph._p` for element access, `etree.xpath()` for querying | Direct XML manipulation; no python-docx intermediary for fields |
| Processor → file system | Read via python-docx, write via python-docx | No direct file I/O in processing logic except via python-docx |

### No External Services

This is a fully offline tool. There are no network calls, no APIs, no cloud dependencies. All processing is local. This is a feature, not a limitation — target users (academics) often work on air-gapped networks or have strict data privacy expectations around manuscript drafts.

---

## Build Order Implications for Roadmap

The architecture has a clear dependency chain that dictates phase ordering:

1. **Processing core first (Phases 1-4 of algorithm) — before any GUI.** The XML manipulation logic is the highest-risk component. It must be proven correct with test fixtures before a GUI is built on top of it. Building GUI-first would mean discovering algorithm bugs only through manual UI testing, which is slow and unreliable.

2. **DocxLoader + FieldExtractor before Grouper/Formatter/Mutator.** The extraction (Phase 1) is the foundation; nothing else works without it. Get extraction right first with pytest, then add grouping, then formatting, then mutation.

3. **Mutator requires round-trip testing.** The mutator must be tested with save-and-reload: save the modified document, open it in python-docx again, verify the field structure is intact. Do not skip this — namespace handling bugs in lxml can silently corrupt the output in ways that only appear when Word opens the file.

4. **GUI built against the stable processor API.** Once `analyze()` and `apply_merges()` have confirmed signatures and return types, the GUI can be built against them with confidence. The GUI is simpler than the processor.

5. **PyInstaller packaging is last.** Packaging issues (missing imports, platform-specific paths) are easiest to diagnose when the app logic is already working. Attempting to debug XML manipulation bugs inside a frozen bundle is significantly harder.

---

## Scaling Considerations

This tool processes a single docx file locally. "Scale" means document complexity, not users.

| Concern | Typical (10-page paper) | Large (200-page thesis) | Notes |
|---------|------------------------|------------------------|-------|
| Memory | ~10 MB (lxml tree) | ~100 MB (lxml tree) | python-docx loads entire document into memory. Acceptable for typical academic papers. |
| Processing time | < 1 second | 2-5 seconds | Field extraction is O(N) over runs. No optimization needed. |
| Citation count | 30-100 REF fields | 200-500 REF fields | The grouper operates on per-paragraph lists; even 500 fields processes in milliseconds. |
| First performance concern | Large embedded images in docx (not the text/XML) | Same | python-docx loads the full ZIP including images. This cannot be avoided. |

No performance optimization is needed for v1. The bottleneck, if any, is python-docx's ZIP loading, not the field manipulation logic.

---

## Sources

- ISO/IEC 29500-1 §17.16.18 (Complex Field Character / w:fldChar): [Microsoft OpenXML SDK FieldChar docs](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.fieldchar) — HIGH confidence, official spec reference, updated 2024-01-12
- ISO/IEC 29500-1 §17.3.2.41 (Subscript/Superscript / w:vertAlign): [Microsoft OpenXML SDK VerticalTextAlignment docs](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.verticaltextalignment) — HIGH confidence, official spec reference, updated 2024-01-12
- GB/T 7714-2015 citation formatting rules — HIGH confidence (stable national standard, well-documented)
- Python + lxml + python-docx integration patterns — MEDIUM confidence (training data, well-established community practice)
- PyInstaller project structure patterns — MEDIUM confidence (training data)
- STACK.md and FEATURES.md from this research session (2026-03-18) — context for architecture decisions

---

*Architecture research for: Word docx cross-reference superscript merging tool*
*Researched: 2026-03-18*

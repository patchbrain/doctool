# Project Research Summary

**Project:** doc-tools (Word Cross-Reference Superscript Merger)
**Domain:** Cross-platform desktop GUI tool for Word docx REF field manipulation (GB/T 7714 academic citation formatting)
**Researched:** 2026-03-18
**Confidence:** MEDIUM-HIGH (OpenXML spec and GB/T 7714 standard are HIGH confidence; packaging and distribution details are MEDIUM)

## Executive Summary

This project is a single-purpose desktop utility for Chinese academic authors who use Word cross-references and need their consecutive superscript citations merged into GB/T 7714-compliant ranges (e.g., `[1][2][3]` → `[1-3]`). The correct implementation stack is Python 3.12 + PySide6 + lxml, packaged with PyInstaller as a standalone binary — this is not a stylistic choice but a technical necessity. Word stores cross-references as complex XML "fields" (`w:fldChar` / `w:instrText` structures across multiple runs) that python-docx does not expose through its public API. lxml direct XML manipulation is the only mature path. No existing tool (Zotero, NoteExpress, VBA macros) preserves these field structures during merging, making field preservation the defining technical differentiator.

The recommended architecture is a two-layer design: a pure Python processing core (DocxLoader, FieldExtractor, FieldGrouper, FieldFormatter, FieldMutator) separated by a clean data-model boundary from a PySide6 GUI (FilePanel, PreviewPanel, ActionPanel). This boundary is non-negotiable — the processing core must be independently testable with pytest and real Word-generated fixture files before any GUI is built on top of it. The processing logic follows a strict four-phase pipeline: field extraction via state machine, adjacency group formation, GB/T 7714 range formatting, and XML mutation. The architecture's analyze-then-apply pattern (returning `MergeGroup` objects for user review before any XML mutation) is central to the preview + selective merge UX.

The highest-risk area is Phase 1 (core XML parsing). Three pitfalls cluster here: breaking the mandatory `begin`/`separate`/`end` field triad during XML mutation (causes Word to show raw field codes), missing style-inherited superscript detection (a "FootnoteReference" character style carries `vertAlign` in `styles.xml`, not in the run's own `rPr`), and failing to handle revision-tracking wrappers (`w:ins` / `w:del`). All three must be resolved before grouping or mutation logic is written. Distribution risks (macOS Gatekeeper, Windows SmartScreen) are real but manageable with documented workarounds for early releases.

---

## Key Findings

### Recommended Stack

Python + PySide6 is the only viable choice for this project. The docx field manipulation logic dictates the language: Python's `lxml` library is the only mature, well-documented tool for traversing `w:fldChar` / `w:instrText` OpenXML structures. Rust (Tauri) has no mature docx library with Word field semantics; adding Python as a Tauri sidecar doubles complexity with no user benefit. PySide6 is preferred over PyQt6 for LGPL licensing (avoids GPL distribution complications), and over Tkinter for visual quality on both macOS and Windows.

**Core technologies:**
- **Python 3.12**: Runtime — 3.12 is the stable target; avoid 3.13 until PyInstaller explicitly supports it
- **PySide6 6.7.x**: GUI — official Qt bindings, LGPL, native look on macOS 12+ and Windows 10+
- **lxml 5.x**: XML manipulation — required for `w:fldChar` traversal; python-docx's public API does not expose field structures
- **python-docx 1.1.x**: Document loading — handles ZIP extraction and paragraph iteration; used alongside lxml, not instead of it
- **PyInstaller 6.x**: Packaging — standalone `.app` and `.exe` distribution; use `--onedir` (not `--onefile`) on macOS to avoid Gatekeeper/temp-dir startup lag
- **uv**: Package manager — replaces pip+virtualenv; standard Python tooling in 2025
- **pytest 8.x**: Testing — unit-test all four processor phases in isolation before GUI integration

**Critical version constraints:** Python 3.12 + PySide6 6.7 + PyInstaller 6.x are the tested-compatible combination. PyInstaller 5.x has incomplete PySide6 hooks.

**Distribution strategy:** GitHub Actions with separate `macos-latest` and `windows-latest` runners — PyInstaller explicitly does not support cross-compilation.

### Expected Features

The MVP is tightly scoped. All table-stakes features must ship together because the feature dependency chain is linear: file picker → docx load → REF field detection → merge algorithm → preview → selective merge → save. Any missing link breaks the entire workflow.

**Must have (table stakes — all are P1 for v1):**
- File picker (QFileDialog with .docx filter) — entry point to everything
- REF field detection across all paragraphs — core technical capability
- Merge algorithm: consecutive (`[1-3]`), non-consecutive (`[1,3,5]`), mixed (`[1-3,5,6]`) — the actual value
- Preserve Word REF field structure in output — the key differentiator; without this the tool is no better than VBA macros
- Preserve superscript formatting (`w:vertAlign`) on merged output runs
- Preview panel with paragraph context per detected merge group
- Selective merge (checkbox per group) — users must be able to skip specific merges
- Save to new file (`{original}_merged.docx`) — original never overwritten
- Error handling for invalid/unsupported/password-protected files
- Informational count of plain-text superscripts found but not processed

**Should have (competitive differentiators — P2, add after v1 validation):**
- Drag-and-drop file input
- Remember last used directory
- Configurable output filename pattern
- Batch mode (folder of .docx files)

**Defer (v2+):**
- CLI mode (defer until GUI is validated; low effort once core logic is GUI-separated)
- Plain-text superscript merging (different code path, explicitly out of v1 scope)
- Windows installer (.msi / Inno Setup)
- macOS App Store distribution

**GB/T 7714-2015 compliance rules (baked in, no user configuration):**
- Consecutive 3+ numbers: hyphen range, e.g., `[1-3]`
- Consecutive 2 numbers: comma separated, e.g., `[1,2]` (not `[1-2]`)
- Non-consecutive: comma separated, e.g., `[1,3,5]`
- Separator is ASCII hyphen-minus U+002D, not en-dash U+2013

### Architecture Approach

The architecture is a clean two-layer system: a stateless processing core that knows about XML but not Qt, and a PySide6 GUI that knows about widgets but not lxml. They communicate through plain Python data classes (`FieldInfo`, `MergeGroup`). The two public API functions are `analyze(docx_path) -> (Document, list[MergeGroup])` and `apply_merges(doc, groups, output_path)`. This boundary enables independent pytest-coverage of all XML logic.

The processing core is split into four modules matching the four algorithm phases (extractor, grouper, formatter, mutator), each independently testable. The GUI has three panels (FilePanel, PreviewPanel, ActionPanel) orchestrated by a MainWindow. Test fixtures must be real Word-generated `.docx` files, not hand-crafted XML — Word's namespace declarations and run-splitting behavior cannot be reliably replicated by hand.

**Major components:**
1. **FieldExtractor** (`processor/extractor.py`) — state machine over paragraph runs; produces `FieldInfo` objects with bookmark, display number, runs, and superscript status
2. **FieldGrouper** (`processor/grouper.py`) — forms adjacency groups per paragraph; adjacency is structural (no non-whitespace, non-field runs between them), not just numerical
3. **FieldFormatter** (`processor/formatter.py`) — applies GB/T 7714 range formatting to sorted group numbers
4. **FieldMutator** (`processor/mutator.py`) — replaces result zone of first field, deletes fields 2-N; the most destructive module and the one requiring most thorough round-trip testing
5. **PreviewPanel** (`gui/preview_panel.py`) — renders MergeGroup list with checkboxes; receives only plain data, no lxml objects
6. **DocxLoader** (`processor/loader.py`) — opens docx, exposes document and lxml paragraph elements

### Critical Pitfalls

**Pitfall priority is front-loaded into the XML parsing phase.** Seven of twelve identified pitfalls must be addressed before or during Phase 1.

1. **Breaking the fldChar begin/separate/end triad** — never delete partial field zones; always delete all five runs of a field together. Validate with an unmatched begin/end count scan before saving. Symptoms: Word displays raw `{ REF _Ref123 }` text or "Error! Reference source not found."

2. **Missing style-inherited superscript detection** — `w:vertAlign` may live in `styles.xml` under a character style (e.g., `FootnoteReference`), not in the run's inline `rPr`. Build a style-resolution helper that checks inline `rPr` first, then the referenced character style in `styles.xml`. Test with a real Word cross-reference insertion (not hand-crafted XML).

3. **Structural adjacency grouping error** — two citation groups separated by visible text (e.g., `[1][2] some text [3][4]`) must form separate merge groups. Adjacency is DOM-structural, not just numerical sequence. A global number-sort-then-group approach will produce incorrect merges.

4. **GB/T 7714 separator character** — hard-code U+002D (hyphen-minus), not U+2013 (en-dash). Add a byte-level test asserting the separator is `0x2D`. Smart-quote/autocorrect substitution in any layer can silently introduce the wrong character.

5. **Revision tracking runs (`w:ins`/`w:del`) interleaved with field runs** — direct-child `<w:r>` iteration misses runs wrapped in revision markers. Use descendant scan or explicit descent into `w:ins`/`w:del`. Define a policy: either skip fields with revision-tracked components (report to user) or accept all changes before processing.

6. **macOS Gatekeeper blocking unsigned binaries** — unsigned `.app` bundles trigger a hard block for non-technical users (not just a warning). Join Apple Developer Program, sign with Developer ID Application certificate, notarize with `xcrun notarytool`. For early releases, document the right-click workaround with explicit instructions.

7. **Windows SmartScreen blocking unsigned executables** — EV certificate provides immediate SmartScreen reputation; standard OV certificates require weeks of download history. For MVP, document "More info → Run anyway" workaround explicitly.

---

## Implications for Roadmap

The architecture research explicitly documents the build order: processing core before GUI, extraction before grouping/formatting/mutation, mutator requires round-trip testing, GUI built against stable processor API, packaging last. This maps directly to four implementation phases.

### Phase 1: Core XML Processing Engine

**Rationale:** The XML manipulation logic is the highest-risk component and the foundation of everything else. Building GUI-first would mean discovering algorithm bugs only through manual UI testing. All seven XML-related pitfalls concentrate here. Nothing else is buildable until this is proven correct with pytest.

**Delivers:** A tested Python module (`src/processor/`) with verified behavior against real Word-generated fixtures. `analyze()` returns correct `MergeGroup` objects. `apply_merges()` produces valid docx output that Word can open and update fields on.

**Addresses:** REF field detection, merge algorithm (consecutive + mixed), preserve REF fields in output, preserve superscript formatting

**Avoids:** fldChar triad corruption (Pitfall 1), style-inherited superscript miss (Pitfall 2), revision tracking corruption (Pitfall 4), result zone overwrite error (Pitfall 5), structural adjacency grouping error (Pitfall 7), GB/T 7714 separator error (Pitfall 11), non-consecutive grouping error (Pitfall 12)

**Research flag:** Needs deeper research during planning — the state machine, style resolution, and revision-tracking handling all have edge cases that should be prototyped and tested before committing to the full implementation. Specifically: test style-based superscript detection against a document produced by Word's "Insert > Cross-reference" dialog.

---

### Phase 2: PySide6 GUI

**Rationale:** Once `analyze()` and `apply_merges()` have stable signatures confirmed by tests, the GUI is straightforwardly built against them. The GUI is simpler than the processor; delaying it until the processor API is stable avoids rework.

**Delivers:** A runnable desktop application — FilePanel (file picker), PreviewPanel (merge group checkboxes), ActionPanel (Run Merge / Save As). The GUI imports only from `processor/models.py` and the `processor` public API — never from lxml directly.

**Addresses:** File picker, preview panel with paragraph context, selective merge (checkboxes), save to new file, error handling for invalid files, plain-text superscript count notice

**Uses:** PySide6 6.7.x (QMainWindow, QFileDialog, QCheckBox, QLabel), MergeGroup data class from Phase 1

**Research flag:** Standard patterns — PySide6 widget composition is well-documented. No deep research needed. The main consideration is running processing on a background thread to avoid UI freeze on large documents (use `QThread` or `concurrent.futures`).

---

### Phase 3: Distribution and Packaging

**Rationale:** Packaging issues are easiest to diagnose when application logic is fully working. Attempting to debug XML bugs inside a frozen PyInstaller bundle is significantly harder than debugging them in the dev environment.

**Delivers:** Standalone `.app` (macOS) and `.exe` (Windows) binaries, built via GitHub Actions on native platform runners. Signed and notarized macOS binary (or documented workaround). Committed PyInstaller `.spec` file for reproducible builds.

**Addresses:** "Works without installation" table-stakes feature, macOS Gatekeeper (Pitfall 8), Windows SmartScreen (Pitfall 9), cross-platform build requirement (Pitfall 10)

**Uses:** PyInstaller 6.x with `--onedir` (macOS and Windows), GitHub Actions (`macos-latest` + `windows-latest` runners), `codesign`/`xcrun notarytool` for macOS signing

**Research flag:** Standard patterns for PyInstaller + PySide6 — well-documented. The GitHub Actions multi-platform workflow is boilerplate. The macOS signing/notarization workflow requires an Apple Developer account; set up the credential storage (keychain in CI) during this phase.

---

### Phase Ordering Rationale

- **Processor before GUI** is mandated by the architecture: the GUI consumes the processor's output data model; building them in parallel risks the GUI being built against an API that changes as algorithm edge cases are discovered.
- **Extraction before grouping before mutation** follows data dependency: each phase consumes the previous phase's output. The mutator is the most destructive (modifies live lxml trees); it must be the last processor phase proven correct.
- **Packaging last** follows the principle that PyInstaller frozen-bundle debugging is harder than source debugging. All three functional phases should have passing tests before attempting packaging.
- **Style resolution and revision-tracking** are the two most non-obvious XML challenges; researching them at the start of Phase 1 (before implementation) prevents costly late-phase discoveries.

### Research Flags

**Needs `/gsd:research-phase` during planning:**
- **Phase 1** — style-based superscript resolution via `styles.xml`, revision-tracking (`w:ins`/`w:del`) field handling, and round-trip save/reload validation patterns are non-trivial and have limited tutorial coverage. Worth prototyping with a real Word document before committing to the full implementation design.

**Standard patterns (skip deep research):**
- **Phase 2** — PySide6 widget composition and `QThread` background processing are thoroughly documented. Standard patterns apply.
- **Phase 3** — PyInstaller + PySide6 packaging and GitHub Actions multi-platform CI are well-documented. macOS signing/notarization is procedural (Apple documentation covers it fully).

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | Core decision (Python + PySide6 + lxml) is solid. Package versions (PySide6 6.7.x, PyInstaller 6.x) could not be verified against live PyPI during research — verify with `pip index versions` before starting |
| Features | HIGH | GB/T 7714-2015 standard is stable and well-documented. Feature scope is derived from PROJECT.md constraints and the standard's explicit formatting rules |
| Architecture | HIGH | OpenXML spec (ISO/IEC 29500-1) is the authoritative source; component boundaries and algorithm phases are derived from the spec directly. Python/lxml integration patterns are well-established community practice |
| Pitfalls | HIGH | Critical pitfalls (fldChar triad, style inheritance, adjacency grouping, separator character) are grounded in the OpenXML spec and GB/T 7714 standard. Distribution pitfalls are well-documented platform behaviors |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **Package version verification**: WebFetch and Brave Search were unavailable during research. Before starting implementation, run `pip index versions PySide6`, `pip index versions python-docx`, `pip index versions pyinstaller` to confirm the recommended versions are current. Adjust pyproject.toml if newer versions have been released.

- **Style-based superscript behavior in real Word documents**: The claim that Word's "Insert > Cross-reference" uses `w:rStyle w:val="FootnoteReference"` rather than inline `w:vertAlign` is based on training data, not a verified real-document inspection. Create a test document in Word on both macOS and Windows to confirm this before finalizing the FieldExtractor implementation.

- **Two-citation range convention** (`[1][2]` → `[1,2]` vs `[1-2]`): ARCHITECTURE.md and PITFALLS.md differ slightly on the convention for exactly two consecutive citations. ARCHITECTURE.md uses `[1,2]` (comma, not range) while PITFALLS.md notes some institutions require a minimum run of 3 before using hyphen notation. The default should be `[1,2]` (comma), but this should be confirmed against the target journal's GB/T 7714 implementation guidelines before shipping.

- **macOS notarization cost**: Apple Developer Program membership ($99/year) is a prerequisite for signing and notarizing the macOS binary. If budget is not available at distribution time, document the right-click workaround prominently and set user expectations. This is a distribution decision, not a code decision.

---

## Sources

### Primary (HIGH confidence)
- ISO/IEC 29500-1 §17.16.18 — Complex Field Characters (`w:fldChar`, `w:instrText`, field triad structure)
- ISO/IEC 29500-1 §17.3.2.41 — `w:vertAlign` (superscript/subscript run property)
- Microsoft OpenXML SDK documentation (updated 2024-01-12) — `FieldChar`, `VerticalTextAlignment`
- MS-DOCX specification v22.1 (2025-11-13) — Word Extensions to Office Open XML
- GB/T 7714-2015 《信息与文献 参考文献著录规则》 — sequential reference numbering rules (hyphen for consecutive, comma for non-consecutive)
- Qt Company PySide6 licensing documentation — LGPL license terms for commercial distribution

### Secondary (MEDIUM confidence)
- Python/lxml/python-docx integration patterns — well-established community practice, training data
- PyInstaller 6.x + PySide6 6.7.x compatibility — based on PyInstaller release timeline patterns
- Python 3.12 + PySide6 compatibility — based on release timeline patterns; verify before implementation
- PyInstaller macOS/Windows distribution patterns — training data
- NoteExpress feature set — Windows-only academic reference manager widely used in Chinese universities

### Tertiary (LOW confidence)
- VBA macro citation-merging behavior on Chinese academic forums — could not verify via web search; assumed to operate on display text, not field structure
- Specific PyPI package versions (PySide6 6.7.x, python-docx 1.1.x, PyInstaller 6.x) — could not verify against live PyPI; must be validated before implementation begins

---
*Research completed: 2026-03-18*
*Ready for roadmap: yes*

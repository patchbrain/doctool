# Feature Research

**Domain:** Academic docx processing tool — Word cross-reference superscript merging
**Researched:** 2026-03-18
**Confidence:** HIGH (domain knowledge of GB/T 7714 standard + OpenXML field semantics is well-established; competitor tool analysis based on training data, flagged where uncertain)

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete or untrustworthy.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| File picker (GUI open dialog) | Users expect to click "open file" not type paths | LOW | PySide6 `QFileDialog.getOpenFileName` with `.docx` filter. No drag-and-drop required, but standard file open dialog is non-negotiable. |
| Detect consecutive superscripts and merge with hyphen | Core function: [1][2][3] → [1-3] | HIGH | Must traverse Word XML `w:fldChar` / `w:instrText` runs. Requires correctly identifying field boundaries and sequential numeric values. |
| Detect non-consecutive superscripts and join with comma | Core function: [1][3][5] → [1,3,5] | MEDIUM | Same traversal as consecutive detection; different output format. Both are required for GB/T 7714 compliance. |
| Handle mixed consecutive/non-consecutive correctly | Core function: [1][2][3][5][6] → [1-3,5,6] | MEDIUM | Runs-of-consecutive algorithm. Edge cases include single citations ([1] → [1]) and already-merged groups. |
| Preserve Word cross-reference (REF) fields | Users need to update field values later in Word without re-doing citations | HIGH | Critical constraint. After merge, the REF fields must remain as `w:fldChar` structures. Converting to plain text would silently break the "Update Field" feature in Word. This is what separates this tool from naive find-replace approaches. |
| Preserve superscript formatting | Output must look like the input (superscript style intact) | LOW | The `<w:vertAlign w:val="superscript"/>` run property must be retained on the merged output run. Easy to get right if done correctly, easy to drop by accident. |
| Preview merged citations before saving | Non-technical users need to verify before overwriting work | MEDIUM | Show a list of detected merge operations: location (paragraph snippet) + before/after strings. Must be confirmable before writing. |
| Save as new file (not overwrite in place) | Preserve original; give user a safe recovery path | LOW | Output filename convention: `{original_name}_merged.docx`. Default save location: same directory as input. |
| Error message when file cannot be processed | Users will try non-docx files, password-protected files, corrupted files | LOW | Catch common exceptions (not a valid ZIP, missing word/document.xml) and show a plain-language message. Never crash silently. |
| Works without installation | Users are non-technical; "double-click to run" expectation | MEDIUM | PyInstaller standalone binary. No Python install required. This is a distribution concern, not a feature, but its absence blocks all other features from being used. |

### Differentiators (Competitive Advantage)

Features that set the product apart from naive alternatives (VBA macros, manual editing).

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Operates on Word REF fields, not plain text | Preserves document's live reference structure; most competing approaches convert to plain text | HIGH | This is the core technical differentiator. Users who need to update numbering after merging will lose that ability with plain-text tools. The field-preserving approach is unique among simple tools. |
| GB/T 7714-2015 compliant output format | Targets Chinese academic publishing standard explicitly; no configuration needed | LOW | Format rules are baked in: consecutive → hyphen (`-`), non-consecutive → comma (`,`). No settings dial. This simplicity is the differentiator for the target audience. |
| Merge-group preview with paragraph context | Lets users sanity-check before committing; shows which text surrounding the citation group, not just numbers | MEDIUM | Shows e.g. `段落片段: "...研究表明[1][2][3]中..." → "[1-3]"`. Context makes it easy to identify false positives or multi-citation groups the user wants to leave alone. |
| Selective merge (allow user to deselect specific groups) | Users sometimes intentionally separate citations for emphasis; forcing all merges would be wrong | MEDIUM | Checkbox list in preview. Each detected merge group is independently selectable. Unchecked groups are left unchanged. |
| Handles documents with mixed field and plain-text superscripts gracefully | Real-world documents often have both; tool should not corrupt the plain-text ones | MEDIUM | Detect and skip non-REF superscripts. Report how many plain-text superscripts were found but not processed, so user knows they exist. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem like good ideas but create disproportionate complexity or scope creep for v1.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Merge plain-text superscripts (non-REF fields) | Some users have documents with manually typed [1][2] as plain text | Different code path; no field structure to preserve; risk of corrupting text near citations; scope doubles. PROJECT.md explicitly excludes this. | Explicitly show user a count of plain-text superscripts found but skipped. Educate that this tool handles Word cross-reference fields only. |
| Undo / undo history | Users want to reverse a merge after saving | Requires maintaining operation log or reverting to backup; adds significant state management complexity | Always save to a NEW file (`_merged.docx`). Original is never touched. This is the undo. |
| Batch processing (multiple files at once) | Power users want to process a folder of papers | Multiplies error-handling surface area; error in one file affects perception of all. No evidence target users have this workflow. | v1: one file at a time. Add batch mode in v1.x if users request it. |
| Automatic re-merge after Word field update | User updates citation numbers in Word, wants tool to auto-detect and re-merge | Would require file watching, background process, Word COM automation — completely different architecture | v1 is a one-shot processor. Run it once, on the final draft. |
| Reference list formatting (bibliography style) | Users ask "can you also format my reference list per GB/T 7714?" | Different domain entirely (bibliographic metadata formatting vs in-text citation numbering). Scope expands 5x. Zotero/NoteExpress already do this well. | Out of scope. Recommend Zotero or NoteExpress for bibliography formatting. |
| Support for .doc (Word 97-2003 format) | Some older documents are in .doc format | `.doc` is a completely different binary format (BIFF/CFB). python-docx and lxml do not support it. Would require LibreOffice as conversion dependency, breaking the "no install" requirement. | Tell users to open in Word and save as .docx first. One-time step. |
| PDF output or PDF citation fixing | Users also have PDF versions of papers | PDF citation numbering is baked into rendered text; no structural fields exist to preserve. Completely different toolchain (pdfminer, PDFium). | Out of scope for this tool. Different product entirely. |
| Word add-in / COM automation approach | Some users want it to work "inside Word" | Word add-in requires VSTO (Windows-only, .NET), Office Add-in (JavaScript, complex deployment, Office 365 dependency), or VBA (scriptable but fragile). All break the "cross-platform standalone binary" requirement. | Standalone GUI tool is simpler to distribute and use than an add-in. |
| Cloud sync / document history | Users want access from multiple devices | Adds server infrastructure, auth, privacy concerns. Overkill for a local document processing utility. | Files live on user's machine. No cloud component needed for this use case. |

## Feature Dependencies

```
[File picker]
    └──requires──> [docx load and parse]
                       └──requires──> [REF field detection]
                                          ├──requires──> [Merge algorithm (consecutive + mixed)]
                                          │                  └──feeds──> [Preview list]
                                          │                                  └──requires──> [Selective merge UI (checkboxes)]
                                          │                                                     └──feeds──> [Save merged docx]
                                          └──provides──> [Plain-text superscript count (informational)]

[Error handling] ──wraps──> [File picker], [docx load], [Save merged docx]

[Preserve REF fields] ──constraint on──> [Merge algorithm]
[Preserve superscript formatting] ──constraint on──> [Merge algorithm]
```

### Dependency Notes

- **File picker requires docx load and parse:** The picker is the entry point; loading must succeed before anything else can proceed. Show error immediately if load fails.
- **REF field detection requires merge algorithm:** Detection identifies candidate groups; the algorithm determines how each group resolves (consecutive vs. non-consecutive). They are separate concerns but the algorithm consumes detection output.
- **Selective merge UI requires preview list:** The checkboxes live inside the preview. Preview must be rendered before user can deselect anything.
- **Preserve REF fields is a constraint on merge algorithm:** The algorithm must emit valid `w:fldChar` structures, not plain text runs. This shapes the entire XML manipulation approach.
- **Plain-text superscript count is informational only:** Detection should identify these but NOT process them. The count is shown in the preview as a notice.

## MVP Definition

### Launch With (v1)

Minimum viable product — what's needed to validate the concept.

- [ ] File picker (GUI open dialog, .docx filter) — entry point to all functionality
- [ ] REF field detection across all paragraphs — core technical capability
- [ ] Merge algorithm: consecutive ([1-3]), non-consecutive ([1,3,5]), mixed ([1-3,5,6]) — the actual value
- [ ] Preserve Word REF field structure in output — the key differentiator over naive tools
- [ ] Preserve superscript formatting in output — correctness requirement
- [ ] Preview panel showing detected merge groups with paragraph context — trust and control
- [ ] Selective merge (checkbox per group) — user must be able to skip specific merges
- [ ] Save to new file (`{original}_merged.docx`) — safe default, original untouched
- [ ] Error handling for invalid/unsupported files — prevents crash confusion for non-technical users
- [ ] Informational count of plain-text superscripts found but not processed — sets correct expectations

### Add After Validation (v1.x)

Features to add once core is working and users have confirmed the workflow.

- [ ] Drag-and-drop file input — reduce friction for users who drag files habitually; trigger: users report file picker as cumbersome
- [ ] Remember last used directory — minor UX improvement; trigger: user feedback
- [ ] Configurable output filename pattern — trigger: users want to choose output location or name
- [ ] Batch mode (folder of docx files) — trigger: users with large thesis revision workflows report needing this

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] Plain-text superscript merging — different code path, explicitly out of scope for v1; defer until there is evidence users need it and are willing to accept the caveats
- [ ] CLI mode — PROJECT.md already defers this; add after GUI is validated; low effort once core logic is separated from GUI
- [ ] Windows installer (.msi / Inno Setup) — reduces SmartScreen friction for corporate users; not needed for initial academic user base
- [ ] macOS App Store distribution — requires sandboxing changes and Apple review; defer until user base justifies it

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| REF field detection | HIGH | HIGH | P1 |
| Merge algorithm (consecutive + mixed) | HIGH | MEDIUM | P1 |
| Preserve REF fields in output | HIGH | HIGH | P1 |
| Preserve superscript formatting | HIGH | LOW | P1 |
| File picker GUI | HIGH | LOW | P1 |
| Save to new file | HIGH | LOW | P1 |
| Preview panel with context | HIGH | MEDIUM | P1 |
| Selective merge (checkboxes) | MEDIUM | MEDIUM | P1 |
| Error handling for bad files | MEDIUM | LOW | P1 |
| Plain-text superscript notice | LOW | LOW | P1 |
| Drag-and-drop | LOW | LOW | P2 |
| Remember last directory | LOW | LOW | P2 |
| Configurable output filename | LOW | LOW | P2 |
| Batch mode | MEDIUM | MEDIUM | P2 |
| CLI mode | LOW | LOW | P3 |
| Plain-text superscript merging | MEDIUM | HIGH | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

## Competitor Feature Analysis

Tools that solve adjacent problems and inform what users will compare against:

| Feature | Zotero/Word Plugin | NoteExpress (国内) | Manual VBA macro | Our Approach |
|---------|-------------------|-------------------|-----------------|--------------|
| Citation insertion in Word | Yes (core feature) | Yes (core feature) | No | No — out of scope |
| Bibliography formatting (GB/T 7714) | Yes (via CSL style) | Yes (built-in) | Partial | No — out of scope |
| Merge consecutive citation superscripts | No | No | Partial (text-only, fragile) | Yes — field-preserving |
| Preserve Word REF fields after merge | N/A | N/A | No (converts to text) | Yes — key differentiator |
| Cross-platform (macOS + Windows) | Yes | Windows-only | Windows-only (COM) | Yes |
| No-install standalone binary | No (requires Zotero app) | No (requires NoteExpress app) | No (requires Word) | Yes |
| Preview before applying changes | N/A | N/A | No | Yes |
| Non-technical user friendly | Medium (complex UI) | Medium | No | Yes (single-purpose GUI) |

**Gap in market:** No existing tool merges Word REF field superscripts while preserving the field structure. The VBA macro approach exists in various forms (Chinese academic forums share such macros) but all convert to plain text, breaking field updateability. This tool fills that gap.

**Note on VBA macros (LOW confidence):** Chinese academic forums (e.g., Zhihu, CSDN, academia-focused WeChat accounts) commonly share VBA scripts that perform citation merging. These all operate on display text, not field structure. Confidence is LOW that none preserve fields — this could not be verified via web search in this session. The field-preserving approach remains a meaningful differentiator even if a field-preserving VBA macro exists somewhere, because this tool requires no VBA knowledge to use.

## GB/T 7714-2015 Compliance Notes

GB/T 7714-2015 (信息与文献 参考文献著录规则) specifies in-text citation formatting as follows (HIGH confidence — this is a stable Chinese national standard):

- **Consecutive citations:** Use an en-dash or hyphen between first and last number, enclosed in brackets: `[1-3]` for references 1, 2, and 3.
- **Non-consecutive citations:** Separate with comma: `[1,3,5]` for references 1, 3, and 5.
- **Mixed:** `[1-3,5,6]` for references 1, 2, 3, 5, and 6.
- **Superscript positioning:** The merged citation group remains a superscript, placed after the cited text, before punctuation.
- **Square brackets:** Required delimiters. The tool must use `[` and `]`, not `(` `)` or other forms.
- **No spaces:** `[1-3]` not `[1 - 3]` or `[1, 3]` (space after comma is not standard).

Implementation note: The merged display text must be `[1-3]` (hyphen, no spaces). The tool should use a plain hyphen-minus (`-`, U+002D) not an en-dash (`–`, U+2013) for the range separator, as this is the conventional practice in Chinese academic publishing per this standard.

## Sources

- PROJECT.md (project requirements, constraints, target users) — direct reading
- GB/T 7714-2015 standard format rules — HIGH confidence (stable, well-documented national standard)
- NoteExpress feature set — MEDIUM confidence (training data, Windows-only academic reference manager widely used in Chinese universities)
- Zotero word processor plugin capabilities — HIGH confidence (well-documented open source project)
- VBA macro citation merging approaches on Chinese academic forums — LOW confidence (could not verify via web search; based on training data knowledge of common workarounds)
- Word OpenXML REF field structure (ECMA-376 standard) — HIGH confidence (stable specification)
- WebFetch unavailable during this research session (503 errors); Brave Search not configured (no API key)

---
*Feature research for: Academic docx processing — Word cross-reference superscript merging per GB/T 7714*
*Researched: 2026-03-18*

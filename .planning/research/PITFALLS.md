# Pitfalls Research

**Domain:** Word docx cross-reference field manipulation (GB/T 7714 superscript merging)
**Researched:** 2026-03-18
**Confidence:** HIGH (OpenXML spec verified via official Microsoft docs) / MEDIUM (distribution, GB/T 7714 edge cases from domain expertise)

---

## Critical Pitfalls

### Pitfall 1: Breaking the fldChar Begin/Separate/End Triad

**What goes wrong:**
A complex Word field is represented across *multiple runs* using three mandatory field characters: `fldCharType="begin"`, `fldCharType="separate"`, and `fldCharType="end"`. When code deletes or reorders runs (e.g., to merge adjacent superscripts), it accidentally orphans one of these markers. An unclosed field — a `begin` with no `end` — causes Word to render the field code as literal text and discard the field entirely. The spec is explicit: "if a complex field is not closed before the end of a document story, then no field shall be generated and each individual run shall be processed as if the field characters did not exist."

**Why it happens:**
Developers think in terms of visible text content and treat the bracket text `[1]` as the unit to merge. But the visible bracket is inside the *field result* zone (between `separate` and `end`), while the field identity lives in the `begin`/`instrText`/`separate` runs. Deleting "the superscript" without understanding this three-part structure silently corrupts the field.

**How to avoid:**
- Treat each field as an indivisible unit: `{begin_run(s)} + {instrText_run(s)} + {separate_run} + {result_run(s)} + {end_run}`.
- When merging N adjacent REF fields into one merged representation, the correct operation is: keep field 1 intact, replace its result content, then delete fields 2 through N in their entirety (all five zones of each). Never delete partial field zones.
- Validate the resulting XML before saving: scan for unmatched `begin`/`end` counts.

**Warning signs:**
- After processing, Word opens the file and shows raw field codes like `{ REF _Ref123456 }` as visible text instead of numbers.
- Word shows "Error! Reference source not found" on previously valid references.
- The document XML has a `fldChar w:fldCharType="begin"` without a corresponding `end` later in the same paragraph.

**Phase to address:** Phase 1 (Core XML parsing) — must establish field unit abstraction before any mutation logic is written.

---

### Pitfall 2: Superscript Detected Only via w:vertAlign, Missing Style-Inherited Superscript

**What goes wrong:**
Code looks for `<w:vertAlign w:val="superscript"/>` directly in `<w:rPr>` of the result runs. This catches direct-formatting superscripts. It misses superscripts applied via a *character style* (e.g., a "Footnote Reference" or custom citation style) where `vertAlign` lives in the style definition, not in the run's inline `rPr`. The tool silently skips runs that look like `[1]` in the document but have no `vertAlign` in their own `rPr`.

**Why it happens:**
Style inheritance in Word XML is non-obvious. `<w:rStyle w:val="FootnoteReference"/>` in a run's `rPr` delegates formatting to the style definition in `styles.xml`. Developers only inspect the run-level properties, not the style definition.

**How to avoid:**
- When checking if a run is superscript, resolve the full effective formatting: (1) check inline `rPr` for `vertAlign`; (2) if a `w:rStyle` is referenced, look up that style in `styles.xml` and check its `rPr`; (3) check paragraph style's `rPr` via `w:pStyle` as a fallback.
- Build a style-resolution helper at the start of the project. Do not inline the superscript check as a simple XPath query.
- Create a test fixture with a document using both direct-formatting and style-based superscripts.

**Warning signs:**
- The preview shows fewer citation groups than expected.
- Test with a document where `[1]` was inserted using Word's Insert > Cross-reference dialog: Word typically applies `w:rStyle w:val="FootnoteReference"` rather than inline `vertAlign`.
- Round-trip test: insert citations in Word, run the tool, verify all were detected.

**Phase to address:** Phase 1 (Core XML parsing) — must be resolved before the detection algorithm is written.

---

### Pitfall 3: Field Runs Spanning Multiple Paragraphs (Cross-Paragraph Fields)

**What goes wrong:**
In normal cases, a REF field fits inside one paragraph. But Word allows fields to span paragraph breaks in certain edge cases (e.g., the user manually split a paragraph mid-field via Ctrl+Enter, or the document was auto-generated). Code that iterates over `<w:p>` elements and processes runs paragraph-by-paragraph will fail to reconstruct complete fields that span paragraphs, resulting in silent data corruption.

**Why it happens:**
Most tutorial code and examples show single-paragraph fields. Developers write paragraph-scoped iteration and never test multi-paragraph fields.

**How to avoid:**
- Parse fields at the document body level (not paragraph level): walk all runs across all paragraphs, building field state machine (OUTSIDE → IN_FIELD_CODE → IN_FIELD_RESULT → OUTSIDE).
- If an open field is detected at the end of a paragraph, carry the field state into the next paragraph.
- In practice, cross-reference superscripts in academic papers almost never span paragraphs — but detecting this case and gracefully skipping (not corrupting) it is still required.

**Warning signs:**
- Processing a malformed or edge-case document causes an exception or infinite loop.
- `begin` count does not match `end` count when scanning a paragraph in isolation.

**Phase to address:** Phase 1 (Core XML parsing).

---

### Pitfall 4: Revision Tracking Runs (w:ins / w:del) Interleaved with Field Runs

**What goes wrong:**
Documents with tracked changes wrap runs in `<w:ins>` or `<w:del>` elements. A field begin run might be inside `<w:ins>`, while the separate/end runs are not. Code that iterates only over `<w:r>` direct children of `<w:p>` will miss these wrapped runs, seeing an incomplete field structure and either crashing or corrupting data.

**Why it happens:**
Standard code examples treat a paragraph's child elements as a flat list of `<w:r>` and `<w:p>` elements. The presence of `<w:ins>`/`<w:del>` wrappers is not obvious until encountered in a real user document.

**How to avoid:**
- When scanning for `<w:fldChar>` and `<w:instrText>`, use a recursive or descendant scan rather than direct child iteration — or explicitly descend into `<w:ins>` and `<w:del>` wrappers.
- Decide on a policy for documents with unaccepted tracked changes: either (a) accept all changes first (by stripping `w:del` and unwrapping `w:ins`), or (b) skip fields that have revision-tracked components and report them to the user.
- Document this policy clearly in user-facing error messages.

**Warning signs:**
- Document opens fine in Word but the tool reports "no citations found" or finds fewer than expected.
- The document was collaboratively edited with Track Changes enabled.

**Phase to address:** Phase 1 (Core XML parsing) + Phase 2 (detection algorithm).

---

### Pitfall 5: Overwriting Field Result Content Instead of Replacing the Entire Result Zone

**What goes wrong:**
The merged result (e.g., `[1-3]`) needs to be written into the field result zone — between `fldCharType="separate"` and `fldCharType="end"`. If code replaces text inside existing result runs, it may leave behind stale runs with incorrect formatting or stale text nodes. Worse, if the original field result was split across multiple runs with different `rPr` (a common Word behavior), partially replacing runs leaves an inconsistent XML structure.

**Why it happens:**
Developers find the first result run and change its text content. They do not delete the other result runs.

**How to avoid:**
- Replace the entire result zone: delete all runs between `separate` and `end`, then insert exactly one new run with the correct text and the correct `rPr` (copied from the original result runs' formatting).
- Preserve `rPr` attributes from the first original result run so the merged result inherits the same font, size, superscript, and style.

**Warning signs:**
- The merged output shows `[1-3]` but with part of the text in a different font or size.
- Stale text like `][2][3` appears after the merged bracket when opened in Word.

**Phase to address:** Phase 2 (merge/write logic).

---

### Pitfall 6: Losing the w:rsidR and Revision Session Attributes During Merge

**What goes wrong:**
Word tracks document sessions with `w:rsidR`, `w:rsidRPr`, and `w:rsidDel` attributes on runs and paragraphs. These are used for revision highlighting and author tracking. Code that creates new runs without these attributes is technically valid but may cause unexpected behavior in document comparison tools or when collaborators use Track Changes. More critically, some automated pipelines validate documents and flag missing `rsid` attributes.

**Why it happens:**
These attributes are undocumented in most tutorials. They look like internal metadata and are easy to discard.

**How to avoid:**
- When creating the merged result run, copy `rsidR` from the first field's result run rather than omitting it entirely.
- Alternatively, generate a new valid `rsid` value (8-character hex string) rather than leaving the attribute blank.
- This is not a hard correctness requirement, but prevents issues in collaborative workflows.

**Warning signs:**
- Collaborators report unexpected "new text" highlights appearing when they open the processed document.
- Document comparison tools flag every processed citation.

**Phase to address:** Phase 2 (merge/write logic) — acceptable to defer to a later polish phase.

---

### Pitfall 7: Treating Adjacent Superscripts as Consecutive When Non-Superscript Content Separates Them

**What goes wrong:**
The merge algorithm needs to detect groups of consecutive REF-field superscripts. If two citation groups are separated by normal text (e.g., `[1][2] some text [3][4]`), they form two separate groups. A naive algorithm that scans all REF fields in the document and groups them by sequential numbering would merge `[1][2][3][4]` into `[1-4]`, incorrectly crossing the intervening text.

**Why it happens:**
The grouping logic processes all fields document-wide rather than checking whether adjacent fields in the *DOM* (with no non-whitespace text between them) form a contiguous sequence.

**How to avoid:**
- Adjacency must be determined structurally (no non-whitespace, non-superscript-field runs between them) AND numerically (values are consecutive integers).
- Structural adjacency check: between field A's `end` run and field B's `begin` run, there must be no runs containing visible non-superscript text.
- Allow intervening punctuation characters (comma, space) only if those are part of the existing separator pattern that the tool is replacing.

**Warning signs:**
- The preview shows a range `[1-4]` but the user expected `[1-2]` and `[3-4]` as separate groups.
- Citations in different sentences are being merged.

**Phase to address:** Phase 2 (merge algorithm).

---

### Pitfall 8: macOS Gatekeeper Blocking Unsigned Binaries

**What goes wrong:**
macOS Gatekeeper quarantines binaries downloaded from the internet that are not code-signed and notarized by Apple. Users double-click the tool and see "cannot be opened because the developer cannot be verified" or a similar Gatekeeper dialog. Non-technical academic users (the target audience) cannot work around this and will abandon the tool.

**Why it happens:**
Developers test on their own machine where the binary is not quarantined. Distribution without Apple Developer Program membership ($99/year) or without running the notarization workflow means all macOS users hit Gatekeeper.

**How to avoid:**
- Join the Apple Developer Program and obtain a Developer ID Application certificate.
- After building the binary, sign it with `codesign --deep --sign "Developer ID Application: ..."` and notarize with `xcrun notarytool submit`.
- Alternatively, distribute as a `.dmg` that is both signed and notarized.
- Document workaround instructions (right-click > Open) for users who cannot notarize, but treat this as a last resort.

**Warning signs:**
- First test download on a clean macOS machine triggers Gatekeeper immediately.
- `spctl --assess --type execute ./your-binary` returns "rejected".

**Phase to address:** Phase 3 (distribution/packaging).

---

### Pitfall 9: Windows SmartScreen and Unsigned Executable Warnings

**What goes wrong:**
Windows SmartScreen blocks unsigned executables downloaded from the internet with "Windows protected your PC" dialogs. Like Gatekeeper, this is a hard blocker for non-technical users. Even with a code signature, SmartScreen reputation is reputation-based: newly issued certificates trigger warnings until the binary has accumulated download history.

**Why it happens:**
Code signing certificates for Windows (EV certificates for instant SmartScreen reputation) are expensive ($200-400/year). Developers skip this for early releases.

**How to avoid:**
- Use an EV (Extended Validation) code signing certificate for immediate SmartScreen reputation. Standard OV certificates require weeks of download history.
- For MVP/early releases, document the "More info > Run anyway" workaround clearly and accept this as a known friction point.
- Consider distributing via a package manager (winget, Scoop) that reduces SmartScreen friction.

**Warning signs:**
- First test run on a fresh Windows 11 machine triggers SmartScreen immediately.
- Download via browser (not a package manager) consistently triggers the block.

**Phase to address:** Phase 3 (distribution/packaging).

---

### Pitfall 10: Cross-Compilation for Windows/macOS Not Equivalent to Native Build

**What goes wrong:**
Rust can cross-compile, but Tauri applications require native WebView components (WebView2 on Windows, WKWebView on macOS). Cross-compiling a Tauri app from macOS to Windows (or vice versa) is not officially supported and produces non-functional or missing-GUI binaries. Teams assume one build machine can produce both artifacts.

**Why it happens:**
Rust's cross-compilation is well-publicized. Teams extend this to Tauri apps without checking Tauri's specific requirements.

**How to avoid:**
- Use separate CI/CD runners for each platform: a macOS runner for the `.dmg`/macOS binary, and a Windows runner for the `.exe`/`.msi`.
- GitHub Actions provides both `macos-latest` and `windows-latest` runner types.
- Use `tauri-action` from tauri-apps/tauri-action GitHub Action for automated multi-platform builds.

**Warning signs:**
- `cargo tauri build --target x86_64-pc-windows-msvc` run on macOS produces an error or a binary that crashes on launch.
- The WebView2 runtime is missing from the Windows binary.

**Phase to address:** Phase 3 (distribution/packaging) — set up CI/CD from day one, not after initial development.

---

### Pitfall 11: GB/T 7714 Compliance — Range Separator vs. En-Dash vs. Hyphen

**What goes wrong:**
GB/T 7714-2015 specifies a hyphen-minus (`-`, U+002D) as the separator between consecutive citation numbers in a range (e.g., `[1-3]`). Some implementations use an en-dash (`–`, U+2013) or em-dash (`—`, U+2014) instead, which looks similar visually but is non-compliant and will fail journal submission validation scripts.

**Why it happens:**
Common Chinese text editing habits and some word processors auto-correct `-` to `–` (en-dash) in certain contexts. Developers copy this convention without checking the standard.

**How to avoid:**
- Hard-code the range separator as U+002D (ASCII hyphen-minus) in the merge result string.
- Disable any auto-correct or smart-punctuation substitution in the text generation layer.
- Add a test that verifies the output byte value is `0x2D` (45 decimal) not `0x2013`.

**Warning signs:**
- Visual inspection of the output looks correct but journal submission systems or `diff` comparison tools flag the separator character.
- `[1–3]` renders identically to `[1-3]` on screen but contains U+2013.

**Phase to address:** Phase 2 (merge algorithm) — specify the exact Unicode code point in the formatting constants.

---

### Pitfall 12: GB/T 7714 Compliance — Ignoring Non-Consecutive Grouping Rules

**What goes wrong:**
GB/T 7714 requires: consecutive references use a range with hyphen (e.g., `[1-3]`); non-consecutive references use comma-separated (e.g., `[1,3,5]`); mixed cases use both (e.g., `[1-3,5,7-9]`). A common mistake is using only range notation for all cases, collapsing `[1][3]` to `[1-3]` when it should be `[1,3]`.

**Why it happens:**
Developers implement the range case first (it's more visually striking) and incorrectly generalize it to non-consecutive sequences.

**How to avoid:**
- Implement the full grouping algorithm before any output: sort the citation numbers, group them into maximal consecutive runs, then format each group as a range or single number, and join groups with commas.
- Unit-test boundary cases: `[1][2]` → `[1,2]` (only two, use range: `[1-2]`), `[1][3]` → `[1,3]`, `[1][2][3][5]` → `[1-3,5]`.
- Note: some institutions require a minimum run length of 3 before using range notation (i.e., `[1][2]` → `[1,2]` not `[1-2]`). Verify target journal requirements.

**Warning signs:**
- Unit tests pass for `[1][2][3]` but `[1][3]` produces `[1-3]` instead of `[1,3]`.
- The algorithm sorts references but does not run the consecutive-grouping pass.

**Phase to address:** Phase 2 (merge algorithm) — tested thoroughly with unit tests before integration.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Parse document.xml as raw string with regex | Fast to prototype | Breaks on any XML variation, fails with namespaces, cannot handle attribute order | Never — use a proper XML parser |
| Copy-paste document.xml to new ZIP without re-validating parts | Avoids re-packaging complexity | Can produce corrupt docx if content types or relationships are stale | Never for production |
| Only check direct rPr for superscript, skip style inheritance | Simpler detection code | Misses style-based superscripts (common in academic templates) | Only in earliest spike/prototype |
| Skip tracking test for revision-tracked documents | Reduces edge case coverage | Silent corruption on a common real-world document type | MVP only, with user warning |
| Hardcode separator as "-" without testing Unicode | One line of code | Wrong character in output if any layer does smart-substitution | MVP is fine if character is verified |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| ZIP (docx unpacking) | Modifying `document.xml` bytes directly without updating the ZIP's stored size/CRC | Use a ZIP library that handles updating entries in-place (e.g., `zip` crate in Rust, `zipfile` in Python) |
| Word XML namespaces | Querying with `w:fldChar` without declaring the `w:` namespace prefix | Register the `http://schemas.openxmlformats.org/wordprocessingml/2006/main` namespace before any XPath or query |
| docx relationships | Opening `document.xml` in isolation, ignoring `_rels/document.xml.rels` | Understand the package structure; for this tool, `document.xml` is sufficient, but know the full model |
| macOS file dialog | Using a native dialog that blocks the Rust/WebView thread | Use Tauri's `dialog::open()` API which handles the platform-specific async correctly |
| Windows file paths | Assuming `/`-delimited paths everywhere | Use platform-agnostic path handling; Tauri handles this, but custom Rust code must use `std::path::Path` |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading entire docx into memory multiple times (unzip, parse, serialize, re-zip) | High memory usage on large documents (500+ page theses) | Single parse-modify-serialize pass; avoid keeping multiple full copies of the DOM | At ~50MB+ docx files |
| Walking the entire DOM for every citation found (O(n*m)) | Slow processing on documents with 200+ citations | Single forward pass over the document, building citation index once | At 100+ citations |
| Reading styles.xml for each run's style lookup | Repeated file reads or DOM queries | Cache the parsed styles map at startup, before document scan | At 50+ styled runs |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Writing output file to same path as input before backup | On crash mid-write, user loses original document | Always write to a new temporary file, then rename on success (atomic write) |
| Not validating that the input file is actually a docx ZIP | Crash or arbitrary file read if user drops a .exe or .zip with wrong structure | Validate: (1) file extension, (2) ZIP magic bytes, (3) presence of `[Content_Types].xml` |
| Logging document content (citation text) to disk | User's unpublished research content leaked in log files | Log structural information only (field counts, element types), never field result text |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Processing in-place, overwriting the original file | User loses original if they dislike the output; cannot undo | Always produce `filename_merged.docx` as output; never overwrite the original |
| No preview before commit | Users discover unwanted merges only after saving | Show a preview list of "Groups found: [1][2][3] → [1-3] at page X, line Y" before writing |
| Silent success with no count | User cannot tell if 0 or 200 groups were merged | Report summary: "Merged 47 citation groups. Processed file saved as ..." |
| Blocking the UI during processing | On large documents, GUI freezes for 3-10 seconds | Run processing on a background thread; show a progress indicator |
| Ambiguous error messages | Non-technical users cannot act on "XML parse error at line 4521" | Map technical errors to user-friendly messages: "This file may be corrupted or is not a standard Word document." |

---

## "Looks Done But Isn't" Checklist

- [ ] **Field detection:** Verify detection works on documents where superscript is applied via a character style (e.g., "FootnoteReference"), not just direct formatting — test with a real Word-generated document.
- [ ] **Field preservation:** After processing, open the output in Word and press Ctrl+A then F9 (Update All Fields) — all REF fields must still update correctly to the correct reference numbers.
- [ ] **Original file safety:** Verify that processing never modifies the input file — the original must be unchanged after the tool runs.
- [ ] **Windows packaging:** Confirm the `.exe` runs on a clean Windows 11 VM with no Rust toolchain installed — standalone binary only.
- [ ] **macOS notarization:** Confirm `spctl -a -t exec -vv ./your-app` passes on a Mac where the binary was downloaded (simulating Gatekeeper quarantine).
- [ ] **GB/T 7714 separator:** Run `hexdump` or equivalent on the output to verify the range separator is `0x2D` (hyphen-minus), not `0x2013` (en-dash).
- [ ] **Non-consecutive groups:** Test input `[1][2][4][5]` produces `[1,2,4,5]` or `[1-2,4-5]` (per minimum-run policy), not `[1-5]`.
- [ ] **Mixed consecutive/non-consecutive:** Test `[1][2][3][5][6]` produces `[1-3,5,6]`.
- [ ] **Tracked-changes documents:** Confirm that a document with unaccepted Track Changes does not produce corrupt output — either correctly handled or rejected with a clear error.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Field corruption (missing end character) | HIGH | Restore from original; if original was overwritten, recover from Word's AutoRecover or backup |
| Wrong separator character (en-dash instead of hyphen) | LOW | Re-run with corrected separator constant; output is deterministic |
| Superscript missed (style-based) | MEDIUM | Add style-resolution logic; re-process document |
| Gatekeeper blocks distribution | MEDIUM | Join Apple Developer Program, sign and notarize binary, redistribute |
| SmartScreen blocks distribution | MEDIUM | Obtain EV certificate or wait for reputation accumulation; redistribute |
| GB/T 7714 grouping error (non-consecutive grouped as range) | LOW | Fix grouping algorithm, add unit tests, re-release |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Breaking fldChar begin/separate/end triad | Phase 1: Core XML parsing | Test: open output in Word and update all fields (F9) — no errors |
| Superscript via character style not detected | Phase 1: Core XML parsing | Test: document with style-based citations detects all groups |
| Cross-paragraph fields | Phase 1: Core XML parsing | Test: edge-case document with split fields handled gracefully |
| Revision tracking runs interleaved | Phase 1 + Phase 2 | Test: tracked-change document does not produce corrupted XML |
| Overwriting field result zone incorrectly | Phase 2: Merge/write logic | Test: result zone contains exactly one correctly-formatted run |
| rsidR attributes lost | Phase 2: Merge/write logic | Visual check: no spurious Track Changes highlights in output |
| Structural adjacency grouping error | Phase 2: Merge algorithm | Unit test: citations separated by text not grouped together |
| GB/T 7714 hyphen vs en-dash | Phase 2: Merge algorithm | Byte-level test: separator is 0x2D |
| GB/T 7714 non-consecutive grouping | Phase 2: Merge algorithm | Unit tests: [1][3] → [1,3]; [1][2][3][5] → [1-3,5] |
| macOS Gatekeeper blocking | Phase 3: Distribution | Test: download binary to clean Mac, double-click succeeds |
| Windows SmartScreen blocking | Phase 3: Distribution | Test: run binary on clean Windows 11 VM with no prior history |
| Cross-platform build requires native runners | Phase 3: Distribution | CI produces valid artifacts on both platform-native runners |

---

## Sources

- ISO/IEC 29500-1 (ECMA-376), §17.16 — Complex Field Characters: `fldChar` spec, field triad requirements, and behavior when field is unclosed. Verified via Microsoft Learn (DocumentFormat.OpenXml.Wordprocessing.FieldChar documentation, updated 2024-01-12).
- ISO/IEC 29500-1, §17.3.2.41 — `w:vertAlign` (`VerticalTextAlignment`): superscript/subscript run property definition. Verified via Microsoft Learn (DocumentFormat.OpenXml.Wordprocessing.VerticalTextAlignment documentation, updated 2024-01-12).
- GB/T 7714-2015 《信息与文献 参考文献著录规则》— Sequential reference numbering rules: hyphen for consecutive ranges, comma for non-consecutive (domain expertise, standard widely referenced in Chinese academic submission guidelines).
- Apple macOS Gatekeeper and Notarization requirements — macOS Developer documentation (domain knowledge; Developer ID certificate + notarization required for distribution outside Mac App Store).
- Microsoft SmartScreen and code signing — Windows code signing requirements (domain knowledge; EV certificates provide instant SmartScreen reputation).
- MS-DOCX specification v22.1 (2025-11-13) — Word Extensions to Office Open XML, published by Microsoft Open Specifications: https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/b839fe1f-e1ca-4fa6-8c26-5954d0abbccd

---
*Pitfalls research for: Word docx cross-reference field manipulation (GB/T 7714 superscript merging)*
*Researched: 2026-03-18*

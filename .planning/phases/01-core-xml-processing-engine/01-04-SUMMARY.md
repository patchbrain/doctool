---
phase: 01-core-xml-processing-engine
plan: 04
subsystem: processing-core
tags: [mutator, public-api, tdd, fldchar, lxml, xml-mutation, superscript, integration]

# Dependency graph
requires:
  - phase: 01-core-xml-processing-engine
    plan: 01
    provides: "FieldInfo and MergeGroup dataclasses; DocxLoader; conftest fixtures"
  - phase: 01-core-xml-processing-engine
    plan: 02
    provides: "FieldExtractor.extract(doc) -> list[FieldInfo]; build_style_map(doc)"
  - phase: 01-core-xml-processing-engine
    plan: 03
    provides: "Formatter.format_group(); Grouper.group(fields, doc) -> list[MergeGroup]"
provides:
  - "Mutator class with apply_merge(group, doc) in src/processor/mutator.py"
  - "_apply_single_merge: Pattern 7 safe fldChar result-zone replacement"
  - "_validate_triad_balance: begin==end fldChar count guard before save"
  - "Fully implemented analyze() in src/processor/__init__.py"
  - "Fully implemented apply_merges() in src/processor/__init__.py"
  - "14 new tests: 7 mutator + 7 processor integration (test_mutator.py, test_processor.py)"
affects: []  # Phase 1 complete — Phase 2 (GUI) consumes analyze()/apply_merges() public API

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "CT_P.xpath('.//w:fldChar') without namespaces kwarg in _validate_triad_balance"
    - "copy.deepcopy(original_rPr) to preserve run formatting across XML mutation"
    - "etree.SubElement + parent.remove + parent.insert(pos) for safe in-place run insertion"
    - "Explicit w:vertAlign w:val='superscript' added to new result run rPr — CORE-07 inline guarantee"
    - "group_runs = [field.runs for field in group.fields] to extract 5-run lists per field"

key-files:
  created:
    - src/processor/mutator.py
    - tests/test_mutator.py
    - tests/test_processor.py
  modified:
    - src/processor/__init__.py

key-decisions:
  - "CT_P.xpath() without namespaces kwarg in mutator: _validate_triad_balance calls p_elem.xpath('.//w:fldChar') without namespaces kwarg — CT_P auto-injects OPC namespaces, same pattern as extractor and grouper"
  - "Explicit inline superscript: always add w:vertAlign w:val='superscript' to merged result run rPr even if original had it via style — CORE-07 guaranteed self-contained, not style-dependent"
  - "Test xpath calls also use no namespaces kwarg: test_mutator.py XPath calls on CT_P elements (p_elem.xpath) must also omit namespaces kwarg — same CT_P override applies in test context"

# Metrics
duration: 4min
completed: 2026-03-18
---

# Phase 01 Plan 04: XML Mutator + Public API Wiring Summary

**Safe fldChar merge via Pattern 7 result-zone replacement; fully wired analyze()/apply_merges() public API with 59 tests passing — all 5 ROADMAP Phase 1 Success Criteria verified**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-18T03:51:53Z
- **Completed:** 2026-03-18T03:55:53Z
- **Tasks:** 2 (Task 1: Mutator + RED/GREEN, Task 2: Integration tests RED/GREEN)
- **Files modified:** 4

## Accomplishments

- Implemented `Mutator.apply_merge(group, doc)` using RESEARCH.md Pattern 7: replaces the result zone of field 1 with a single new run containing `group.after`, then deletes all runs (begin through end) of fields 2 through N entirely
- Always adds explicit `w:vertAlign w:val="superscript"` to the new result run's `w:rPr` — CORE-07 guaranteed inline, never style-dependent
- `_validate_triad_balance(p_elem)` confirms `begin count == end count` after each mutation; raises `RuntimeError` if unbalanced
- Replaced `NotImplementedError` stubs in `src/processor/__init__.py` with fully wired `analyze()` (DocxLoader → build_style_map → FieldExtractor → Grouper) and `apply_merges()` (Mutator per selected group → DocxLoader.save)
- 7 mutator tests (CORE-06, CORE-07, CORE-08 + triad balance + 5-field mixed + deselect skip) all pass
- 7 end-to-end integration tests covering all 5 ROADMAP Phase 1 Success Criteria (SC1-SC5) all pass
- Full suite: 59 passed, 1 skipped (Word fixture integration test, awaiting real .docx file)

## Task Commits

Each task was committed atomically:

1. **Task 1 RED — failing tests for Mutator** - `7e54603` (test)
2. **Task 1 GREEN — Mutator implementation + public API** - `70b4d38` (feat)
3. **Task 2 — integration tests for public API** - `8ae2908` (test)

## Files Created/Modified

- `src/processor/mutator.py` — Mutator class, _apply_single_merge (Pattern 7), _validate_triad_balance; exports Mutator
- `src/processor/__init__.py` — Fully implemented analyze() and apply_merges() (replaced NotImplementedError stubs); imports DocxLoader, Mutator
- `tests/test_mutator.py` — 7 tests: field structure round-trip, superscript inline, result text, original unchanged, triad balance, 5-field mixed, deselect skip
- `tests/test_processor.py` — 7 tests: SC1 consecutive, SC2 nonconsecutive, SC3 mixed, SC4 output round-trip, SC5 original unchanged, no-refs empty, separated two groups

## Decisions Made

- **CT_P XPath without namespaces kwarg in mutator:** `_validate_triad_balance()` calls `p_elem.xpath('.//w:fldChar')` without `namespaces=NSMAP` — CT_P auto-injects OPC namespaces. Same pattern established in Plans 02-03. Passing the kwarg raises TypeError.
- **Explicit inline superscript in result run:** Added `w:vertAlign w:val="superscript"` explicitly even when original rPr already had it via a style reference — ensures CORE-07 is self-contained and not reliant on styles.xml content.
- **Test xpath calls on CT_P also omit namespaces kwarg:** Fixed `test_mutator.py` calls from `p_elem.xpath('.//w:t', namespaces=NSMAP)` to `p_elem.xpath('.//w:t')` — the same CT_P override behavior applies in test context.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] CT_P xpath() namespaces kwarg in _validate_triad_balance**
- **Found during:** Task 1 GREEN phase
- **Issue:** `_validate_triad_balance()` called `p_elem.xpath('.//w:fldChar', namespaces=NSMAP)` on a CT_P element which overrides `xpath()` to auto-inject OPC namespaces; passing `namespaces` kwarg raises `TypeError: xpath() got an unexpected keyword argument 'namespaces'`
- **Fix:** Removed `namespaces=NSMAP` kwarg from all xpath() calls on CT_P elements in both mutator.py and test_mutator.py
- **Files modified:** `src/processor/mutator.py`, `tests/test_mutator.py`
- **Commit:** `70b4d38`

---

**Total deviations:** 1 (auto-fixed per Rule 1 — same known CT_P pattern from Plans 02-03)
**Impact on plan:** None — fix was trivial, consistent with documented behavior in STATE.md.

## Issues Encountered

None beyond the expected CT_P xpath deviation (documented in STATE.md decisions from earlier plans).

## User Setup Required

None — no external service configuration required.

## Phase 1 Completion

All 5 ROADMAP Phase 1 Success Criteria are now verified:
- SC1: `analyze(doc_consecutive_refs)` returns MergeGroup with `after="[1-3]"` ✓
- SC2: `analyze(doc_nonconsecutive_refs)` returns MergeGroup with `after="[1,3,5]"` ✓
- SC3: `analyze(doc_mixed_refs)` returns MergeGroup with `after="[1-3,5,6]"` ✓
- SC4: `apply_merges()` output opens in python-docx and re-analyzes with 0 merge groups ✓
- SC5: Original input file MD5 unchanged after `apply_merges()` ✓

Phase 1 complete. Phase 2 (PySide6 GUI) can now begin — it imports only from `processor/__init__.py`.

---
*Phase: 01-core-xml-processing-engine*
*Completed: 2026-03-18*

## Self-Check: PASSED

- FOUND: src/processor/mutator.py
- FOUND: src/processor/__init__.py
- FOUND: tests/test_mutator.py
- FOUND: tests/test_processor.py
- FOUND: .planning/phases/01-core-xml-processing-engine/01-04-SUMMARY.md
- FOUND: commit 7e54603 (RED — failing tests)
- FOUND: commit 70b4d38 (GREEN — Mutator + public API)
- FOUND: commit 8ae2908 (integration tests)

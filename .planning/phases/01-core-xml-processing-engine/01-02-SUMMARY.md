---
phase: 01-core-xml-processing-engine
plan: 02
subsystem: processing-core
tags: [lxml, python-docx, state-machine, xpath, field-extraction, superscript, tdd]

# Dependency graph
requires:
  - phase: 01-core-xml-processing-engine
    plan: 01
    provides: "FieldInfo and MergeGroup dataclasses in models.py; DocxLoader with python-docx CT_P lxml access; conftest.py programmatic fixtures"
provides:
  - "FieldExtractor class with extract(doc) -> list[FieldInfo] in src/processor/extractor.py"
  - "build_style_map(doc) -> dict[str, bool] scanning character styles from styles.xml"
  - "FieldState enum (OUTSIDE/IN_INSTRUCTION/IN_RESULT) for state machine"
  - "Unit tests for both superscript detection paths (inline vertAlign + style_map lookup)"
  - "tests/fixtures/README.md with Word fixture creation instructions"
  - "Skip-marked integration test for real-Word style_based_refs.docx"
affects:
  - 01-03  # grouper uses FieldInfo objects from extractor
  - 01-04  # mutator wired through __init__.py which now exports FieldExtractor

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "python-docx CT_P/CT_Styles override xpath() to inject namespaces — never pass namespaces kwarg to CT element xpath()"
    - "Use .//w:r (descendant XPath) not ./w:r (direct child) to catch runs inside w:ins/w:del wrappers"
    - "Depth-counting state machine for nested Word complex fields (begin increments, end decrements)"
    - "Style-inherited superscript detection via build_style_map() pre-scan of styles.xml"
    - "Concatenate all instrText runs before applying REF regex to handle split instrText"

key-files:
  created:
    - src/processor/extractor.py
    - tests/test_extractor.py
    - tests/fixtures/README.md
    - tests/fixtures/.gitkeep
  modified:
    - src/processor/__init__.py

key-decisions:
  - "python-docx CT elements (CT_P, CT_Styles) override xpath() to auto-inject OPC namespaces — calling with namespaces kwarg raises TypeError; confirmed by testing and consistent with STATE.md decision from Plan 01"
  - "is_superscript checked on the begin run first, then any result run — handles both inline vertAlign and style-inherited paths"
  - "Non-REF fields silently skipped using re.search(r'^\s*REF\s+_Ref\w+') on concatenated instrText"

patterns-established:
  - "Pattern: State machine field extraction with depth counter handles nested fields and multi-run instrText"
  - "Pattern: TDD red-green-refactor with pytest; write failing tests first, then implement"

requirements-completed: [CORE-01, CORE-05]

# Metrics
duration: 4min
completed: 2026-03-18
---

# Phase 01 Plan 02: FieldExtractor with State Machine Summary

**lxml state machine extracting all REF cross-reference fields from Word paragraphs, resolving superscript via both inline w:vertAlign and character style_map lookup**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-18T03:38:30Z
- **Completed:** 2026-03-18T03:42:30Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Implemented `FieldExtractor.extract(doc)` using a depth-counting state machine over `.//w:r` descendants, returning `list[FieldInfo]` in document order with correct `bookmark_name`, `display_number`, `is_superscript`, `runs`, and `paragraph_index`
- Implemented `build_style_map(doc)` scanning `styles.xml` character styles for `w:vertAlign=superscript` to support style-inherited superscript detection (CORE-01 second path)
- 10 unit tests all pass (plus 1 skipped Word-fixture integration test); split instrText, style-inherited superscript, empty document, separated fields all covered

## Task Commits

Each task was committed atomically:

1. **Task 1: FieldExtractor with state machine and style resolution** - `74b3a87` (feat)
2. **Task 2: Fixtures README and integration stub test** - `1f51a5f` (feat)

**Plan metadata:** (docs commit — see state update)

_Note: TDD task had RED (ImportError confirmed) then GREEN (all 10 tests pass) within one implementation commit._

## Files Created/Modified

- `src/processor/extractor.py` — FieldExtractor class, build_style_map(), FieldState enum, private helpers
- `tests/test_extractor.py` — 10 unit tests + 1 skip-marked integration test
- `tests/fixtures/README.md` — Instructions for creating style_based_refs.docx and consecutive_refs.docx
- `tests/fixtures/.gitkeep` — Placeholder for empty fixtures directory in git
- `src/processor/__init__.py` — Added `from .extractor import FieldExtractor, build_style_map` export

## Decisions Made

- **python-docx CT element xpath() behavior:** CT_P and CT_Styles override `xpath()` to auto-inject OPC namespace map. Calling with `namespaces=NSMAP` raises `TypeError`. Fixed by removing `namespaces` kwarg from all CT element XPath calls. `find()` with Clark notation `{WNS}tag` works correctly on both CT and plain lxml elements.
- **Superscript check order:** Check begin run first (it always has rPr), then any result run. This handles both inline vertAlign (most common programmatic case) and style-inherited rStyle (real Word Insert > Cross-reference case).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed namespaces kwarg from python-docx CT element xpath() calls**
- **Found during:** Task 1 (GREEN phase, first test run)
- **Issue:** `styles_elem.xpath('.//w:style[@w:type="character"]', namespaces=NSMAP)` raised `TypeError: xpath() got an unexpected keyword argument 'namespaces'`. python-docx CT elements override `xpath()` to inject their own namespace map; the extra kwarg is rejected.
- **Fix:** Removed `namespaces=NSMAP` from both `styles_elem.xpath()` call in `build_style_map()` and `p_elem.xpath()` call in `_extract_from_paragraph()`. CT elements call xpath without the kwarg; plain lxml elements in test helpers use `find()` with Clark notation which is unaffected.
- **Files modified:** `src/processor/extractor.py`
- **Verification:** `pytest tests/test_extractor.py -x -q` → 10 passed, 1 skipped
- **Committed in:** `74b3a87` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 — Bug)
**Impact on plan:** Essential for correct operation. Consistent with existing STATE.md decision from Plan 01 about CT_P.xpath() behavior. No scope creep.

## Issues Encountered

None beyond the auto-fixed xpath() bug.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `FieldExtractor` and `build_style_map` are ready for use by Plan 03 (grouper) and Plan 04 (wiring)
- `src/processor/__init__.py` exports both functions for downstream consumers
- All 20 passing tests + 1 skipped (Plan 01 + Plan 02 tests) confirm no regressions
- Remaining blocker: style-based superscript path needs real-Word verification via `tests/fixtures/style_based_refs.docx` (documented in fixtures README; tests skip cleanly if file absent)

---
*Phase: 01-core-xml-processing-engine*
*Completed: 2026-03-18*

## Self-Check: PASSED

- FOUND: src/processor/extractor.py
- FOUND: tests/test_extractor.py
- FOUND: tests/fixtures/README.md
- FOUND: .planning/phases/01-core-xml-processing-engine/01-02-SUMMARY.md
- FOUND: commit 74b3a87 (Task 1)
- FOUND: commit 1f51a5f (Task 2)

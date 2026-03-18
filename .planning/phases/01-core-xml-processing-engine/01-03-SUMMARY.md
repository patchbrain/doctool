---
phase: 01-core-xml-processing-engine
plan: 03
subsystem: processing-core
tags: [formatter, grouper, tdd, gb-t-7714, adjacency, lxml, xpath]

# Dependency graph
requires:
  - phase: 01-core-xml-processing-engine
    plan: 01
    provides: "FieldInfo and MergeGroup dataclasses in models.py; conftest.py programmatic fixtures"
  - phase: 01-core-xml-processing-engine
    plan: 02
    provides: "FieldExtractor.extract(doc) -> list[FieldInfo]; build_style_map(doc)"
provides:
  - "Formatter class with format_group(numbers) -> str in src/processor/formatter.py"
  - "MIN_RUN_FOR_HYPHEN=3 constant controlling two-consecutive comma-vs-hyphen behavior"
  - "Grouper class with group(fields, doc) -> list[MergeGroup] in src/processor/grouper.py"
  - "_runs_between_are_empty() structural adjacency helper (internal)"
  - "25 new tests: 9 formatter + 16 grouper (test_formatter.py, test_grouper.py)"
affects:
  - 01-04  # mutator consumes MergeGroup objects produced by Grouper

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "CT_P.xpath('.//w:r') without namespaces kwarg for run enumeration in grouper"
    - "Identity-based run lookup with list.index() for adjacency slice detection"
    - "GB/T 7714 range formatting: consecutive runs of 3+ -> hyphen, < MIN_RUN_FOR_HYPHEN -> comma"
    - "MIN_RUN_FOR_HYPHEN module constant to isolate two-consecutive behavior for journal-specific overrides"

key-files:
  created:
    - src/processor/formatter.py
    - src/processor/grouper.py
    - tests/test_formatter.py
    - tests/test_grouper.py
  modified:
    - src/processor/__init__.py

key-decisions:
  - "CT_P adjacency XPath uses .//w:r without namespaces kwarg (same pattern as extractor) — avoids TypeError on CT elements"
  - "MIN_RUN_FOR_HYPHEN=3 default: two consecutive citations produce comma ([1,2]), not hyphen — overrideable in one line for journals requiring [1-2]"
  - "_runs_between_are_empty returns False on ValueError to safely handle edge case where runs are not found in paragraph (e.g. cross-paragraph field boundary)"

# Metrics
duration: 3min
completed: 2026-03-18
---

# Phase 01 Plan 03: Grouper + Formatter (GB/T 7714 Citation Merge Logic) Summary

**GB/T 7714-compliant formatter and structural adjacency grouper with exhaustive TDD coverage — RED→GREEN→REFACTOR cycle across 25 tests**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-18T03:45:53Z
- **Completed:** 2026-03-18T03:49:00Z
- **Tasks:** 4 (RED tests, GREEN Formatter, GREEN Grouper, REFACTOR + exports)
- **Files modified:** 6

## Accomplishments

- Implemented `Formatter.format_group(numbers)` using GB/T 7714 consecutive-run algorithm with `MIN_RUN_FOR_HYPHEN=3` constant; separator is U+002D ASCII hyphen-minus (0x2D), never en-dash
- Implemented `Grouper.group(fields, doc)` using structural adjacency detection via `_runs_between_are_empty()` — XPath slice of runs between field boundary runs, checking for non-whitespace w:t content
- 9 Formatter tests + 16 Grouper tests all pass; 45 total tests pass (no regressions from Plans 01-02)
- Exported `Formatter`, `MIN_RUN_FOR_HYPHEN`, `Grouper` from `src/processor/__init__.py`

## Task Commits

Each task was committed atomically:

1. **Task 1: RED — failing tests for Formatter and Grouper** - `cc0a69d` (test)
2. **Task 2: GREEN — Formatter implementation** - `270abd1` (feat)
3. **Task 3: GREEN — Grouper implementation** - `f960589` (feat)
4. **Task 4: REFACTOR — export new modules from __init__.py** - `caea7f2` (refactor)

## Files Created/Modified

- `src/processor/formatter.py` — Formatter class, MIN_RUN_FOR_HYPHEN constant, format_group() method
- `src/processor/grouper.py` — Grouper class, _runs_between_are_empty() helper, _are_adjacent(), _flush(), _get_snippet()
- `tests/test_formatter.py` — 9 tests: constant value, hyphen range, comma, mixed segmentation, two-consecutive, U+002D byte check
- `tests/test_grouper.py` — 16 tests: consecutive/non-consecutive/mixed groups, separated groups, no-refs empty, MergeGroup property defaults
- `src/processor/__init__.py` — Added Formatter, MIN_RUN_FOR_HYPHEN, Grouper exports

## Decisions Made

- **CT_P XPath without namespaces kwarg:** `_runs_between_are_empty()` calls `p_elem.xpath('.//w:r')` without `namespaces=NSMAP` — same pattern established in Plan 02. CT_P auto-injects OPC namespaces; passing the kwarg raises TypeError.
- **MIN_RUN_FOR_HYPHEN=3:** Two consecutive citations format as `[1,2]` (comma), not `[1-2]` (hyphen). This is the conservative GB/T 7714 interpretation. Change the constant to 2 to enable `[1-2]` for journals that require it.
- **Descendant XPath `.//w:r`:** Used over direct child `./w:r` to catch runs nested in `w:ins`/`w:del` wrappers, consistent with the extractor pattern.

## Deviations from Plan

### Auto-fixed Issues

None — plan executed exactly as written. The CT_P xpath() behavior was already documented in STATE.md (Plan 02 decision) and was applied correctly without re-discovery.

---

**Total deviations:** 0
**Impact on plan:** None.

## Issues Encountered

None.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `Grouper` and `Formatter` are ready for use by Plan 04 (Mutator wiring)
- `src/processor/__init__.py` exports all three processing layers (FieldExtractor, Grouper, Formatter)
- All 45 tests pass + 1 skipped integration test (awaiting real Word fixture file)
- CORE-02, CORE-03, CORE-04, CORE-05 requirements now fully covered

---
*Phase: 01-core-xml-processing-engine*
*Completed: 2026-03-18*

## Self-Check: PASSED

- FOUND: src/processor/formatter.py
- FOUND: src/processor/grouper.py
- FOUND: tests/test_formatter.py
- FOUND: tests/test_grouper.py
- FOUND: .planning/phases/01-core-xml-processing-engine/01-03-SUMMARY.md
- FOUND: commit cc0a69d (RED — failing tests)
- FOUND: commit 270abd1 (GREEN — Formatter)
- FOUND: commit f960589 (GREEN — Grouper)
- FOUND: commit caea7f2 (REFACTOR — __init__.py exports)

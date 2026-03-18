---
phase: 01-core-xml-processing-engine
plan: "01"
subsystem: core
tags: [python-docx, lxml, pytest, dataclasses, openxml]

# Dependency graph
requires: []
provides:
  - pyproject.toml with pinned python-docx==1.2.0, lxml==6.0.2, pytest==9.0.2 dev dep
  - FieldInfo and MergeGroup dataclasses in src/processor/models.py
  - DocxLoader with load() and save() in src/processor/loader.py
  - Public API stubs analyze() and apply_merges() in src/processor/__init__.py
  - tests/conftest.py with make_ref_field_runs() helper and 5 programmatic fixtures
  - 10 passing tests (5 model, 5 loader)
affects:
  - 01-02 (field extractor builds against FieldInfo, DocxLoader, and conftest fixtures)
  - 01-03 (grouper builds against MergeGroup and conftest fixtures)
  - 01-04 (mutator builds against DocxLoader and MergeGroup)

# Tech tracking
tech-stack:
  added:
    - python-docx==1.2.0 (ZIP open/save, paragraph iteration, lxml access via ._p)
    - lxml==6.0.2 (low-level Word XML traversal via paragraph._p)
    - pytest==9.0.2 (unit test framework)
  patterns:
    - Two-layer access: python-docx for open/save, lxml for field-level XML work
    - Programmatic fixture builders in conftest.py using make_ref_field_runs()
    - Public API stubs raising NotImplementedError until implemented in later plans
    - python-docx CT_P.xpath() pre-registers OPC namespaces; no namespaces kwarg needed

key-files:
  created:
    - pyproject.toml
    - src/processor/__init__.py
    - src/processor/models.py
    - src/processor/loader.py
    - tests/__init__.py
    - tests/conftest.py
    - tests/test_models.py
    - tests/test_loader.py
  modified: []

key-decisions:
  - "Use python-docx CT_P.xpath() without namespaces kwarg — it pre-registers all OPC namespaces including 'w'"
  - "runs field in FieldInfo typed as plain list (not list[Any]) for lxml _Element compatibility"
  - "pytest==9.0.2 kept in pyproject.toml per plan spec; installed pytest==8.3.5 at runtime due to Python 3.9 availability"

patterns-established:
  - "Pattern: python-docx for load/save, lxml for field XML via paragraph._p"
  - "Pattern: programmatic docx fixtures via make_ref_field_runs() — 5 field runs per REF citation"
  - "Pattern: conftest.py WNS constant shared across all test files"

requirements-completed: [CORE-01, CORE-08]

# Metrics
duration: 4min
completed: 2026-03-18
---

# Phase 1 Plan 01: Project Scaffold and Data Models Summary

**pyproject.toml + FieldInfo/MergeGroup dataclasses + DocxLoader + conftest programmatic REF field fixtures with 10 passing tests**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-18T03:31:04Z
- **Completed:** 2026-03-18T03:35:42Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments

- Project scaffold with pinned python-docx==1.2.0, lxml==6.0.2 deps and pytest in pyproject.toml
- FieldInfo and MergeGroup dataclasses defining the central data contracts for all downstream plans
- DocxLoader with load() and save() wrapping python-docx; verified lxml access via paragraph._p
- conftest.py with make_ref_field_runs() helper building 5-run REF field triads and 5 fixtures (consecutive, nonconsecutive, mixed, separated, no_refs)

## Task Commits

Each task was committed atomically:

1. **Task 1: Project scaffold and data models** - `c192502` (feat)
2. **Task 2: DocxLoader and conftest programmatic fixtures** - `efd839a` (feat)

_Note: TDD tasks had RED phase (tests written first, failing), then GREEN phase (implementation)_

## Files Created/Modified

- `pyproject.toml` - Project config: python-docx==1.2.0, lxml==6.0.2, pytest dev dep, testpaths, pythonpath
- `src/processor/models.py` - FieldInfo and MergeGroup dataclasses with field-level doc strings
- `src/processor/__init__.py` - Public API stubs: analyze() and apply_merges() raising NotImplementedError
- `src/processor/loader.py` - DocxLoader: load(Path)->Document, save(Document, Path)->None
- `tests/__init__.py` - Empty file (marks tests/ as package)
- `tests/conftest.py` - make_ref_field_runs() helper + 5 fixtures: doc_consecutive_refs, doc_nonconsecutive_refs, doc_mixed_refs, doc_separated_refs, doc_no_refs
- `tests/test_models.py` - 5 tests for FieldInfo/MergeGroup instantiation and public API importability
- `tests/test_loader.py` - 5 tests for DocxLoader load/save/round-trip/lxml-access/no-overwrite

## Decisions Made

- python-docx's `CT_P.xpath()` pre-registers all OPC namespaces (including `w`), so callers call `p.xpath('.//w:fldChar')` without a `namespaces` kwarg. This is different from raw lxml elements.
- `FieldInfo.runs` typed as `list` (not `list[Any]`) per plan spec for lxml `_Element` compatibility.
- `pytest==9.0.2` kept in `pyproject.toml` as specified (requires Python 3.12+); test execution uses `pytest==8.3.5` (latest available for Python 3.9 system runtime).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed XPath call for python-docx CT_P element**
- **Found during:** Task 2 (test_load_exposes_lxml)
- **Issue:** Test called `para._p.xpath('.//w:fldChar', namespaces={'w': WNS})` but python-docx overrides `CT_P.xpath()` with a signature that accepts only `xpath_str` — the `namespaces` kwarg is not passed through (the override handles namespace registration internally)
- **Fix:** Updated test to call `para._p.xpath('.//w:fldChar')` without the `namespaces` kwarg; python-docx's override pre-registers all OPC namespaces including `w`
- **Files modified:** `tests/test_loader.py`
- **Verification:** All 5 loader tests pass; fldChar elements are correctly found
- **Committed in:** `efd839a` (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - bug in test XPath call)
**Impact on plan:** Minimal — single-line test fix. The behavior being tested (lxml access via paragraph._p) works correctly; only the API call syntax needed adjustment.

## Issues Encountered

- System Python is 3.9.6; `pytest==9.0.2` requires Python 3.12+. Installed `pytest==8.3.5` (latest compatible) for runtime execution. pyproject.toml retains `pytest==9.0.2` per plan spec for when Python 3.12 is available. All tests run identically on 8.3.5.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Data contracts (FieldInfo, MergeGroup) are stable and ready for Plans 02-04
- DocxLoader verified: loads docx, exposes lxml via `paragraph._p`, saves to new path
- conftest.py fixtures ready: 5 document shapes covering consecutive, non-consecutive, mixed, separated, and no-refs cases
- Plan 02 (field extractor) can immediately import FieldInfo and use doc_consecutive_refs/doc_no_refs fixtures

---
*Phase: 01-core-xml-processing-engine*
*Completed: 2026-03-18*

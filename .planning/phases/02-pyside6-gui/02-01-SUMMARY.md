---
phase: 02-pyside6-gui
plan: 01
subsystem: ui
tags: [PySide6, pytest-qt, QThread, QListWidget, Qt6-scoped-enums]

# Dependency graph
requires:
  - phase: 01-core-xml-processing-engine
    provides: "public processor API: analyze(), apply_merges(), MergeGroup"
provides:
  - "src/gui/__init__.py — gui package marker"
  - "src/gui/app.py — MainWindow (QMainWindow) and AnalyzeWorker (QThread)"
  - "tests/test_gui.py — 8 pytest-qt tests covering GUI-01/02/03"
  - "pyproject.toml updated with PySide6==6.10.2 and pytest-qt==4.5.0"
affects:
  - 03-packaging
  - future GUI plans in 02-pyside6-gui phase

# Tech tracking
tech-stack:
  added:
    - "PySide6==6.10.2 — Qt6 Python bindings for all widgets, signals, threading"
    - "pytest-qt==4.5.0 — QApplication lifecycle + qtbot fixture for widget testing"
  patterns:
    - "QThread subclass (AnalyzeWorker) for background analyze() calls"
    - "QListWidget + QListWidgetItem with ItemIsUserCheckable for checkbox list"
    - "itemChanged.disconnect guard (try/except RuntimeError) before list repopulation"
    - "self._worker reference to prevent GC crash of running QThread"
    - "pytest.importorskip('gui.app') guard to skip tests before app.py exists"

key-files:
  created:
    - "src/gui/__init__.py"
    - "src/gui/app.py"
    - "tests/test_gui.py"
  modified:
    - "pyproject.toml"

key-decisions:
  - "Qt6 scoped enums only: Qt.ItemFlag.ItemIsUserCheckable, Qt.CheckState.Checked — never Qt4/5 flat names"
  - "Hold self._worker reference on MainWindow to prevent GC crash during background analysis"
  - "itemChanged.disconnect in try/except RuntimeError before populate, reconnect after — prevents spurious _on_item_changed calls"
  - "GUI imports only from public processor API (from processor import ...) — no submodule imports"
  - "PySide6 emits RuntimeWarning (not RuntimeError) when disconnecting unconnected signal — existing try/except pattern is correct, warnings are benign"

patterns-established:
  - "Pattern: QThread subclass with finished/error signals for background processor calls"
  - "Pattern: QListWidgetItem.setData(Qt.ItemDataRole.UserRole, group) stores MergeGroup; never stores lxml elements"
  - "Pattern: _on_item_changed reads UserRole data to sync checkbox state to group.selected"

requirements-completed: [GUI-01, GUI-02, GUI-03]

# Metrics
duration: 15min
completed: 2026-03-18
---

# Phase 2 Plan 01: PySide6 GUI Scaffold Summary

**PySide6 MainWindow with QThread analyze worker, QListWidget checkbox preview, and 8 pytest-qt tests covering file loading, list population, and per-group checkbox sync**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-03-18T06:51:04Z
- **Completed:** 2026-03-18T07:06:00Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- Added PySide6==6.10.2 and pytest-qt==4.5.0 to pyproject.toml; packages installed and verified
- Created `src/gui/app.py` with MainWindow (file dialog, drag-and-drop, checkbox preview list, merge action) and AnalyzeWorker (QThread background worker)
- Wrote `tests/test_gui.py` with 8 pytest-qt tests covering GUI-01 (file loading), GUI-02 (list population), and GUI-03 (checkbox toggle) — all 8 pass; full 67-test suite green

## Task Commits

Each task was committed atomically:

1. **Task 1: Add PySide6/pytest-qt, create gui package** - `31b1975` (chore)
2. **Task 2: Write 8 test cases (RED/skip state)** - `370439b` (test)
3. **Task 3: Implement app.py (GREEN — 8 passing)** - `21292f8` (feat)

## Files Created/Modified

- `pyproject.toml` — added PySide6==6.10.2 to dependencies, pytest-qt==4.5.0 to dev extras
- `src/gui/__init__.py` — empty package marker
- `src/gui/app.py` — MainWindow + AnalyzeWorker; 230 lines; all Qt6 scoped enums; itemChanged.disconnect guard; self._worker GC protection
- `tests/test_gui.py` — 8 pytest-qt test cases; uses pytest.importorskip guard; Qt6 scoped enums enforced

## Decisions Made

- Qt6 scoped enums enforced throughout: `Qt.ItemFlag.ItemIsUserCheckable`, `Qt.CheckState.Checked`, `Qt.ItemDataRole.UserRole` — flat names (`Qt.Checked`, `Qt.ItemIsUserCheckable`) raise AttributeError in PySide6 6.x
- PySide6 emits `RuntimeWarning` (not `RuntimeError`) when disconnecting an unconnected signal — the plan's `try/except RuntimeError: pass` pattern is correct; the 5 warnings printed during test runs are benign and do not affect correctness
- `self._worker = AnalyzeWorker(path)` on `self` (not a local variable) prevents garbage-collection crash when the background thread is still running
- GUI boundary enforced: `from processor import analyze, apply_merges, MergeGroup` only — no `from processor.X import` submodule access

## Deviations from Plan

None — plan executed exactly as written. The RuntimeWarning observation during test runs was investigated but required no code change (the existing try/except pattern is the correct response).

## Issues Encountered

- `uv` is not installed on this machine; used `python3 -m pip install --user` instead for PySide6 and pytest-qt. pyproject.toml edits are correct; any CI/CD using uv will pick up the deps automatically from pyproject.toml.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- GUI-01, GUI-02, GUI-03 complete; `src/gui/app.py` provides a working MainWindow with file loading, preview list, and checkbox controls
- Ready for Phase 02 Plan 02 (GUI-04: Merge & Save action, output path display)
- Phase 3 (packaging) dependency on `src/gui/app.py` and `main.py` entry point is partially satisfied; `main.py` at project root still needs creation before packaging

---
*Phase: 02-pyside6-gui*
*Completed: 2026-03-18*

## Self-Check: PASSED

- FOUND: src/gui/app.py
- FOUND: src/gui/__init__.py
- FOUND: tests/test_gui.py
- FOUND: .planning/phases/02-pyside6-gui/02-01-SUMMARY.md
- FOUND commit: 31b1975 (Task 1)
- FOUND commit: 370439b (Task 2)
- FOUND commit: 21292f8 (Task 3)

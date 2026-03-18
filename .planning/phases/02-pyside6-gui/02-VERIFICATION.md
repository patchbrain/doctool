---
phase: 02-pyside6-gui
verified: 2026-03-19T00:00:00Z
status: passed
score: 12/12 must-haves verified
re_verification: false
human_verification:
  - test: "Launch python main.py, open a real .docx with superscript REF fields, confirm preview list populates, uncheck a group, click Merge & Save, verify output file written and original unchanged"
    expected: "Window opens, list shows N merge groups with before/after text, unchecked group absent from output, status label shows Saved path, Merge button disables, original file byte-identical"
    why_human: "End-to-end file I/O, actual docx mutation correctness, and drag-and-drop acceptance require a real display and real files; cannot verify without a running window"
---

# Phase 2: PySide6 GUI Verification Report

**Phase Goal:** Non-technical users can open the application, load a docx file, review proposed superscript merges, selectively approve or skip individual groups, and save a processed copy without touching the original
**Verified:** 2026-03-19
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| #  | Truth                                                                                    | Status     | Evidence                                                                                     |
|----|------------------------------------------------------------------------------------------|------------|----------------------------------------------------------------------------------------------|
| 1  | User can open a .docx file via file dialog button                                        | VERIFIED   | `_open_file_dialog` calls `QFileDialog.getOpenFileName` with `.docx` filter; connects to `_load_file(Path(path))`; test `test_load_file_triggers_worker` passes |
| 2  | User can drag a single .docx file onto the window to load it                             | VERIFIED   | `dragEnterEvent` accepts single `.docx` URL, `dropEvent` calls `_load_file`; test `test_drag_enter_accepts_docx` passes with accept/ignore assertions |
| 3  | After loading, the list shows one item per MergeGroup with "before → after" text         | VERIFIED   | `_populate_list` formats `f"{group.before} → {group.after}   ({group.paragraph_snippet})"` per item; tests `test_on_analyze_done_populates_list` (count=3) and `test_populate_list_item_text` pass |
| 4  | Each list item has a checkbox; unchecking it sets group.selected = False                 | VERIFIED   | Items set `Qt.ItemFlag.ItemIsUserCheckable`; `_on_item_changed` syncs checkbox to `group.selected`; tests `test_populate_list_checked_by_default`, `test_uncheck_sets_selected_false`, `test_recheck_sets_selected_true` all pass |
| 5  | Clicking Merge & Save opens a save dialog pre-filled with "{stem}_merged.docx"           | VERIFIED   | `_run_merge` builds `suggested = parent / f"{stem}_merged{suffix}"` and passes to `QFileDialog.getSaveFileName`; test `test_run_merge_calls_apply_merges` exercises this path |
| 6  | apply_merges() called with (self._doc, self._groups, Path(out_path))                     | VERIFIED   | Line 217: `apply_merges(self._doc, self._groups, Path(out_path))`; test `test_run_merge_calls_apply_merges` asserts exact args |
| 7  | After save, status label shows "Saved: {output_path}"                                   | VERIFIED   | Line 220: `self._status(f"Saved: {out_path}")`; test `test_status_shows_output_path` asserts path in label text |
| 8  | Merge button is disabled after a successful save                                         | VERIFIED   | Lines 218-219: `self._merged = True; self._merge_btn.setEnabled(False)`; test `test_merge_button_disabled_after_save` passes |
| 9  | Cancelled save dialog does not call apply_merges; button stays enabled                  | VERIFIED   | Guard `if not out_path: return` on line 215; test `test_merge_cancelled_when_dialog_returns_empty` asserts `mock_apply.assert_not_called()` and `isEnabled() is True` |
| 10 | AnalyzeWorker holds self._worker reference preventing GC crash                           | VERIFIED   | Line 143: `self._worker = AnalyzeWorker(path)` assigned to instance variable, not local; test `test_load_file_triggers_worker` passes |
| 11 | itemChanged signal does not fire spuriously during list population                       | VERIFIED   | `_populate_list` wraps `disconnect()` in `try/except RuntimeError` before `clear()`, reconnects after loop; pattern confirmed at lines 172-188 |
| 12 | python main.py launches the application window without crash                             | VERIFIED   | `main.py` exists with `sys.path.insert`, `QApplication`, `win = MainWindow()`, `win.show()`, `app.exec()` (Qt6 naming); headless import check `python3 -c "from gui.app import MainWindow"` exits 0 |

**Score:** 12/12 truths verified

### Required Artifacts

| Artifact               | Requirement      | Status     | Details                                                                                    |
|------------------------|-----------------|------------|--------------------------------------------------------------------------------------------|
| `src/gui/__init__.py`  | Package marker  | VERIFIED   | Exists (empty file — correct for a package marker)                                         |
| `src/gui/app.py`       | MainWindow + AnalyzeWorker | VERIFIED | 230 lines; contains `class MainWindow(QMainWindow)` and `class AnalyzeWorker(QThread)`; all Qt6 scoped enums; no submodule imports |
| `tests/test_gui.py`    | pytest-qt tests  | VERIFIED   | 170 lines (exceeds min_lines: 120); 12 test functions; all 12 pass |
| `main.py`              | Entry point      | VERIFIED   | 26 lines; contains `sys.path.insert`, `from gui.app import MainWindow`, `win = MainWindow()`, `win.show()`, `app.exec()` |
| `pyproject.toml`       | Dependencies     | VERIFIED   | Contains `PySide6==6.10.2` in dependencies and `pytest-qt==4.5.0` in dev extras |

### Key Link Verification

| From                              | To                      | Via                                            | Status  | Evidence                                                              |
|-----------------------------------|-------------------------|------------------------------------------------|---------|-----------------------------------------------------------------------|
| `app.py:_open_file_dialog`        | `_load_file`            | `QFileDialog.getOpenFileName` return value     | WIRED   | Line 109: `self._load_file(Path(path))` inside `if path:` guard      |
| `app.py:dropEvent`                | `_load_file`            | `event.mimeData().urls()[0].toLocalFile()`     | WIRED   | Line 126: `self._load_file(Path(event.mimeData().urls()[0].toLocalFile()))` |
| `app.py:_load_file`               | `AnalyzeWorker`         | `self._worker = AnalyzeWorker(path)`           | WIRED   | Line 143: exact pattern; `.start()` called line 146                  |
| `app.py:_populate_list`           | `itemChanged disconnect` | `try/except RuntimeError` before `clear()`    | WIRED   | Lines 172-175: `try: self._preview_list.itemChanged.disconnect() except RuntimeError: pass` |
| `app.py:_run_merge`               | `apply_merges`          | `apply_merges(self._doc, self._groups, Path(out_path))` | WIRED | Line 217: exact pattern; return value unused (correct — saves to file) |
| `app.py:_run_merge`               | `self._merged flag`     | `self._merged = True` after successful save    | WIRED   | Line 218: immediately after `apply_merges` call succeeds             |
| `main.py`                         | `src/gui/app.py`        | `sys.path.insert(0, str(Path(__file__).parent / "src"))` | WIRED | Line 12: exact pattern; import on line 15 resolves correctly |

### Requirements Coverage

| Requirement | Source Plan | Description                                                   | Status    | Evidence                                                                         |
|-------------|------------|---------------------------------------------------------------|-----------|----------------------------------------------------------------------------------|
| GUI-01      | 02-01-PLAN | User can load a .docx file via file dialog or drag-and-drop   | SATISFIED | `_open_file_dialog` (file dialog), `dragEnterEvent`+`dropEvent` (drag-and-drop), both wired to `_load_file`; tests 7 and 8 pass |
| GUI-02      | 02-01-PLAN | Preview list shows one item per MergeGroup with before/after text | SATISFIED | `_on_analyze_done` calls `_populate_list`; format string confirmed; tests 2 and 3 pass |
| GUI-03      | 02-01-PLAN | Per-group checkbox; unchecking sets group.selected = False    | SATISFIED | `Qt.ItemFlag.ItemIsUserCheckable` on each item; `_on_item_changed` syncs state; tests 4, 5, 6 pass |
| GUI-04      | 02-02-PLAN | Merge & Save action: save dialog, apply_merges call, post-merge disable guard | SATISFIED | `_run_merge` fully implemented with save dialog, `apply_merges` call, `self._merged` guard, status update; tests 9-12 pass |

No orphaned requirements found — all phase 2 requirements claimed in plans and verified.

### Anti-Patterns Found

| File               | Line | Pattern                    | Severity | Impact                                                            |
|--------------------|------|----------------------------|----------|-------------------------------------------------------------------|
| `src/gui/app.py`   | 173  | `itemChanged.disconnect()` triggers `RuntimeWarning` during tests | INFO | PySide6 emits `RuntimeWarning` (not `RuntimeError`) on disconnect of unconnected signal. The `try/except RuntimeError` guard is correct behavior; the warning is benign and documented in 02-01-SUMMARY.md as a known, accepted characteristic of PySide6 6.x. No code change needed. |

No blockers. No stubs. No TODO/FIXME/placeholder comments found in any phase-2 files.

### Human Verification Required

#### 1. Full End-to-End Workflow with Real .docx File

**Test:** Run `python main.py` from the project root. Open a `.docx` file that contains superscript REF fields (use `tests/fixtures/` if available). Observe the preview list, uncheck at least one group, click Merge & Save, choose an output path.

**Expected:** Window titled "Doc Tools — Superscript Merger" opens at minimum 600x400. Status transitions through "Analyzing..." to "Found N merge group(s)." List shows N rows, each with `[before] → [after]   (snippet)` text and a checked checkbox. Unchecking a row de-selects that group. After saving: status shows "Saved: /full/path/out.docx", Merge button disables, original file is byte-identical to before.

**Why human:** Visual layout, actual file I/O with a real `.docx`, correctness of the merged output content, and drag-and-drop from Finder all require a running display and real files. These behaviors are covered by the processor's own unit tests for the merge logic, but the full GUI workflow can only be confirmed by a human.

This checkpoint was reportedly approved on 2026-03-19 per 02-02-SUMMARY.md ("Human verification checkpoint approved 2026-03-19: all 6 manual steps confirmed"). Flagged here for completeness as a human-verifiable concern; no re-verification is required unless the summary claim is doubted.

### Gaps Summary

No gaps. All automated checks passed:

- 12/12 pytest-qt tests pass (71 total in suite pass, 1 unrelated test skipped)
- All key links wired (7/7)
- All 4 requirements satisfied (GUI-01 through GUI-04)
- All 5 artifacts exist and are substantive
- No stubs, no placeholder returns, no TODO comments
- Qt6 scoped enums used throughout (`Qt.ItemFlag.ItemIsUserCheckable`, `Qt.CheckState.Checked`, `Qt.ItemDataRole.UserRole`)
- No submodule imports in `src/gui/app.py` (uses `from processor import` public API only)
- `main.py` entry point imports cleanly headlessly

The phase goal is achieved: the codebase provides a complete, wired, tested PySide6 application through which a non-technical user can open a `.docx` file, review and selectively approve merge groups, and save a processed copy.

---

_Verified: 2026-03-19_
_Verifier: Ducc (gsd-verifier)_

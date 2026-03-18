---
phase: 2
slug: pyside6-gui
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-18
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-qt 4.5.0 |
| **Config file** | `pyproject.toml` — Wave 1 adds pytest-qt |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~8 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 02-01 | 1 | GUI-01 | unit (pytest-qt) | `pytest tests/test_gui.py::test_open_file_dialog -x -q` | ❌ W0 | ⬜ pending |
| 2-01-02 | 02-01 | 1 | GUI-02, GUI-03 | unit (pytest-qt) | `pytest tests/test_gui.py::test_populate_list -x -q` | ❌ W0 | ⬜ pending |
| 2-02-01 | 02-02 | 2 | GUI-03 | unit (pytest-qt) | `pytest tests/test_gui.py::test_checkbox_toggle -x -q` | ❌ W0 | ⬜ pending |
| 2-02-02 | 02-02 | 2 | GUI-04 | unit (pytest-qt) | `pytest tests/test_gui.py::test_merge_action_saves_file -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `pytest-qt>=4.5.0` added to `pyproject.toml` dev dependencies
- [ ] `PySide6>=6.10.0` added to `pyproject.toml` dependencies
- [ ] `tests/test_gui.py` — stubs for all 4 GUI requirement tests
- [ ] `src/gui.py` — empty module stub (so imports don't fail at collection)
- [ ] `src/__main__.py` — entry point stub

*All test stubs start failing — filled in as implementation progresses.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Drag-and-drop file loading works | GUI-01 | Requires OS drag event simulation | Drag a .docx file onto the app window, verify it loads |
| Output path shown to user after save | GUI-04 | UI label rendering | Click Merge, verify status label shows the saved file path |
| App launches without crash on macOS | DIST-01 (preview) | Requires display server | Run `python -m src` on macOS, verify window appears |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: planning
stopped_at: "Completed 03-distribution-and-packaging-03-02-PLAN.md (checkpoint: awaiting CI run verification)"
last_updated: "2026-03-18T18:18:19.094Z"
last_activity: 2026-03-18 — Roadmap created
progress:
  total_phases: 3
  completed_phases: 3
  total_plans: 8
  completed_plans: 8
  percent: 25
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-03-18)

**Core value:** 准确将论文中 Word 交叉引用上标从 [1][2][3]...[n] 合并为符合 GB/T 7714 规范的 [1-n] 格式，保留字段和上标样式
**Current focus:** Phase 1 - Core XML Processing Engine

## Current Position

Phase: 1 of 3 (Core XML Processing Engine)
Plan: 0 of ? in current phase
Status: Ready to plan
Last activity: 2026-03-18 — Roadmap created

Progress: [███░░░░░░░] 25%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: -
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: -
- Trend: -

*Updated after each plan completion*
| Phase 01-core-xml-processing-engine P01 | 4 | 2 tasks | 8 files |
| Phase 01-core-xml-processing-engine P02 | 4 | 2 tasks | 5 files |
| Phase 01-core-xml-processing-engine P03 | 3min | 4 tasks | 6 files |
| Phase 01-core-xml-processing-engine P04 | 4min | 2 tasks | 4 files |
| Phase 02-pyside6-gui P01 | 15min | 3 tasks | 4 files |
| Phase 02-pyside6-gui P02 | 8min | 2 tasks | 2 files |
| Phase 03-distribution-and-packaging P01 | 34min | 3 tasks | 5 files |
| Phase 03-distribution-and-packaging P02 | 1min | 1 tasks | 1 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- Stack: Python 3.12 + PySide6 6.7.x + lxml 5.x + PyInstaller 6.x (verify versions against live PyPI before starting)
- Architecture: Two-layer design — stateless processing core (no Qt) + PySide6 GUI (no lxml); communicate via plain data classes
- Build order: Processor core before GUI; extraction before grouping before mutation; packaging last
- [Phase 01-core-xml-processing-engine]: python-docx CT_P.xpath() pre-registers OPC namespaces — call without namespaces kwarg
- [Phase 01-core-xml-processing-engine]: FieldInfo.runs typed as plain list for lxml _Element compatibility
- [Phase 01-core-xml-processing-engine]: pytest==9.0.2 in pyproject.toml spec; pytest==8.3.5 installed for Python 3.9 runtime
- [Phase 01-core-xml-processing-engine]: python-docx CT elements (CT_P, CT_Styles) override xpath() to auto-inject OPC namespaces — never pass namespaces kwarg
- [Phase 01-core-xml-processing-engine]: FieldExtractor: check is_superscript on begin run first, then result runs — handles both inline vertAlign and style-inherited rStyle paths
- [Phase 01-core-xml-processing-engine]: CT_P adjacency XPath uses .//w:r without namespaces kwarg — CT_P auto-injects OPC namespaces; avoids TypeError on CT elements
- [Phase 01-core-xml-processing-engine]: MIN_RUN_FOR_HYPHEN=3: two consecutive citations yield comma ([1,2]) not hyphen; overrideable in one line for journals requiring [1-2]
- [Phase 01-core-xml-processing-engine]: CT_P.xpath() without namespaces kwarg in mutator: same CT_P auto-inject pattern from Plans 02-03 applies to _validate_triad_balance and test XPath calls
- [Phase 01-core-xml-processing-engine]: Explicit inline superscript in merged result run: always add w:vertAlign w:val='superscript' to new result run rPr — CORE-07 guaranteed self-contained, not style-dependent
- [Phase 02-pyside6-gui]: Qt6 scoped enums only: Qt.ItemFlag.ItemIsUserCheckable, Qt.CheckState.Checked — never Qt4/5 flat names; raises AttributeError in PySide6 6.x
- [Phase 02-pyside6-gui]: Hold self._worker reference on MainWindow to prevent QThread GC crash during background analysis
- [Phase 02-pyside6-gui]: itemChanged.disconnect in try/except RuntimeError before list populate, reconnect after — prevents spurious _on_item_changed calls
- [Phase 02-pyside6-gui]: Tests for _run_merge() must set win._current_path before calling _on_analyze_done since _run_merge builds suggested path from _current_path.parent
- [Phase 02-pyside6-gui]: app.exec() (Qt6 naming) in main.py, not deprecated exec_()
- [Phase 02-pyside6-gui]: Module-level patch path for Qt dialogs: patch('gui.app.QFileDialog.getSaveFileName')
- [Phase 03-distribution-and-packaging]: macOS spec uses --onedir + COLLECT + BUNDLE (not --onefile); onefile+windowed deprecated in PyInstaller 6.x, hard error in v7.0
- [Phase 03-distribution-and-packaging]: pathex=[src_path] mandatory in DocTools.spec: sys.path.insert in main.py is runtime-only; PyInstaller static analysis cannot see it without pathex
- [Phase 03-distribution-and-packaging]: build-backend changed from setuptools.backends.legacy:build to setuptools.build_meta — legacy path not importable in uv build isolation
- [Phase 03-distribution-and-packaging]: CI workflow triggers on release branch push (not tags) with build-N versioning for iterative testing
- [Phase 03-distribution-and-packaging]: No code signing in CI workflow: v1 uses right-click workaround (macOS) and More info → Run anyway (Windows); EV certificate deferred to v2

### Pending Todos

None yet.

### Blockers/Concerns

- Phase 1: Style-based superscript detection via `styles.xml` (FootnoteReference character style) needs real-Word document verification before finalizing FieldExtractor
- Phase 1: GB/T 7714 convention for exactly two consecutive citations ([1,2] vs [1-2]) should be confirmed against target journal guidelines
- Phase 3: macOS notarization requires Apple Developer Program ($99/year) — document right-click workaround if unavailable at release time

## Session Continuity

Last session: 2026-03-18T18:18:19.092Z
Stopped at: Completed 03-distribution-and-packaging-03-02-PLAN.md (checkpoint: awaiting CI run verification)
Resume file: None

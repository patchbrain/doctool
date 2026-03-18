---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: planning
stopped_at: Completed 01-core-xml-processing-engine-01-PLAN.md
last_updated: "2026-03-18T03:37:06.903Z"
last_activity: 2026-03-18 — Roadmap created
progress:
  total_phases: 3
  completed_phases: 0
  total_plans: 4
  completed_plans: 1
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

### Pending Todos

None yet.

### Blockers/Concerns

- Phase 1: Style-based superscript detection via `styles.xml` (FootnoteReference character style) needs real-Word document verification before finalizing FieldExtractor
- Phase 1: GB/T 7714 convention for exactly two consecutive citations ([1,2] vs [1-2]) should be confirmed against target journal guidelines
- Phase 3: macOS notarization requires Apple Developer Program ($99/year) — document right-click workaround if unavailable at release time

## Session Continuity

Last session: 2026-03-18T03:37:06.902Z
Stopped at: Completed 01-core-xml-processing-engine-01-PLAN.md
Resume file: None

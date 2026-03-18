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

Progress: [░░░░░░░░░░] 0%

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

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- Stack: Python 3.12 + PySide6 6.7.x + lxml 5.x + PyInstaller 6.x (verify versions against live PyPI before starting)
- Architecture: Two-layer design — stateless processing core (no Qt) + PySide6 GUI (no lxml); communicate via plain data classes
- Build order: Processor core before GUI; extraction before grouping before mutation; packaging last

### Pending Todos

None yet.

### Blockers/Concerns

- Phase 1: Style-based superscript detection via `styles.xml` (FootnoteReference character style) needs real-Word document verification before finalizing FieldExtractor
- Phase 1: GB/T 7714 convention for exactly two consecutive citations ([1,2] vs [1-2]) should be confirmed against target journal guidelines
- Phase 3: macOS notarization requires Apple Developer Program ($99/year) — document right-click workaround if unavailable at release time

## Session Continuity

Last session: 2026-03-18
Stopped at: Roadmap created, ready to begin planning Phase 1
Resume file: None

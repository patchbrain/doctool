# Roadmap: doc-tools

## Overview

Build a cross-platform desktop tool that merges consecutive Word cross-reference superscripts into GB/T 7714-compliant citation ranges. The work follows a strict dependency chain: the XML processing core must be proven correct with tests before the GUI is built on top of it, and packaging comes last when all logic is stable. Three phases, each delivering a verifiable capability.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Core XML Processing Engine** - Tested Python processing core that correctly extracts, groups, formats, and mutates Word REF fields (completed 2026-03-18)
- [x] **Phase 2: PySide6 GUI** - Runnable desktop application with file picker, preview panel, and selective merge workflow (completed 2026-03-18)
- [x] **Phase 3: Distribution and Packaging** - Standalone macOS .app and Windows .exe binaries built via GitHub Actions (completed 2026-03-18)

## Phase Details

### Phase 1: Core XML Processing Engine
**Goal**: Users have a fully tested processor that correctly identifies Word cross-reference superscripts, groups them by structural adjacency, formats merged ranges per GB/T 7714, and writes valid output docx files that Word can open and update fields on
**Depends on**: Nothing (first phase)
**Requirements**: CORE-01, CORE-02, CORE-03, CORE-04, CORE-05, CORE-06, CORE-07, CORE-08
**Success Criteria** (what must be TRUE):
  1. Given a docx with consecutive REF field superscripts `[1][2][3]`, `analyze()` returns a MergeGroup with formatted result `[1-3]`
  2. Given a docx with non-consecutive REF field superscripts `[1][3][5]`, `analyze()` returns a MergeGroup with formatted result `[1,3,5]`
  3. Given a docx with mixed adjacency `[1][2][3][5][6]`, `analyze()` returns a MergeGroup with formatted result `[1-3,5,6]`
  4. After `apply_merges()`, the output docx opens in Word without field errors and REF fields remain updatable
  5. After `apply_merges()`, the original input file is unchanged and a new file is created at the specified output path
**Plans**: 4 plans

Plans:
- [ ] 01-01-PLAN.md — Project scaffold, data models (FieldInfo/MergeGroup), DocxLoader, conftest fixtures
- [ ] 01-02-PLAN.md — FieldExtractor: state machine field detection + style-inherited superscript resolution
- [ ] 01-03-PLAN.md — Grouper (structural adjacency) + Formatter (GB/T 7714 range formatting), TDD
- [ ] 01-04-PLAN.md — Mutator (safe fldChar merge) + wire public analyze()/apply_merges() API + integration tests

### Phase 2: PySide6 GUI
**Goal**: Non-technical users can open the application, load a docx file, review proposed superscript merges, selectively approve or skip individual groups, and save a processed copy without touching the original
**Depends on**: Phase 1
**Requirements**: GUI-01, GUI-02, GUI-03, GUI-04
**Success Criteria** (what must be TRUE):
  1. User can open the application and select a docx file via a file dialog or drag-and-drop
  2. After loading, the application displays a list of detected merge groups showing the before and after for each group
  3. User can check or uncheck individual merge groups to control which ones are applied
  4. After clicking the merge action, a new file is saved and the application shows the output path
**Plans**: 2 plans

Plans:
- [ ] 02-01-PLAN.md — PySide6 + pytest-qt scaffold, MainWindow + AnalyzeWorker, file dialog + drag-drop + preview list + checkbox sync (GUI-01, GUI-02, GUI-03)
- [ ] 02-02-PLAN.md — Merge & Save action (_run_merge, post-merge guards), main.py entry point, human-verify checkpoint (GUI-04)

### Phase 3: Distribution and Packaging
**Goal**: End users on macOS and Windows 11 can download and run the tool without installing Python or any other dependency
**Depends on**: Phase 2
**Requirements**: DIST-01, DIST-02
**Success Criteria** (what must be TRUE):
  1. On macOS, the .app bundle launches and completes a full merge workflow without any Python installation
  2. On Windows 11, the .exe launches and completes a full merge workflow without any Python installation
  3. GitHub Actions produces both platform binaries from a single push to the release branch
**Plans**: 2 plans

Plans:
- [ ] 03-01-PLAN.md — PyInstaller dev deps, --smoke-test branch in main.py, DocTools.spec (macOS onedir+BUNDLE, Windows onefile), local build verification (DIST-01, DIST-02)
- [ ] 03-02-PLAN.md — GitHub Actions release.yml: parallel macOS+Windows build jobs, DMG creation, smoke tests, artifact upload, gh release create (DIST-01, DIST-02)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Core XML Processing Engine | 4/4 | Complete    | 2026-03-18 |
| 2. PySide6 GUI | 2/2 | Complete    | 2026-03-18 |
| 3. Distribution and Packaging | 2/2 | Complete   | 2026-03-18 |

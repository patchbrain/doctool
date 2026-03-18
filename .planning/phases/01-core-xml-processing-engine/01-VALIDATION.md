---
phase: 1
slug: core-xml-processing-engine
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-18
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 |
| **Config file** | `pyproject.toml` — Wave 0 installs |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 0 | CORE-01 | unit | `pytest tests/test_models.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 0 | CORE-01 | unit | `pytest tests/test_loader.py -x -q` | ❌ W0 | ⬜ pending |
| 1-02-01 | 02 | 1 | CORE-01 | unit | `pytest tests/test_extractor.py -x -q` | ❌ W0 | ⬜ pending |
| 1-02-02 | 02 | 1 | CORE-01 | unit | `pytest tests/test_extractor.py::test_style_map -x -q` | ❌ W0 | ⬜ pending |
| 1-03-01 | 03 | 2 | CORE-02,CORE-03,CORE-04,CORE-05 | unit | `pytest tests/test_grouper.py -x -q` | ❌ W0 | ⬜ pending |
| 1-03-02 | 03 | 2 | CORE-02,CORE-03,CORE-04 | unit | `pytest tests/test_formatter.py -x -q` | ❌ W0 | ⬜ pending |
| 1-04-01 | 04 | 3 | CORE-06,CORE-07,CORE-08 | integration | `pytest tests/test_mutator.py -x -q` | ❌ W0 | ⬜ pending |
| 1-04-02 | 04 | 3 | CORE-01~08 | integration | `pytest tests/test_processor.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/__init__.py` — empty init
- [ ] `tests/conftest.py` — shared fixtures (minimal docx XML builders, docx file factory)
- [ ] `tests/test_models.py` — stubs for FieldUnit, MergeGroup data classes
- [ ] `tests/test_loader.py` — stubs for DocxLoader (load + save round-trip)
- [ ] `tests/test_extractor.py` — stubs for FieldExtractor (field detection, style map)
- [ ] `tests/test_grouper.py` — stubs for Grouper (adjacency detection, group formation)
- [ ] `tests/test_formatter.py` — stubs for Formatter (GB/T 7714 consecutive/comma/mixed)
- [ ] `tests/test_mutator.py` — stubs for Mutator (safe field merge, fldChar triad integrity)
- [ ] `tests/test_processor.py` — stubs for Processor public API (analyze, apply_merges)
- [ ] `pyproject.toml` — project config with pytest and dependencies

*All test files start as stubs (failing `assert False` or `pass`) — filled in as implementation progresses.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Output docx opens without field errors in Word | CORE-06 | Requires actual Word application | Open output.docx in Word, press Ctrl+A then F9, verify no field error dialog |
| REF fields remain updatable after merge | CORE-06 | Requires Word's field update mechanism | In Word, right-click merged reference → "Update Field", verify updates correctly |
| Superscript style preserved visually | CORE-07 | Rendering is visual | Open output.docx in Word, verify merged citation appears as superscript |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

---
phase: 3
slug: distribution-and-packaging
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-19
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 (spec file tests) + CI binary smoke tests |
| **Config file** | `pyproject.toml` (existing) |
| **Quick run command** | `pytest tests/ -x -q` (existing suite) |
| **Full suite command** | `pytest tests/ -v` |
| **Binary smoke test** | `dist/DocTools/DocTools --smoke-test` (macOS) / `dist\DocTools\DocTools.exe --smoke-test` (Windows) |
| **Estimated runtime** | ~3 seconds (unit) + ~120 seconds (PyInstaller build) |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After PyInstaller build:** Run binary smoke test
- **After every plan wave:** Run full suite + smoke test
- **Before `/gsd:verify-work`:** Full suite green + smoke tests pass on both platforms
- **Max feedback latency:** 10 seconds (unit) / 120 seconds (build)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 03-01 | 1 | DIST-01, DIST-02 | unit | `pytest tests/ -x -q` | ✅ | ⬜ pending |
| 3-01-02 | 03-01 | 1 | DIST-01, DIST-02 | build | `uv run pyinstaller DocTools.spec` exits 0 | ❌ W0 | ⬜ pending |
| 3-01-03 | 03-01 | 1 | DIST-01 | smoke | `dist/DocTools/DocTools --smoke-test` exits 0 | ❌ W0 | ⬜ pending |
| 3-02-01 | 03-02 | 2 | DIST-01, DIST-02 | CI | GitHub Actions workflow runs, artifacts uploaded | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `DocTools.spec` — PyInstaller spec file (created in Plan 03-01 Task 1)
- [ ] `main.py` smoke-test branch (`--smoke-test` flag, already exists — needs flag added)
- [ ] `.github/workflows/release.yml` — CI workflow (created in Plan 03-02)

*No new test files needed — existing suite covers all logic; distribution validation is build/smoke-based.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| macOS .app launches without Python installed | DIST-01 | Requires a machine without Python; CI runner has Python | On a clean macOS machine: double-click DocTools.app, verify window opens |
| Windows .exe launches without Python installed | DIST-02 | Requires Windows machine | On Windows 11 without Python: double-click DocTools.exe, verify window opens |
| Full merge workflow end-to-end in binary | DIST-01, DIST-02 | GUI interaction | Open .docx, preview groups, merge & save, verify output file created |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency acceptable (build is slow by nature)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

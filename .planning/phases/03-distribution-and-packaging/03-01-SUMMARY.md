---
phase: 03-distribution-and-packaging
plan: 01
subsystem: infra
tags: [pyinstaller, packaging, macos, windows, distribution, uv]

# Dependency graph
requires:
  - phase: 02-pyside6-gui
    provides: "PySide6 GUI app with MainWindow, processor integration"
provides:
  - "DocTools.spec: platform-split PyInstaller spec for macOS onedir+BUNDLE and Windows onefile EXE"
  - "main.py --smoke-test flag: headless import validation for CI use"
  - "pyinstaller==6.19.0 and pyinstaller-hooks-contrib==2026.3 in dev deps"
  - "dist/DocTools.app: locally verified macOS .app bundle"
affects: [03-distribution-and-packaging-02, github-actions, ci-cd]

# Tech tracking
tech-stack:
  added: ["pyinstaller==6.19.0", "pyinstaller-hooks-contrib==2026.3"]
  patterns:
    - "Platform-split spec: sys.platform == 'darwin' selects onedir+BUNDLE (macOS) vs onefile EXE (Windows)"
    - "pathex=[src_path] resolves src/ layout for PyInstaller static analysis (mandatory for this repo structure)"
    - "--smoke-test early-exit: headless import validation without opening Qt window"

key-files:
  created:
    - DocTools.spec
    - .gitignore
    - uv.lock
  modified:
    - pyproject.toml
    - main.py

key-decisions:
  - "macOS uses --onedir + COLLECT + BUNDLE (not --onefile); onefile+windowed is deprecated in PyInstaller 6.x and will error in v7.0"
  - "Windows uses --onefile EXE (single file is Windows user expectation; ~2-3s %TEMP% extraction acceptable)"
  - "pathex=[src_path] is mandatory: main.py's sys.path.insert is a runtime-only operation that PyInstaller static analysis cannot see"
  - "No icon= in spec for v1 (no assets/icon.icns or assets/icon.ico yet; deferred to v2)"
  - "build-backend changed from setuptools.backends.legacy:build to setuptools.build_meta (Rule 3: legacy backend not importable in uv build isolation)"
  - "hiddenimports includes lxml._elementpath and lxml.etree as belt-and-suspenders alongside pyinstaller-hooks-contrib lxml hook"

patterns-established:
  - "PyInstaller spec pattern: platform-split at top level using sys.platform == 'darwin'"
  - "Smoke-test pattern: --smoke-test flag in main.py exercises full import graph without GUI; used by CI after binary build"

requirements-completed: [DIST-01, DIST-02]

# Metrics
duration: 34min
completed: 2026-03-19
---

# Phase 3 Plan 01: PyInstaller Build Foundation Summary

**PyInstaller 6.19.0 spec with platform-split macOS onedir+BUNDLE / Windows onefile EXE, pathex src/ layout fix, and --smoke-test binary validation flag**

## Performance

- **Duration:** 34 min
- **Started:** 2026-03-18T17:38:11Z
- **Completed:** 2026-03-19T00:12:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- DocTools.spec created with platform-split logic: macOS builds a .app bundle via onedir+COLLECT+BUNDLE; Windows builds a single DocTools.exe via onefile; pathex=[src_path] ensures PyInstaller finds gui and processor packages in src/ layout
- main.py extended with --smoke-test early-exit: imports processor.analyze, processor.apply_merges, gui.app.MainWindow without opening a Qt window, prints "smoke-test: imports OK", exits 0; used by CI after binary builds
- Local macOS build verified end-to-end: uv run pyinstaller DocTools.spec produced dist/DocTools.app, binary --smoke-test passed, 71 tests still pass

## Task Commits

Each task was committed atomically:

1. **Task 1: Add PyInstaller dev dependencies** - `5f3b0b7` (chore)
2. **Task 2: Add --smoke-test branch to main.py** - `a0f9cba` (feat)
3. **Task 3: Create DocTools.spec and verify local build** - `f86d78f` (feat)

## Files Created/Modified

- `DocTools.spec` - Platform-split PyInstaller spec; macOS onedir+BUNDLE, Windows onefile EXE; pathex=[src_path] mandatory for src/ layout
- `main.py` - Added --smoke-test early-exit branch with full import validation
- `pyproject.toml` - Added pyinstaller==6.19.0 and pyinstaller-hooks-contrib==2026.3 to dev deps; fixed build-backend
- `uv.lock` - Reproducible dependency lockfile
- `.gitignore` - Excludes build/, dist/, __pycache__, egg-info (new file)

## Decisions Made

- **macOS onedir+BUNDLE not onefile:** PyInstaller 6.x deprecated --onefile for windowed GUI apps (WINDOWED_ONEFILE_DEPRECATION); becomes hard error in v7.0. Using onedir+COLLECT+BUNDLE is the correct macOS app bundle pattern.
- **pathex is mandatory:** The `sys.path.insert(0, str(Path(__file__).parent / "src"))` in main.py is a runtime operation that PyInstaller's static analyzer never sees. Without `pathex=[src_path]`, the build would produce a binary that crashes with "No module named 'gui'" at launch.
- **build-backend fixed (Rule 3):** `setuptools.backends.legacy:build` not importable in uv build isolation environment; replaced with `setuptools.build_meta` which is the stable standard.
- **No icon for v1:** Deferred to v2 to avoid blocking. Default Python icon acceptable for initial distribution.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Fixed pyproject.toml build-backend incompatible with uv**

- **Found during:** Task 1 (Add PyInstaller dev dependencies)
- **Issue:** `build-backend = "setuptools.backends.legacy:build"` raised `ModuleNotFoundError: No module named 'setuptools.backends'` when uv tried to build the project in an isolated environment. `uv run` was completely blocked.
- **Fix:** Changed build-backend to `setuptools.build_meta` (the standard setuptools PEP 517 backend)
- **Files modified:** `pyproject.toml`
- **Verification:** `uv run pyinstaller --version` outputs `6.19.0` without error
- **Committed in:** `5f3b0b7` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Fix necessary for uv run to work at all. setuptools.build_meta is the documented standard backend; the original value was a private/experimental API path.

## Issues Encountered

- PySide6 download during first `uv run` was slow (~400 MB: pyside6-essentials 101MB + pyside6-addons 308MB); uv cached after first download, subsequent runs are fast.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- DocTools.spec is complete and Windows-ready; GitHub Actions CI (Plan 03-02) can use the spec directly on Windows runners
- macOS .app bundle is locally verified; CI will build it on macOS runners
- --smoke-test flag enables automated binary validation in CI without requiring display/GUI
- No blockers for Plan 03-02 (GitHub Actions release workflow)

---
*Phase: 03-distribution-and-packaging*
*Completed: 2026-03-19*

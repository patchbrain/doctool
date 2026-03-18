---
phase: 03-distribution-and-packaging
plan: 02
subsystem: infra
tags: [github-actions, ci-cd, pyinstaller, macos, windows, distribution, release]

# Dependency graph
requires:
  - phase: 03-distribution-and-packaging
    plan: 01
    provides: "DocTools.spec, main.py --smoke-test flag, PyInstaller dev deps"
provides:
  - ".github/workflows/release.yml: parallel macOS + Windows CI builds with automated GitHub Release creation"
affects: [github-actions, release-process, dist-artifacts]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Parallel platform jobs: build-macos (macos-latest) and build-windows (windows-latest) run concurrently; release job gates on needs: [build-macos, build-windows]"
    - "gh release create pattern: uses built-in gh CLI on ubuntu-latest runner; attaches both platform artifacts in one command"
    - "xattr -cr pattern: removes macOS quarantine attribute before smoke test so unsigned CI build can launch without Gatekeeper blocking"
    - "build-N versioning: github.run_number as version for branch-triggered builds; swap to github.ref_name for tag-triggered releases"

key-files:
  created:
    - .github/workflows/release.yml
  modified: []

key-decisions:
  - "Trigger on push to release branch (not tag): allows iterative CI testing without creating version tags; version format is build-N"
  - "No code signing in workflow: v1 scope; macOS Gatekeeper workaround documented in release notes; Windows SmartScreen workaround documented"
  - "release job runs on ubuntu-latest: gh CLI available; no platform-specific tools needed for release creation"
  - "uv sync --extra dev installs pyinstaller from dev optional-dependencies: same command on both platforms"
  - "retention-days: 30 on artifacts: keeps build artifacts accessible for 30 days without permanent storage cost"

patterns-established:
  - "GitHub Actions parallel build pattern: two platform-native build jobs + one aggregation/release job; standard for cross-platform binary distribution"

requirements-completed: [DIST-01, DIST-02]

# Metrics
duration: 1min
completed: 2026-03-19
---

# Phase 3 Plan 02: GitHub Actions Release CI Summary

**Parallel macOS + Windows GitHub Actions workflow using native runners, uv+PyInstaller builds, hdiutil DMG creation, and automated gh release create with both platform artifacts**

## Performance

- **Duration:** 1 min
- **Started:** 2026-03-18T18:15:28Z
- **Completed:** 2026-03-19T00:16:56Z
- **Tasks:** 1 (+ 1 checkpoint awaiting human verification)
- **Files modified:** 1

## Accomplishments

- `.github/workflows/release.yml` created with three-job structure: build-macos (macos-latest), build-windows (windows-latest), release (ubuntu-latest; gated on both build jobs)
- macOS job: checkout, setup-uv, `uv sync --extra dev`, `uv run pyinstaller DocTools.spec --noconfirm`, `hdiutil create` DMG, `xattr -cr` + `--smoke-test`, upload-artifact@v4
- Windows job: checkout, setup-uv, `uv sync --extra dev`, `uv run pyinstaller DocTools.spec --noconfirm`, `dist\DocTools.exe --smoke-test`, upload-artifact@v4
- Release job: downloads both artifacts to `release-assets/`, creates GitHub Release with `gh release create` attaching `DocTools-macOS.dmg` and `DocTools.exe`, includes first-launch instructions in release notes
- No code signing steps anywhere; workflow triggers on push to `release` branch and `workflow_dispatch`

## Task Commits

Each task was committed atomically:

1. **Task 1: Create .github/workflows/release.yml** - `60e1331` (feat)

## Files Created/Modified

- `.github/workflows/release.yml` - Three-job CI workflow: parallel macOS + Windows builds, hdiutil DMG, smoke tests, artifact uploads, automated GitHub Release

## Decisions Made

- **Trigger on release branch not tags:** Allows iterative CI testing during development without creating version tags; build-N versioning is traceable to run numbers
- **No code signing:** v1 scope; macOS right-click workaround and Windows SmartScreen workaround documented directly in release notes
- **ubuntu-latest for release job:** Lightweight runner sufficient for gh CLI operations; no platform tools needed
- **build-N version format:** `build-${{ github.run_number }}` provides unique, monotonically increasing identifiers for branch-triggered builds

## Deviations from Plan

None - plan executed exactly as written.

## User Setup Required

To trigger CI:
1. Push to the `release` branch: `git push origin main:release`
2. Or trigger manually: GitHub Actions tab → Build and Release → Run workflow

Expected outcome: Both platform jobs run in parallel, then the release job creates a GitHub Release with `DocTools-macOS.dmg` and `DocTools.exe` attached.

First-launch warnings (expected, not CI failures):
- macOS: Gatekeeper blocks unsigned .app → right-click → Open
- Windows: SmartScreen blocks unsigned .exe → More info → Run anyway

## Next Phase Readiness

- Phase 3 distribution pipeline complete
- CI workflow ready to trigger from the `release` branch
- Both platform binary artifacts will be produced and attached to GitHub Releases automatically
- Code signing deferred to v2 (requires Apple Developer Program + EV certificate)

---
*Phase: 03-distribution-and-packaging*
*Completed: 2026-03-19*

## Self-Check: PASSED

- FOUND: `.github/workflows/release.yml`
- FOUND: commit `60e1331` (feat(03-02): add GitHub Actions CI workflow)
- FOUND: `03-02-SUMMARY.md`

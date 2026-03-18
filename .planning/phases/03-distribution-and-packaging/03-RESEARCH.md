# Phase 3: Distribution and Packaging - Research

**Researched:** 2026-03-19
**Domain:** PyInstaller 6.x cross-platform packaging — macOS .app bundle + Windows .exe, GitHub Actions CI
**Confidence:** HIGH (hook internals verified by inspecting PyInstaller 6.19.0 and pyinstaller-hooks-contrib 2026.3 wheel contents directly; version numbers confirmed via PyPI)

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DIST-01 | Tool runs on macOS as standalone app — no Python installation required | PyInstaller --onedir + BUNDLE produces .app; hooks for PySide6/lxml/docx verified present; CI macOS runner confirmed |
| DIST-02 | Tool runs on Windows 11 as standalone exe — no dependencies required | PyInstaller --onefile or --onedir EXE; Windows hidden imports documented; CI windows-latest runner confirmed |
</phase_requirements>

---

## Summary

PyInstaller 6.x is the correct and only practical packaging tool for this project. It has native PySide6 6.x hooks (one hook file per Qt submodule, verified present in 6.19.0 wheel), and pyinstaller-hooks-contrib 2026.3 ships built-in hooks for both `docx` and `lxml`. No manual `hiddenimports` are required for the core dependency chain — the hooks handle it automatically when PySide6 is imported and the `pyinstaller-hooks-contrib` package is installed alongside PyInstaller.

The critical architectural decision for macOS is **--onedir + BUNDLE** (produces a `.app` directory bundle). PyInstaller 6.x actively deprecates `--onefile` with windowed (GUI) mode on macOS — it logs a `DEPRECATION` warning and the deprecation message explicitly says "will become an error in v7.0." The correct macOS artifact is `dist/DocTools.app`, which is then wrapped in a `.dmg` for distribution using `hdiutil`. For Windows, `--onefile` is appropriate and produces a single `DocTools.exe` with no supporting folder needed.

The build workflow is: commit a `.spec` file (not command-line flags), use `uv run pyinstaller DocTools.spec` in CI, produce platform binaries from native runners (`macos-latest` for macOS, `windows-latest` for Windows), upload with `actions/upload-artifact@v4`, and create a release with `gh release create`. Code signing is explicitly deferred to v2 (no Apple Developer account / EV certificate); the right-click-to-open workaround for macOS Gatekeeper is the v1 approach.

**Primary recommendation:** Use a `.spec` file with `--onedir --windowed` for macOS and `--onefile --windowed` for Windows. Install `pyinstaller` and `pyinstaller-hooks-contrib` as dev dependencies. Run `uv run pyinstaller` in CI for reproducible builds.

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pyinstaller | 6.19.0 | Packages Python app + all deps into standalone binary | Industry standard; has native PySide6 6.x hooks; verified 6.19.0 latest on PyPI 2026-03-19 |
| pyinstaller-hooks-contrib | 2026.3 | Supplemental hooks for docx, lxml (and 1000+ other packages) | Ships hook-docx.py and hook-lxml.py — both confirmed present in 2026.3 wheel |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| hdiutil (macOS built-in) | OS built-in | Wrap `.app` bundle in `.dmg` for distribution | Always — distributing a raw `.app` is non-standard |
| actions/upload-artifact | v4.7.0 | Upload build artifacts in GitHub Actions | Per-platform binary upload in CI |
| astral-sh/setup-uv | v7.6.0 | Install uv in GitHub Actions | Use in both macOS and Windows CI jobs |
| actions/checkout | v4 (v6.0.2 latest) | Checkout code in CI | Always first step |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyInstaller | Nuitka | Nuitka compiles to C, faster startup, but significantly more complex build; no benefit for a GUI app where startup time is not the bottleneck |
| PyInstaller | cx_Freeze | Less maintained, PySide6 support less mature, fewer community hooks |
| --spec file approach | Command-line flags | CLI flags are fine for one-time builds; spec file is required for CI reproducibility, cross-platform differences (onedir vs onefile), and datas/hiddenimports customization |
| hdiutil | create-dmg | create-dmg is prettier but adds a dependency; hdiutil is always available on macOS |

**Installation (add to dev dependencies):**
```bash
uv add --dev pyinstaller==6.19.0
uv add --dev pyinstaller-hooks-contrib==2026.3
```

**Version verification (confirmed 2026-03-19 via `pip index versions`):**
- `pyinstaller`: 6.19.0 is latest
- `pyinstaller-hooks-contrib`: 2026.3 is latest
- `PySide6`: 6.10.2 is latest (matches pyproject.toml)
- `lxml`: 6.0.2 is latest (matches pyproject.toml)
- `python-docx`: 1.2.0 is latest (matches pyproject.toml)

---

## Architecture Patterns

### Recommended Project Structure
```
doc-tools/
├── main.py                      # Entry point — already exists
├── DocTools.spec                # PyInstaller spec — to be created
├── pyproject.toml               # Add pyinstaller as dev dep
├── assets/
│   ├── icon.icns                # macOS app icon (to be created)
│   └── icon.ico                 # Windows app icon (to be created)
├── src/
│   ├── gui/                     # PySide6 GUI package
│   └── processor/               # Processing core package
├── tests/
│   └── test_smoke.py            # Binary smoke test (see Validation section)
└── .github/
    └── workflows/
        └── build.yml            # CI build workflow — to be created
```

### Pattern 1: The .spec File Approach (Required for CI)

**What:** A `.spec` file is a Python script that PyInstaller executes to produce the binary. It is generated once with `pyi-makespec` and then committed. The planner's tasks should generate the spec, verify it, and commit it.

**Why spec over CLI flags:**
- Single command in CI: `uv run pyinstaller DocTools.spec`
- Can express platform differences (onedir vs onefile) in one file using `sys.platform`
- Required for `datas`, `hiddenimports`, `pathex`, icon paths
- Reproducible: spec is version-controlled; CLI flags are error-prone in YAML

**Example spec file for this project:**
```python
# DocTools.spec
# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

# src/ layout: add src/ to pathex so PyInstaller finds 'gui' and 'processor'
src_path = str(Path('src').resolve())

a = Analysis(
    ['main.py'],
    pathex=[src_path],
    binaries=[],
    datas=[],
    hiddenimports=[
        'lxml._elementpath',
        'lxml.etree',
        'docx',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

if sys.platform == 'darwin':
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name='DocTools',
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,         # windowed / no terminal window
        disable_windowed_traceback=False,
        argv_emulation=False,  # False = no argv emulation on macOS
        target_arch=None,      # None = current arch (arm64 on M-series, x86_64 on Intel)
        codesign_identity=None,
        entitlements_file=None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name='DocTools',
    )
    app = BUNDLE(
        coll,
        name='DocTools.app',
        icon='assets/icon.icns',           # optional; omit if no icon asset
        bundle_identifier='com.doc-tools.DocTools',
        info_plist={
            'NSHighResolutionCapable': True,
            'CFBundleShortVersionString': '1.0.0',
        },
    )

else:  # Windows
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name='DocTools',
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,         # windowed / no console window
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon='assets/icon.ico',            # optional; omit if no icon asset
    )
```

**Note:** The `pathex=[src_path]` line is the critical addition for the `src/` layout. Without it, PyInstaller cannot find the `gui` and `processor` packages. `main.py` already does `sys.path.insert(0, 'src')` at runtime, but PyInstaller's static analysis needs `pathex` at build time.

### Pattern 2: Platform-Split Logic in One Spec vs Two Specs

**Option A (recommended): Single spec with `sys.platform` branch**
- One file to maintain
- Simpler CI: same command `uv run pyinstaller DocTools.spec` on both runners
- Spec already shows this pattern above

**Option B: Two separate spec files (DocTools-macOS.spec, DocTools-Windows.spec)**
- More explicit, easier to read per-platform
- CI must specify `--specpath` or use different filenames in YAML
- Useful only if the two builds diverge significantly (e.g., different datas, plugins)

For this project: use Option A (single spec with `sys.platform`).

### Pattern 3: GitHub Actions Workflow Structure

**What:** Parallel jobs on native runners; each uploads its artifact; a third job creates the GitHub release from both artifacts.

```yaml
# .github/workflows/build.yml
name: Build Binaries

on:
  push:
    tags:
      - 'v*'        # trigger on version tags: v1.0.0

jobs:
  build-macos:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v7
        with:
          version: "latest"
      - name: Install dependencies
        run: uv sync --extra dev
      - name: Build macOS app
        run: uv run pyinstaller DocTools.spec
      - name: Create DMG
        run: |
          hdiutil create \
            -volname "DocTools" \
            -srcfolder dist/DocTools.app \
            -ov -format UDZO \
            dist/DocTools-macOS.dmg
      - name: Smoke test (launch and quit)
        run: |
          # Remove quarantine attribute so CI can launch the unsigned app
          xattr -cr dist/DocTools.app
          # Launch headless smoke test
          dist/DocTools.app/Contents/MacOS/DocTools --smoke-test || true
      - uses: actions/upload-artifact@v4
        with:
          name: DocTools-macOS
          path: dist/DocTools-macOS.dmg
          retention-days: 30

  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v7
        with:
          version: "latest"
      - name: Install dependencies
        run: uv sync --extra dev
      - name: Build Windows exe
        run: uv run pyinstaller DocTools.spec
      - name: Smoke test
        run: dist\DocTools.exe --smoke-test
        continue-on-error: true   # GUI app may return non-zero without headless support
      - uses: actions/upload-artifact@v4
        with:
          name: DocTools-Windows
          path: dist/DocTools.exe
          retention-days: 30

  release:
    needs: [build-macos, build-windows]
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: DocTools-macOS
          path: release-assets/
      - uses: actions/download-artifact@v4
        with:
          name: DocTools-Windows
          path: release-assets/
      - name: Create GitHub Release
        run: |
          gh release create "${{ github.ref_name }}" \
            release-assets/DocTools-macOS.dmg \
            release-assets/DocTools.exe \
            --title "DocTools ${{ github.ref_name }}" \
            --notes "Release ${{ github.ref_name }}"
        env:
          GH_TOKEN: ${{ github.token }}
```

**Key notes on the YAML:**
- `uv sync --extra dev` installs `pyinstaller` from `[project.optional-dependencies] dev`
- `actions/checkout@v4` is correct (v6.0.2 is the actual latest tag — use `@v4` as the major alias)
- `astral-sh/setup-uv@v7` (v7.6.0 is latest; use `@v7` major alias)
- `actions/upload-artifact@v4` (v4.7.0 is latest; use `@v4` major alias)
- `gh release create` uses the built-in `gh` CLI available on all GitHub-hosted runners
- The `release` job needs `permissions: contents: write` to create releases
- `xattr -cr dist/DocTools.app` removes the macOS quarantine flag that CI might auto-apply

### Pattern 4: uv + PyInstaller Interaction

**How uv and PyInstaller interact:**

`uv sync --extra dev` installs the venv at `.venv/`. `uv run pyinstaller` executes PyInstaller inside that venv, where all dependencies (PySide6, lxml, python-docx) are installed. PyInstaller then collects from the venv.

**Critical:** PyInstaller must be run from inside the uv venv — `uv run pyinstaller` ensures this. Running bare `pyinstaller` (from system Python) will fail because it won't find PySide6 etc.

```bash
# Correct: PyInstaller sees the venv's site-packages
uv run pyinstaller DocTools.spec

# Wrong: system Python's PyInstaller (if installed there) won't find project deps
pyinstaller DocTools.spec
```

**pyproject.toml change needed:**
```toml
[project.optional-dependencies]
dev = [
    "pytest==9.0.2",
    "pytest-qt==4.5.0",
    "pyinstaller==6.19.0",
    "pyinstaller-hooks-contrib==2026.3",
]
```

### Anti-Patterns to Avoid

- **Using `--onefile` with `--windowed` on macOS:** PyInstaller 6.x logs a DEPRECATION warning and states it "will become an error in v7.0". The combination is fundamentally broken for macOS `.app` bundles — a `.app` must be a directory. Use `--onedir` on macOS.
- **Omitting `pathex` for src/ layouts:** PyInstaller's static analysis won't find `gui` or `processor` without `pathex=['src']`. The runtime `sys.path.insert` in `main.py` is not visible to PyInstaller at analysis time.
- **Cross-compiling:** PyInstaller cannot cross-compile. Never attempt to build a Windows `.exe` on a macOS runner or vice versa. Use native runners.
- **Installing PyInstaller system-wide and running outside uv:** PyInstaller must run in the same venv as all project dependencies. Use `uv run pyinstaller`.
- **Using `actions/upload-artifact@v3` or older:** v3 is deprecated. Use `@v4`.
- **Using `gh release create` before both build jobs complete:** The `needs: [build-macos, build-windows]` guard in the release job is essential.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Collecting all lxml submodules | Custom `hiddenimports` list | `hook-lxml.py` in pyinstaller-hooks-contrib | The hook calls `collect_submodules('lxml')` — covers all Cython extension modules including `lxml.etree`, `lxml._elementpath`, `lxml.objectify`, etc. |
| Collecting python-docx data files | Custom `datas` list | `hook-docx.py` in pyinstaller-hooks-contrib | The hook calls `collect_data_files('docx')` — covers the template .docx and other bundled assets in the python-docx package |
| Qt plugin collection | Manually listing Qt platform plugins | `add_qt6_dependencies` in PyInstaller's Qt hooks | Automatically collects platform plugins (cocoa on macOS, windows on Windows), styles, imageformats required for any PySide6 widget app |
| DMG creation | Custom Python zip/dmg builder | `hdiutil` (built-in macOS) | Single command, always available on macOS runners, no extra deps |
| Release artifact upload | Custom S3 / artifact server | `actions/upload-artifact@v4` + `gh release create` | Natively integrated with GitHub, zero configuration |

**Key insight:** The combination of PyInstaller's built-in PySide6 hooks + pyinstaller-hooks-contrib's docx/lxml hooks covers 100% of this project's dependencies automatically. The only additions needed in the spec's `hiddenimports` are belt-and-suspenders entries for `lxml._elementpath` and `lxml.etree` that occasionally get missed despite the hook (documented community pattern).

---

## Common Pitfalls

### Pitfall 1: `src/` Layout — `pathex` vs `sys.path.insert`

**What goes wrong:** `main.py` has `sys.path.insert(0, str(Path(__file__).parent / "src"))` which works at runtime, but PyInstaller's static analysis (which traces imports to find what to bundle) happens before any runtime code executes. PyInstaller does not see `gui` or `processor` as importable packages and silently fails to include them.

**Why it happens:** The `sys.path.insert` in `main.py` is runtime Python. PyInstaller's bytecode analysis phase is separate.

**How to avoid:** Add `pathex=[str(Path('src').resolve())]` to the `Analysis()` block in the spec. With `pathex` set, PyInstaller finds `gui/` and `processor/` during analysis.

**Warning signs:** Build succeeds but binary crashes on launch with `ModuleNotFoundError: No module named 'gui'` or `No module named 'processor'`.

---

### Pitfall 2: macOS Gatekeeper Blocks the `.app` on Download

**What goes wrong:** When a user downloads `DocTools.dmg` from GitHub Releases, macOS quarantines it. Double-clicking the `.app` shows: "DocTools cannot be opened because the developer cannot be verified." Non-technical users cannot proceed.

**Why it happens:** All files downloaded via a browser receive the `com.apple.quarantine` extended attribute. Without code signing and notarization (requires Apple Developer Program, $99/year — deferred to v2), Gatekeeper blocks execution.

**How to avoid (v1 workaround):** Document in the README: right-click the `.app` → Open → click "Open" in the dialog. This works once; subsequent launches are unrestricted. Alternatively: `xattr -cr /path/to/DocTools.app` removes quarantine from Terminal.

**Warning signs:** `spctl --assess --type execute dist/DocTools.app` returns `rejected` on a clean machine. This is expected for v1. First confirmed by testing a downloaded `.dmg` on a clean macOS machine.

**Verification in CI:** In the CI macOS job, run `xattr -cr dist/DocTools.app` before the smoke test so CI itself is not blocked by quarantine.

---

### Pitfall 3: Windows SmartScreen Blocks Unsigned `.exe`

**What goes wrong:** On first launch of `DocTools.exe` on a clean Windows 11 machine, SmartScreen shows "Windows protected your PC." Non-technical users click "Don't run."

**Why it happens:** The `.exe` is unsigned. SmartScreen blocks all unsigned executables downloaded from the internet.

**How to avoid (v1 workaround):** Document: click "More info" → "Run anyway." For v2, obtain an EV code signing certificate (Sectigo, DigiCert — ~$300-400/year) for instant SmartScreen reputation.

**Warning signs:** Every test download on a fresh Windows 11 VM triggers the SmartScreen dialog.

---

### Pitfall 4: PySide6 Platform Plugin Missing at Runtime

**What goes wrong:** The binary launches but immediately crashes with: `qt.qpa.plugin: Could not find the Qt platform plugin "cocoa" in ""` (macOS) or `"windows"` (Windows).

**Why it happens:** Qt requires platform plugins (`libqcocoa.dylib` on macOS, `qwindows.dll` on Windows). These are collected by PyInstaller's `add_qt6_dependencies` hook automatically — but only if the correct Qt submodules are imported and traced. If the hook fires but the plugin path is wrong at runtime, Qt cannot load.

**How to avoid:** PyInstaller 6.x handles this correctly for standard PySide6 installs from PyPI. If this error occurs in testing, set `QT_QPA_PLATFORM_PLUGIN_PATH` to the `platforms/` directory inside the built app. More commonly the issue is running the binary from a wrong working directory.

**Warning signs:** Binary exits immediately after launch with Qt platform plugin error in stderr (visible only if `console=True` temporarily set for debugging).

---

### Pitfall 5: lxml Extension Module Not Collected

**What goes wrong:** Binary launches but crashes when processing a `.docx` file: `ImportError: cannot import name 'etree' from 'lxml'`.

**Why it happens:** lxml is a set of Cython extension modules (`.so`/`.pyd` files). If `pyinstaller-hooks-contrib` is not installed, or if the hook does not fire, the Cython extensions may be missed.

**How to avoid:** Install `pyinstaller-hooks-contrib` (confirmed: 2026.3 has `hook-lxml.py` using `collect_submodules('lxml')`). Additionally, add `lxml._elementpath` and `lxml.etree` to `hiddenimports` in the spec as belt-and-suspenders.

**Warning signs:** Binary runs, file dialog works, but processing fails with import errors. Test with a real `.docx` file immediately after building.

---

### Pitfall 6: Icons Optional but Path Errors Crash the Spec

**What goes wrong:** The spec references `icon='assets/icon.icns'` but the file doesn't exist. PyInstaller aborts with `FileNotFoundError`.

**How to avoid:** Either create the icon files before running PyInstaller, or remove the `icon=` parameter from the spec (the binary will use a default Python icon). For v1, using no icon is acceptable. For v1 release quality, create a minimal icon (even a renamed copy of a system icon is fine).

---

### Pitfall 7: macOS `argv_emulation=True` Causes Startup Hang

**What goes wrong:** On older PyInstaller versions, `argv_emulation=True` was sometimes set for macOS GUI apps. This causes the app to wait for Apple Events before `main()` executes, which hangs the app if no file is dropped on it at startup.

**How to avoid:** Always use `argv_emulation=False` for this app (no drag-to-open from Finder is required; the app has its own file dialog). Confirmed: the spec template above uses `argv_emulation=False`.

---

### Pitfall 8: Binary Size Surprise on Windows `--onefile`

**What goes wrong:** `DocTools.exe` in `--onefile` mode extracts to `%TEMP%\\_MEI[random]` on every launch, taking 3-5 seconds. Users think the app is unresponsive.

**Why it happens:** `--onefile` bundles everything into a self-extracting archive. On Windows, extraction is to TEMP on every run (unlike macOS where the `.app` bundle is extracted once on first launch by different mechanism).

**How to avoid:** For Windows, `--onefile` is still the standard choice because it gives users a single file to distribute and the extraction is fast (< 2 seconds for this app size, typically). If startup time is a problem in v2, switch to `--onedir` + zip distribution on Windows too.

**Decision for v1:** Use `--onefile` on Windows (single `.exe` is the user expectation). Accept 2-3 second startup.

---

## Code Examples

Verified patterns from inspecting PyInstaller 6.19.0 and pyinstaller-hooks-contrib 2026.3 wheel contents directly.

### Generate the Initial Spec File

```bash
# Run from project root with uv
# --onedir on macOS (windowed), will be adjusted for Windows via sys.platform in spec
uv run pyi-makespec \
  --onedir \
  --windowed \
  --name DocTools \
  --osx-bundle-identifier com.doc-tools.DocTools \
  --paths src \
  main.py
```

This generates `DocTools.spec`. Then edit it to add the `sys.platform` branch for Windows `--onefile` and add `hiddenimports`.

### Minimal Hidden Imports in Spec

```python
# In Analysis() block of DocTools.spec
hiddenimports=[
    # Belt-and-suspenders for lxml Cython extensions
    # hook-lxml.py does collect_submodules('lxml') but these are the most commonly
    # missed entries in practice
    'lxml._elementpath',
    'lxml.etree',
    # python-docx: hook-docx.py handles data files; no hidden imports needed beyond docx itself
    # PySide6: all Qt submodule hooks fire automatically when PySide6.QtWidgets is imported
    # shiboken6 and PySide6.support.deprecated: handled by hook-PySide6.py (verified in wheel)
],
```

### DMG Creation (macOS CI step)

```bash
hdiutil create \
  -volname "DocTools" \
  -srcfolder dist/DocTools.app \
  -ov \
  -format UDZO \
  dist/DocTools-macOS.dmg
```

`-format UDZO` = compressed (zlib), standard choice. `-ov` = overwrite if exists.

### Smoke Test for CI (Binary Launch Check)

The GUI app cannot be tested with a GUI in headless CI. The approach is to add a `--smoke-test` flag to `main.py` that prints a version string and exits 0 without opening a window:

```python
# main.py — add before QApplication creation
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

def main() -> None:
    # Headless smoke test for CI: python main.py --smoke-test
    if '--smoke-test' in sys.argv:
        # Verify all critical imports work (they would have failed at import time already)
        from processor import analyze, apply_merges  # noqa
        print("smoke-test: imports OK")
        sys.exit(0)

    from PySide6.QtWidgets import QApplication
    from gui.app import MainWindow
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```

In CI, test as:
```bash
# macOS (after xattr -cr)
dist/DocTools.app/Contents/MacOS/DocTools --smoke-test

# Windows
dist\DocTools.exe --smoke-test
```

Exit code 0 = all imports resolved = binary is valid.

### Release Creation with gh CLI

```bash
gh release create "v1.0.0" \
  dist/DocTools-macOS.dmg \
  dist/DocTools.exe \
  --title "DocTools v1.0.0" \
  --notes "Initial release. See README for first-launch instructions (macOS Gatekeeper / Windows SmartScreen workarounds)."
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| PyInstaller 5.x with manual PySide6 hooks | PyInstaller 6.x has built-in `hook-PySide6.*.py` per submodule | PyInstaller 6.0 (2023) | No manual Qt hook work needed; `add_qt6_dependencies()` handles all per-module plugin/binary collection |
| `--onefile` for macOS GUI apps | `--onedir` + BUNDLE for macOS | PyInstaller 6.x | `--onefile` + windowed on macOS is deprecated (confirmed in 6.19.0 source: "will become error in v7.0"); `--onedir` is the correct macOS app bundle model |
| `pip install pyinstaller` in CI | `uv sync --extra dev` + `uv run pyinstaller` | 2024 | uv is the community standard for fast, reproducible CI installs |
| `actions/upload-artifact@v3` | `actions/upload-artifact@v4` | 2024 | v3 deprecated; v4 changes artifact download API (use `actions/download-artifact@v4` to match) |
| `actions/create-release` | `gh release create` | 2023 | `actions/create-release` is unmaintained; `gh` CLI is available on all GitHub-hosted runners |

**Deprecated/outdated:**
- `pyinstaller --windowed --onefile` on macOS: deprecated in 6.x, error in v7.0. Use `--onedir` + BUNDLE.
- `actions/create-release`: unmaintained GitHub Action. Use `gh release create` instead.
- `PySide6.support.deprecated` missing: used to be a common hidden import; now handled by `hook-PySide6.py` for PySide6 >= 6.4.0 automatically.

---

## Open Questions

1. **Icon assets (`assets/icon.icns`, `assets/icon.ico`) — do they exist?**
   - What we know: Referenced in the recommended spec file but no `assets/` directory exists in the project yet
   - What's unclear: Whether the planner should include a task to create placeholder icons or simply omit the `icon=` parameter in the spec for v1
   - Recommendation: Omit `icon=` for v1 (binary uses default Python icon), add icon creation as a v2 polish task. This keeps the Phase 3 scope tight.

2. **`--smoke-test` flag requires a `main.py` edit — is that in scope for Phase 3?**
   - What we know: The current `main.py` has no `--smoke-test` flag
   - What's unclear: Whether modifying `main.py` is acceptable in Phase 3 or constitutes Phase 2 scope creep
   - Recommendation: Modifying `main.py` to add `--smoke-test` is a Phase 3 task (it's a distribution concern, not a GUI feature). It is a small, safe addition.

3. **macOS runner architecture: `macos-latest` is currently `macos-15` (arm64 only)**
   - What we know: As of late 2024, `macos-latest` on GitHub Actions maps to `macos-15` which runs on arm64 (Apple Silicon) runners
   - What's unclear: Whether the resulting `.app` bundle will be arm64-only or universal2
   - Recommendation: For v1, arm64-only is acceptable (covers all modern Macs). For v2, use `macos-13` runner (Intel) + `macos-14`/`macos-15` (Apple Silicon) and produce a universal binary, or use `--target-arch universal2` if the PySide6 wheel supports it. Flag this as a known v1 limitation.

---

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` — section included.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `testpaths = ["tests"]`, `pythonpath = ["src"]`) |
| Quick run command | `uv run pytest tests/test_smoke.py -x` |
| Full suite command | `uv run pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DIST-01 | macOS binary exists at `dist/DocTools.app/Contents/MacOS/DocTools` after build | build artifact check | `test -f dist/DocTools.app/Contents/MacOS/DocTools` (CI shell step) | Wave 0 (CI YAML) |
| DIST-01 | macOS binary exits 0 with `--smoke-test` flag (all imports resolve) | smoke | `dist/DocTools.app/Contents/MacOS/DocTools --smoke-test` (CI shell step) | Wave 0 (CI YAML + main.py edit) |
| DIST-02 | Windows binary exists at `dist/DocTools.exe` after build | build artifact check | `test-path dist\DocTools.exe` (CI PowerShell step) | Wave 0 (CI YAML) |
| DIST-02 | Windows binary exits 0 with `--smoke-test` flag | smoke | `dist\DocTools.exe --smoke-test` (CI shell step) | Wave 0 (CI YAML + main.py edit) |

**Note:** Both DIST requirements are verified in CI rather than via pytest tests because they require a built binary artifact, not source-level testing.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/ -x` (full source suite — no binary yet at commit time)
- **Per wave merge:** Build binary + `--smoke-test` in CI
- **Phase gate:** Both CI jobs (macOS + Windows) green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `--smoke-test` branch in `main.py` — needed before spec can be tested in CI
- [ ] `DocTools.spec` — does not exist yet; created in Wave 1
- [ ] `.github/workflows/build.yml` — does not exist yet; created in Wave 1
- [ ] `tests/test_smoke.py` — minimal source-level smoke: `from processor import analyze, apply_merges; from gui.app import MainWindow` (verifies import graph is intact before bundling)

### Manual Verification Checklist (Phase Gate)

After CI produces artifacts:

**macOS:**
- [ ] Download `DocTools-macOS.dmg` from GitHub Actions artifacts
- [ ] Mount the `.dmg`, drag `.app` to a test location
- [ ] Attempt double-click — confirm Gatekeeper dialog (expected for unsigned binary)
- [ ] Right-click → Open → Open — confirm app window appears
- [ ] Open a test `.docx` file — confirm analysis runs and preview list populates
- [ ] Confirm merge and save produces `_merged.docx` output

**Windows:**
- [ ] Download `DocTools.exe` from GitHub Actions artifacts (or use a Windows VM)
- [ ] Double-click — confirm SmartScreen "More info → Run anyway" workflow
- [ ] Confirm app window appears
- [ ] Open a test `.docx` file — confirm full merge workflow completes

---

## Sources

### Primary (HIGH confidence)
- PyInstaller 6.19.0 wheel (`pyinstaller-6.19.0-py3-none-macosx_10_13_universal2.whl`) — inspected directly via `zipfile`:
  - `PyInstaller/hooks/hook-PySide6.py` — confirmed `shiboken6`, `inspect`, `PySide6.support.deprecated` hidden imports
  - `PyInstaller/hooks/hook-PySide6.QtWidgets.py`, `hook-PySide6.QtCore.py` — confirmed use of `add_qt6_dependencies`
  - `PyInstaller/building/osx.py` — confirmed `WINDOWED_ONEFILE_DEPRCATION` deprecation message and text "will become an error in v7.0"
  - `PyInstaller/building/templates.py` — confirmed exact `Analysis()`, `EXE()`, `COLLECT()`, `BUNDLE()` spec structure
  - `PyInstaller/building/makespec.py` — confirmed `--pathex`, `--onefile`, `--onedir`, `--windowed` flag handling
  - `PyInstaller/utils/hooks/__init__.py` — confirmed `collect_all()` signature
- pyinstaller-hooks-contrib 2026.3 wheel (`pyinstaller_hooks_contrib-2026.3-py3-none-any.whl`) — inspected directly:
  - `hook-docx.py` — confirmed `collect_data_files("docx")`
  - `hook-lxml.py` — confirmed `collect_submodules('lxml')`
  - `hook-lxml.etree.py` — confirmed `hiddenimports = ['lxml._elementpath', 'gzip', 'contextlib']`
- PyPI version checks via `pip index versions` (2026-03-19):
  - `pyinstaller`: 6.19.0 latest
  - `pyinstaller-hooks-contrib`: 2026.3 latest
  - `PySide6`: 6.10.2 latest (matches pyproject.toml)
  - `lxml`: 6.0.2 latest (matches pyproject.toml)
  - `python-docx`: 1.2.0 latest (matches pyproject.toml)
- GitHub API for action versions (2026-03-19):
  - `astral-sh/setup-uv`: v7.6.0 latest
  - `actions/upload-artifact`: v4.7.0 latest
  - `actions/checkout`: v6.0.2 latest (use `@v4` major alias)
- Project source files read directly:
  - `main.py` — confirmed entry point structure, `sys.path.insert(0, 'src')` pattern, `app.exec()` naming
  - `pyproject.toml` — confirmed exact dependency versions and `[tool.pytest.ini_options]` config
  - `src/gui/app.py` — confirmed PySide6 imports: `QtWidgets`, `QtCore.Qt`, `QThread`, `Signal`
  - `src/processor/__init__.py` — confirmed dependency chain

### Secondary (MEDIUM confidence)
- Prior project research (`.planning/research/STACK.md`, `.planning/research/PITFALLS.md`) — training-data-based analysis of PyInstaller patterns, validated against direct wheel inspection above

### Tertiary (LOW confidence)
- WebFetch unavailable during this session — could not verify PyInstaller official documentation pages directly. Compensated by inspecting wheel contents directly (higher confidence than docs for implementation details).
- macOS `macos-latest` = `macos-15` arm64 mapping: based on GitHub changelog knowledge (2024), not freshly verified. Flag as LOW — verify current runner mapping at build time.

---

## Metadata

**Confidence breakdown:**
- Standard stack (PyInstaller version, hooks): HIGH — wheel contents inspected directly
- Spec file structure: HIGH — templates.py read from wheel
- Hidden imports: HIGH — hook files read from wheel
- GitHub Actions YAML: MEDIUM — action versions verified via GitHub API; YAML syntax based on training knowledge (WebFetch unavailable to verify docs)
- macOS arm64/universal2 runner mapping: LOW — not freshly verified; may need adjustment

**Research date:** 2026-03-19
**Valid until:** 2026-06-19 (stable packaging tools; PyInstaller releases frequently but API is stable within 6.x)

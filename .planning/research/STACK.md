# Stack Research

**Domain:** Cross-platform desktop GUI tool for docx processing (Word REF field manipulation)
**Researched:** 2026-03-18
**Confidence:** MEDIUM — WebFetch and Brave Search unavailable; based on training knowledge + package ecosystem analysis. Critical claims flagged with confidence levels.

## Recommended Stack

### Architecture Decision: Why Python + PySide6 over Tauri

The two serious contenders for this project are:

**Option A: Tauri 2.0 (Rust backend + web frontend)**
Tauri bundles to small, fast binaries (~10 MB). The frontend is any web stack (React, Vue, Svelte). However, the backend runs in Rust. The docx format is a ZIP of XML files. Manipulating Word XML (specifically REF field structures: `<w:fldChar>`, `<w:instrText>`, `<w:fldChar w:fldCharType="end"/>`) in Rust requires either a heavy Rust XML crate (quick-xml, roxmltree) with custom traversal code, or calling Python as a sidecar. There is no mature Rust docx library that understands Word field semantics at the level needed. The XML traversal logic for REF fields is complex enough that writing it in Rust without a semantic layer adds significant implementation risk.

**Option B: Python + PySide6 (native widgets, PyInstaller distribution)**
Python has `python-docx` (high-level API) plus `lxml` (low-level XML access). Word REF fields REQUIRE low-level XML access because python-docx does not expose `CT_FldChar`, `w:instrText`, or field run structures through its public API. `lxml` is the right tool. PySide6 provides native-looking widgets on both macOS and Windows. PyInstaller bundles to standalone `.app`/`.exe`. This is the standard 2025 approach for Python desktop tools that need real file format manipulation.

**Decision: Python + PySide6.** The docx field manipulation logic dictates the language choice. Python with lxml is the only mature, well-documented path for Word XML field manipulation. Fighting Rust to do the same thing would double implementation time with no user-visible benefit.

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.12.x | Runtime and processing logic | 3.12 is the current stable LTS-equivalent; PyInstaller 6.x supports it fully for bundling. Avoid 3.13 — PyInstaller support may lag. |
| PySide6 | 6.7.x | GUI framework (Qt6 bindings) | Official Qt binding (from The Qt Company), LGPL license allows commercial use without GPL infection. Native look on macOS and Windows. Actively maintained. Preferred over PyQt6 (same API, but stricter GPL licensing that creates distribution complications). |
| lxml | 5.x | Low-level Word XML manipulation | Required for REF field traversal. python-docx uses lxml internally; you use it directly to walk `<w:fldChar>` / `<w:instrText>` nodes. Significantly faster and more capable than stdlib `xml.etree`. |
| python-docx | 1.1.x | High-level docx structure access | Handles ZIP extraction, paragraph/run iteration, style access. Used for everything EXCEPT field internals. The `element.xml` property on any python-docx object gives the lxml element for direct XML access. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| PyInstaller | 6.x | Standalone binary packaging | macOS `.app` bundle and Windows `.exe` with all dependencies embedded. Use `--onefile` for single-file distribution or `--onedir` for faster startup. See distribution section. |
| zipfile (stdlib) | — | docx ZIP inspection/debugging | docx files are ZIP archives. Use for debugging raw XML without python-docx overhead. No install needed. |
| pathlib (stdlib) | — | File path handling | Cross-platform path manipulation. Always prefer over `os.path`. No install needed. |
| pytest | 8.x | Testing | Unit-test the XML manipulation logic in isolation from the GUI. Critical: REF field merging logic has edge cases that need test coverage before trusting the output. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| uv | Fast Python package manager and venv management | Replaces pip + virtualenv. `uv sync` installs from `pyproject.toml`. Much faster than pip. Use for dev environment setup. |
| pyproject.toml | Project metadata and dependency declaration | PEP 517/518 standard. Define dependencies here; PyInstaller reads from the venv when building. |
| PyInstaller spec file | Reproducible build configuration | Generate once with `pyi-makespec`, then commit the `.spec` file. Needed for `--add-data`, hidden imports, and macOS bundle metadata (icon, bundle ID). |
| GitHub Actions | CI/CD for cross-platform builds | Build macOS binary on `macos-latest` runner, Windows binary on `windows-latest` runner. Each produces the correct native binary. Artifacts uploaded per run. |

## Installation

```bash
# Install uv (package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh  # macOS/Linux
# or: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"  # Windows

# Create project
uv init doc-tools
cd doc-tools

# Core runtime dependencies
uv add PySide6==6.7.*
uv add python-docx==1.1.*
uv add lxml==5.*

# Test dependencies
uv add --dev pytest==8.*
uv add --dev pytest-qt  # Qt widget testing helpers

# Build dependency (for packaging)
uv add --dev pyinstaller==6.*
```

## Binary Distribution Strategy

### macOS

```bash
# Build macOS .app bundle
pyinstaller --windowed --onedir \
  --name "DocTools" \
  --icon assets/icon.icns \
  --osx-bundle-identifier "com.yourname.doc-tools" \
  main.py

# Output: dist/DocTools.app
# Distribute as .dmg (use create-dmg or hdiutil)
hdiutil create -volname "DocTools" -srcfolder dist/DocTools.app \
  -ov -format UDZO dist/DocTools.dmg
```

**macOS signing (MEDIUM confidence):** Unsigned `.app` bundles trigger Gatekeeper on macOS 13+. Users must right-click → Open the first time, OR you sign with an Apple Developer ID certificate ($99/year). For initial distribution to known users, the right-click workaround is acceptable. For wider distribution, signing + notarization is required.

### Windows

```bash
# Build Windows .exe
pyinstaller --windowed --onedir \
  --name "DocTools" \
  --icon assets/icon.ico \
  main.py

# Output: dist/DocTools/ directory
# Optionally create installer with NSIS or Inno Setup
# Or zip dist/DocTools/ and distribute as ZIP
```

**Windows Defender (MEDIUM confidence):** Unsigned PyInstaller executables frequently trigger Windows Defender SmartScreen ("unrecognized app"). Users see a warning on first run. Mitigation: code-sign with a trusted certificate (EV certificate, ~$200-400/year from DigiCert/Sectigo). For internal/known-user distribution, users can click "More info → Run anyway."

### Cross-platform Build via GitHub Actions

```yaml
# .github/workflows/build.yml (outline)
jobs:
  build-macos:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: uv sync
      - run: uv run pyinstaller DocTools.spec
      - uses: actions/upload-artifact@v4
        with: { name: DocTools-macOS, path: dist/ }

  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: uv sync
      - run: uv run pyinstaller DocTools.spec
      - uses: actions/upload-artifact@v4
        with: { name: DocTools-Windows, path: dist/ }
```

Each platform must build its own binary — cross-compilation is NOT supported by PyInstaller. Build macOS binary on macOS runner, Windows binary on Windows runner.

## docx / Word REF Field Manipulation Approach

This is the technically critical part of the stack. Word cross-references are stored as "complex fields" in OpenXML:

```xml
<!-- A single REF field looks like this in the XML: -->
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="begin"/>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:instrText xml:space="preserve"> REF _Ref123456789 \r \h </w:instrText>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="separate"/>
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:t>[1]</w:t>  <!-- display text -->
</w:r>
<w:r>
  <w:rPr><w:vertAlign w:val="superscript"/></w:rPr>
  <w:fldChar w:fldCharType="end"/>
</w:r>
```

python-docx's high-level API does NOT expose these field structures. You must use lxml directly via `paragraph._p` (the lxml element for the paragraph):

```python
from docx import Document
from lxml import etree

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

doc = Document('paper.docx')
for para in doc.paragraphs:
    p_elem = para._p  # lxml element — use xpath here
    field_chars = p_elem.findall(f'.//{{{WNS}}}fldChar')
```

This hybrid approach (python-docx for document structure, lxml for field XML) is the correct pattern. It is well-established in the python-docx community for anything python-docx does not support natively.

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Python + PySide6 | Tauri 2.0 (Rust + React) | If the processing logic is simple text/JSON and does not require Word XML field semantics. Tauri produces smaller binaries (~8 MB vs ~50-80 MB) and has a better web UI story. For this project, Rust docx support is immature — not recommended. |
| Python + PySide6 | Electron (Node.js + React) | If the team is JavaScript-first and the docx processing can be done in Node.js. `docx` npm package or `pizzip + docxtemplater` can handle some XML manipulation but have poor support for Word field semantics. Electron bundles are large (~150 MB). Not recommended. |
| Python + PySide6 | Python + Tkinter | If you need the absolute smallest bundle size or are targeting very constrained environments. Tkinter is stdlib (no extra install), but its widgets look dated on both macOS and Windows in 2025. Not recommended for user-facing tools. |
| Python + PySide6 | Python + wxPython | wxPython uses native OS widgets and looks good. But its packaging with PyInstaller is more complex than PySide6, and its community is smaller. PySide6 is preferred. |
| lxml direct XML | docx2python | docx2python is good for extracting text content from docx files but is read-only and does not support writing modified documents back. Not suitable for this use case. |
| PyInstaller | Nuitka | Nuitka compiles Python to C and produces faster executables. Significantly more complex build setup. For a GUI tool where startup time is not the bottleneck, PyInstaller's simplicity wins. Consider Nuitka only if performance becomes an issue. |
| uv | pip + virtualenv | pip + virtualenv works fine. uv is 10-100x faster for installs and is the community standard in 2025. Use pip only if uv is unavailable on the target CI. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| python-docx high-level API for fields | python-docx does not model `w:fldChar`, `w:instrText`, or field runs. Attempting to manipulate REF fields through runs/paragraphs will corrupt the XML or silently miss fields. | lxml direct XML via `paragraph._p` |
| `python-docx` `Document.save()` after arbitrary lxml edits | python-docx save does work after lxml edits (it serializes the lxml tree), but test thoroughly — some namespace operations can drop namespace declarations. | Test save/reload cycle in pytest before trusting output. |
| PyQt6 | Identical API to PySide6, but stricter GPL licensing. Distributing a commercial or proprietary tool with PyQt6 may require a paid license. | PySide6 (LGPL, same API) |
| Tkinter | Looks visually dated on macOS (uses old Aqua widget style) and Windows. Non-technical academic users will notice. | PySide6 |
| `--onefile` PyInstaller mode for macOS | On macOS, `--onefile` extracts to a temp directory on every launch, causing slow startup (~3-5 seconds). Also conflicts with macOS quarantine attributes. | `--onedir` + distribute as `.app` bundle inside `.dmg` |
| Cross-compilation with PyInstaller | PyInstaller explicitly does not support cross-compilation. You cannot build a Windows `.exe` on macOS. | GitHub Actions with platform-specific runners |
| Tauri sidecar approach (Rust + Python sidecar) | Adding Python as a Tauri sidecar doubles the complexity: you still need PyInstaller to bundle the Python sidecar, plus Tauri bundler for the shell. No benefit over pure Python + PySide6. | Python + PySide6 directly |

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| Python 3.12.x | PySide6 6.7.x | Confirmed compatible. Avoid Python 3.13 until PySide6 and PyInstaller explicitly support it. (MEDIUM confidence — based on release timeline patterns.) |
| python-docx 1.1.x | lxml 5.x | python-docx uses lxml internally; version 1.1 requires lxml >= 3.x. lxml 5.x is compatible. |
| PyInstaller 6.x | PySide6 6.7.x | PyInstaller 6.x added explicit Qt6/PySide6 hooks. Earlier PyInstaller versions (5.x) have incomplete PySide6 support. |
| PySide6 6.7.x | macOS 12+ / Windows 10+ | PySide6 6.7 requires macOS 12 Monterey or later and Windows 10 or later. macOS 11 Big Sur dropped. (MEDIUM confidence.) |

## Stack Patterns by Variant

**If distributing to macOS power users who will complain about Gatekeeper warnings:**
- Invest in Apple Developer ID signing + notarization
- Cost: $99/year Apple Developer Program
- Add `codesign` and `xcrun notarytool` steps to GitHub Actions

**If distributing to Windows users in corporate environments:**
- Corporate machines may block unsigned executables via Group Policy
- Consider an EV code signing certificate (~$300/year) to avoid SmartScreen
- Alternatively, distribute via internal IT as a vetted installer

**If adding CLI mode later (per Out of Scope note in PROJECT.md):**
- The processing logic should be in a pure Python module with no GUI imports
- CLI entry point can import the same module
- `argparse` or `click` for CLI interface — no additional dependencies needed

**If the tool needs to handle very large docx files (50MB+):**
- python-docx loads the entire document into memory
- For academic papers this is not a concern (typical size 1-10 MB)
- No optimization needed for v1

## Sources

- Training knowledge on python-docx architecture, lxml integration patterns — MEDIUM confidence
- Training knowledge on Word OpenXML complex fields (w:fldChar, w:instrText) — HIGH confidence (ECMA-376 standard, stable specification)
- Training knowledge on PyInstaller macOS/Windows distribution patterns — MEDIUM confidence
- Training knowledge on PySide6 vs PyQt6 licensing — HIGH confidence (well-documented by Qt Company)
- Training knowledge on Tauri 2.0 capabilities (released Oct 2024) — MEDIUM confidence
- WebFetch unavailable during research session — could not verify current PyPI versions
- Brave Search unavailable during research session — could not verify community trends

**Versions to verify before starting implementation:**
- `pip index versions python-docx` — confirm 1.1.x is latest
- `pip index versions PySide6` — confirm 6.7.x or later
- `pip index versions pyinstaller` — confirm 6.x is latest
- Check PyInstaller docs for Python 3.12/3.13 support status

---
*Stack research for: Cross-platform desktop GUI tool for docx REF field processing*
*Researched: 2026-03-18*

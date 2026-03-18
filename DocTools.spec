# DocTools.spec
# -*- mode: python ; coding: utf-8 -*-
#
# Platform-split spec:
#   macOS: --onedir + BUNDLE  (--onefile is deprecated for GUI apps in PyInstaller 6.x, error in v7.0)
#   Windows: --onefile EXE    (single file is the Windows user expectation)
#
# pathex=[src_path] is MANDATORY for the src/ layout.
# main.py uses sys.path.insert at runtime, which PyInstaller static analysis cannot see.
# Without pathex, PyInstaller fails to find the 'gui' and 'processor' packages.
import sys
from pathlib import Path

src_path = str(Path('src').resolve())

a = Analysis(
    ['main.py'],
    pathex=[src_path],
    binaries=[],
    datas=[],
    hiddenimports=[
        # Belt-and-suspenders for lxml Cython extensions.
        # hook-lxml.py in pyinstaller-hooks-contrib does collect_submodules('lxml'),
        # but these two are the most commonly missed in practice.
        'lxml._elementpath',
        'lxml.etree',
        # python-docx data files are handled by hook-docx.py (collect_data_files).
        # PySide6 submodule hooks fire automatically when PySide6.QtWidgets is imported.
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
    # macOS: --onedir + BUNDLE produces DocTools.app directory bundle.
    # --onefile + windowed is deprecated in PyInstaller 6.x (WINDOWED_ONEFILE_DEPRECATION)
    # and will become an error in v7.0. Use --onedir exclusively on macOS.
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
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,   # False: no argv emulation — app uses file dialog, not Finder drop
        target_arch=None,       # None = current arch (arm64 on Apple Silicon, x86_64 on Intel)
        codesign_identity=None, # No code signing for v1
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
        # icon omitted for v1 (binary uses default Python icon; no assets/icon.icns yet)
        bundle_identifier='com.doc-tools.DocTools',
        info_plist={
            'NSHighResolutionCapable': True,
            'CFBundleShortVersionString': '1.0.0',
        },
    )

else:
    # Windows: --onefile produces a single DocTools.exe.
    # Single file is the Windows user expectation; startup extraction to %TEMP% is ~2-3s.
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
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None, # No code signing for v1
        entitlements_file=None,
        # icon omitted for v1 (no assets/icon.ico yet)
    )

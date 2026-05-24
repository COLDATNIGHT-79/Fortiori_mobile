# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['wallpaper_runner.py'],
    pathex=[],
    binaries=[],
    datas=[('sounds.dll', '.'), ('assets.dll', '.'), ('Assets/game.ico', 'Assets')],
    hiddenimports=['themes.ancient', 'themes.jungle', 'themes.frosty_heights', 'themes.matrix', 'themes.royal', 'themes.stage', 'themes.synthwave'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='FortioriWallpaper',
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
    codesign_identity=None,
    entitlements_file=None,
    icon=['Assets\\game.ico'],
)

# -*- mode: python ; coding: utf-8 -*-
# 在仓库根目录执行: pyinstaller mario.spec

a = Analysis(
    ['run_game.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('resources', 'resources'),
        ('data/levels', 'data/levels'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Mario',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Mario',
)

# -*- mode: python ; coding: utf-8 -*-
import os
import shutil

# Common data files shared by both the game and the wallpaper
common_datas = [
    ('assets.dll', '.'),
    ('buffs.dll', '.'),
    ('debuffs.dll', '.'),
    ('Assets/game.ico', 'Assets'),
    ('lang', 'lang')
]

# Common hidden imports for themes
common_hidden_imports = [
    'themes.ancient',
    'themes.jungle',
    'themes.frosty_heights',
    'themes.matrix',
    'themes.royal',
    'themes.stage',
    'themes.synthwave',
    'themes.flower_bed'
]

# <-- FIX 1: Added a list for all your sound DLLs -->
all_sound_dlls = [
    ('sounds.dll', '.'),
    ('dating.dll','.'),
    ('universal.dll', '.'),
    ('royal.dll', '.'),
    ('ancient.dll', '.'),
    ('matrix.dll', '.'),
    ('stage.dll', '.'),
    ('frosty.dll', '.'),
    ('hybrid.dll', '.'),
    ('jungle.dll', '.'),
    ('synth.dll', '.'),
    ('flowerbed.dll', '.')
]

# <-- FIX 2: Added a list for all the required cryptography imports -->
crypto_imports = [
    'cryptography',
    'cryptography.hazmat',
    'cryptography.hazmat.backends',
    'cryptography.hazmat.backends.openssl',
    'cryptography.hazmat.primitives',
    'cryptography.hazmat.primitives.ciphers',
    'cryptography.hazmat.primitives.ciphers.algorithms',
    'cryptography.hazmat.primitives.padding'
]

# --- Main Game Analysis ---
# This analysis includes the game-specific sounds.dll
game_analysis = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    # <-- FIX 1: Changed this to include ALL sound DLLs -->
    datas=common_datas + all_sound_dlls,
    # <-- FIX 2: Changed this to include ALL crypto imports -->
    hiddenimports=common_hidden_imports + crypto_imports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False
)
game_pyz = PYZ(game_analysis.pure, game_analysis.zipped_data, cipher=None)

# MODIFIED: Bundles everything into a single .exe file
game_exe = EXE(
    game_pyz,
    game_analysis.scripts,
    game_analysis.binaries,
    game_analysis.zipfiles,
    game_analysis.datas,
    name='Fortiori',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='Assets/game.ico'
)


# --- Wallpaper Analysis ---
# This analysis only includes the common files, no sound
wallpaper_analysis = Analysis(
    ['wallpaper_runner.py'],
    pathex=[],
    binaries=[],
    datas=common_datas,
    # <-- FIX 2: Added crypto imports here too, just in case -->
    hiddenimports=common_hidden_imports + crypto_imports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False
)
wallpaper_pyz = PYZ(wallpaper_analysis.pure, wallpaper_analysis.zipped_data, cipher=None)

# MODIFIED: Bundles everything into a single .exe file
wallpaper_exe = EXE(
    wallpaper_pyz,
    wallpaper_analysis.scripts,
    wallpaper_analysis.binaries,
    wallpaper_analysis.zipfiles,
    wallpaper_analysis.datas,
    name='FortioriWallpaper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='Assets/game.ico'
)

# --- POST-BUILD SCRIPT: Copy Steam Files to Dist Folder ---
# This executes during the PyInstaller build process.
# It places the required Steam files next to the generated .exe files.

steam_files = [
    'steam_api64.dll',
    'steam_api64.lib',
    'SteamworksPy64.dll',
    'steam_appid.txt'
]

# Ensure the dist folder exists before trying to copy files into it
os.makedirs(DISTPATH, exist_ok=True)

print("\n--- Copying Steam Dependencies to Dist Folder ---")
for file_name in steam_files:
    # SPECPATH is where your .spec file lives. DISTPATH is the 'dist' output folder.
    src_path = os.path.join(SPECPATH, file_name)
    dest_path = os.path.join(DISTPATH, file_name)
    
    if os.path.exists(src_path):
        shutil.copy(src_path, dest_path)
        print(f"[SUCCESS] Copied {file_name} to {DISTPATH}")
    else:
        print(f"[WARNING] Could not find {file_name} in {SPECPATH}. Ensure it is placed next to your .spec file before building.")
print("-------------------------------------------------\n")
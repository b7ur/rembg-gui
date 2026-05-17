# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Rembg GUI (no console window, includes tkinter)
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata

datas = []

# Packages that use importlib.metadata at runtime — must include their dist-info
_metadata_pkgs = [
    'pymatting',
    'pooch',
    'tqdm',
    'pillow',
    'numpy',
    'scipy',
    'scikit-image',
    'jsonschema',
    'rembg',
    'onnxruntime',
]
for _pkg in _metadata_pkgs:
    try:
        datas += copy_metadata(_pkg)
    except Exception:
        pass

# Collect onnxruntime data files (works for both cpu and gpu installs)
try:
    datas += collect_data_files('onnxruntime')
except Exception:
    pass

binaries = []
try:
    binaries += collect_dynamic_libs('onnxruntime')
except Exception:
    pass

a = Analysis(
    ['gui_main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'tkinter.messagebox',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'numpy',
        'scipy',
        'scipy.ndimage',
        'skimage',
        'skimage.morphology',
        'pymatting',
        'pymatting.alpha',
        'pymatting.foreground',
        'pymatting.util',
        'tqdm',
        'pooch',
        'jsonschema',
        'onnxruntime',
        'rembg',
        'rembg.bg',
        'rembg.session_factory',
        'rembg.sessions',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # CLI-only / server deps not needed for GUI
        'gradio', 'fastapi', 'uvicorn', 'click', 'aiohttp',
        'asyncer', 'filetype', 'watchdog', 'sniffio', 'multipart',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='rembg-gui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # no black console window
    windowed=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # replace with 'logo.ico' if you convert logo.png
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='rembg-gui',
)

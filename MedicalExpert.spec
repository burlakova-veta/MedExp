# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['ui\\main_window.py'],
    pathex=[],
    binaries=[],
    datas=[('modules/hip_module/config.yaml', 'modules/hip_module')],
    hiddenimports=['PyQt5.sip', 'pydicom', 'cv2', 'torch', 'yaml', 'core.engine', 'core.interfaces.model_interface', 'core.interfaces.visualizer_interface', 'core.utils.geometry_utils', 'core.utils.image_utils', 'modules.hip_module.hip_model', 'modules.hip_module.hip_visualizer', 'modules.hip_module.calculator', 'ui.doctor_mode', 'ui.education_mode', 'ui.components.image_widget', 'ui.components.metrics_panel'],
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
    name='MedicalExpert',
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
    icon=['icon.ico'],
)

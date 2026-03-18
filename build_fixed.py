# build_fixed.py
import os
import sys
import subprocess
import shutil


def clean_build():
    """Очистка старых сборок"""
    dirs = ['build', 'dist']
    for d in dirs:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"Удалена папка {d}")

    for f in os.listdir('.'):
        if f.endswith('.spec'):
            os.remove(f)
            print(f"Удален файл {f}")


def fix_paths():
    """Исправление путей для PyInstaller"""
    # Создаем временную копию файлов с правильными путями
    if not os.path.exists('build_temp'):
        os.makedirs('build_temp')

    # Копируем конфиг во временную папку
    if os.path.exists('modules/hip_module/config.yaml'):
        os.makedirs('build_temp/modules/hip_module', exist_ok=True)
        shutil.copy('modules/hip_module/config.yaml', 'build_temp/modules/hip_module/')


def create_simple_spec():
    """Создание простого spec файла"""
    spec_content = """
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['ui/main_window.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('modules/hip_module/config.yaml', 'modules/hip_module'),
    ],
    hiddenimports=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'cv2',
        'numpy',
        'pydicom',
        'torch',
        'yaml',
        'core.engine',
        'core.interfaces.model_interface',
        'core.interfaces.visualizer_interface',
        'core.utils.geometry_utils',
        'core.utils.image_utils',
        'modules.hip_module.hip_model',
        'modules.hip_module.hip_visualizer',
        'modules.hip_module.calculator',
        'ui.doctor_mode',
        'ui.education_mode',
        'ui.components.image_widget',
        'ui.components.metrics_panel',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'tkinter', 'PIL', 'scipy'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='HipDiagnostic',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None
)
"""
    with open('hipdiagnostic.spec', 'w', encoding='utf-8') as f:
        f.write(spec_content)
    print("Создан spec файл")


def build_with_spec():
    """Сборка с использованием spec файла"""
    print("=" * 50)
    print("СБОРКА EXE")
    print("=" * 50)

    clean_build()
    create_simple_spec()

    cmd = ["pyinstaller", "hipdiagnostic.spec"]
    print("Запуск:", " ".join(cmd))
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n✅ СБОРКА УСПЕШНА!")
        exe_path = os.path.join("dist", "HipDiagnostic.exe")
        if os.path.exists(exe_path):
            size = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"EXE файл: {exe_path}")
            print(f"Размер: {size:.2f} MB")
    else:
        print("\n❌ ОШИБКА СБОРКИ")


def build_debug():
    """Сборка отладочной версии"""
    print("=" * 50)
    print("СБОРКА ОТЛАДОЧНОЙ ВЕРСИИ")
    print("=" * 50)

    clean_build()

    cmd = [
        "pyinstaller",
        "--onefile",
        "--console",
        "--name=HipDiagnostic_Debug",
        "--hidden-import=PyQt5",
        "--hidden-import=cv2",
        "--hidden-import=numpy",
        "--hidden-import=pydicom",
        "--hidden-import=torch",
        "--add-data=modules/hip_module/config.yaml;modules/hip_module",
        "ui/main_window.py"
    ]

    print("Запуск:", " ".join(cmd))
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n✅ ОТЛАДОЧНАЯ ВЕРСИЯ ГОТОВА")
        print("Запустите и проверьте консоль на ошибки")
    else:
        print("\n❌ ОШИБКА СБОРКИ")


def build_portable():
    """Сборка портативной версии с необходимыми файлами"""
    print("=" * 50)
    print("СБОРКА ПОРТАТИВНОЙ ВЕРСИИ")
    print("=" * 50)

    # Сначала собираем обычную версию
    build_with_spec()

    # Создаем портативную папку
    portable_dir = "HipDiagnostic_Portable"
    if os.path.exists(portable_dir):
        shutil.rmtree(portable_dir)
    os.makedirs(portable_dir)

    # Копируем exe
    if os.path.exists("dist/HipDiagnostic.exe"):
        shutil.copy("dist/HipDiagnostic.exe", portable_dir)

    # Копируем необходимые файлы
    os.makedirs(os.path.join(portable_dir, "modules/hip_module"), exist_ok=True)
    if os.path.exists("modules/hip_module/config.yaml"):
        shutil.copy("modules/hip_module/config.yaml",
                    os.path.join(portable_dir, "modules/hip_module/config.yaml"))

    # Создаем батник для запуска
    bat_content = """@echo off
    start "" "HipDiagnostic.exe"
    """
    with open(os.path.join(portable_dir, "run.bat"), "w") as f:
        f.write(bat_content)

    # Создаем README
    readme = """ДИАГНОСТИКА ДИСПЛАЗИИ ТБС
    ================================
    1. Запустите HipDiagnostic.exe
    2. Если программа не запускается, попробуйте run.bat
    3. Для диагностики проблем запустите из командной строки

    Требования: Windows 7 или выше
    """
    with open(os.path.join(portable_dir, "README.txt"), "w", encoding="utf-8") as f:
        f.write(readme)

    print(f"\n✅ Портативная версия создана: {portable_dir}")
    print(f"Размер папки: {get_folder_size(portable_dir):.2f} MB")


def get_folder_size(folder):
    """Получение размера папки"""
    total = 0
    for root, dirs, files in os.walk(folder):
        for f in files:
            fp = os.path.join(root, f)
            total += os.path.getsize(fp)
    return total / (1024 * 1024)


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("СБОРЩИК EXE")
    print("=" * 50)
    print("\nВыберите действие:")
    print("1. Собрать обычный EXE")
    print("2. Собрать отладочную версию (с консолью)")
    print("3. Собрать портативную версию")
    print("4. Очистить все")

    choice = input("\nВаш выбор (1-4): ").strip()

    if choice == "1":
        build_with_spec()
    elif choice == "2":
        build_debug()
    elif choice == "3":
        build_portable()
    elif choice == "4":
        clean_build()
        print("Очистка завершена")
    else:
        print("Неверный выбор")
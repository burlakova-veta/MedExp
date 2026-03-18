# build_debug.py
import subprocess
import os
import sys


def build_debug_exe():
    """Сборка отладочной версии с консолью"""

    # Очистка старых сборок
    for folder in ['build', 'dist']:
        if os.path.exists(folder):
            import shutil
            shutil.rmtree(folder)
            print(f"Удалена папка {folder}")

    # Команда для сборки с консолью
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",  # Один файл
        "--console",  # С консолью (чтобы видеть ошибки)
        "--name=MedicalExpert_Debug",  # Имя с приставкой Debug
        "--hidden-import=PyQt5",
        "--hidden-import=PyQt5.QtCore",
        "--hidden-import=PyQt5.QtGui",
        "--hidden-import=PyQt5.QtWidgets",
        "--hidden-import=cv2",
        "--hidden-import=numpy",
        "--hidden-import=pydicom",
        "--hidden-import=torch",
        "--hidden-import=yaml",
        "--collect-all=PyQt5",
        "ui/main_window.py"
    ]

    print("=" * 50)
    print("СБОРКА ОТЛАДОЧНОЙ ВЕРСИИ")
    print("=" * 50)
    print("Команда:", " ".join(cmd))
    print("-" * 50)

    # Запуск сборки
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n✅ СБОРКА УСПЕШНА!")
        exe_path = os.path.join("dist", "MedicalExpert_Debug.exe")
        if os.path.exists(exe_path):
            print(f"EXE создан: {exe_path}")
            print(f"\nЗапустите файл и смотрите на ошибки в консоли")
    else:
        print("\n❌ ОШИБКА СБОРКИ!")


if __name__ == "__main__":
    build_debug_exe()

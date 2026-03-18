# build_exe.py
import os
import sys
import shutil
import subprocess
import platform


def clean_build():
    """Очистка предыдущих сборок"""
    dirs_to_remove = ['build', 'dist', '__pycache__']
    for dir_name in dirs_to_remove:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"Удалена папка {dir_name}")

    # Удаляем .spec файлы
    for file in os.listdir('.'):
        if file.endswith('.spec'):
            os.remove(file)
            print(f"Удален файл {file}")


def create_standalone_exe():
    """Создание exe файла"""
    print("=" * 50)
    print("СБОРКА EXE ФАЙЛА")
    print("=" * 50)

    # Очищаем предыдущие сборки
    clean_build()

    # Определяем команду в зависимости от ОС
    if platform.system() == "Windows":
        separator = ";"
    else:
        separator = ":"

    # Базовые параметры PyInstaller
    cmd = [
        "pyinstaller",
        "--name=MedicalExpert",
        "--windowed",  # Без консоли
        "--onefile",  # Один exe файл
        "--add-data=modules/hip_module/config.yaml" + separator + "modules/hip_module",
        "--hidden-import=PyQt5.sip",
        "--hidden-import=pydicom",
        "--hidden-import=cv2",
        "--hidden-import=torch",
        "--hidden-import=yaml",
        "--hidden-import=core.engine",
        "--hidden-import=core.interfaces.model_interface",
        "--hidden-import=core.interfaces.visualizer_interface",
        "--hidden-import=core.utils.geometry_utils",
        "--hidden-import=core.utils.image_utils",
        "--hidden-import=modules.hip_module.hip_model",
        "--hidden-import=modules.hip_module.hip_visualizer",
        "--hidden-import=modules.hip_module.calculator",
        "--hidden-import=ui.doctor_mode",
        "--hidden-import=ui.education_mode",
        "--hidden-import=ui.components.image_widget",
        "--hidden-import=ui.components.metrics_panel",
    ]

    # Добавляем иконку если есть
    if os.path.exists("icon.ico"):
        cmd.append("--icon=icon.ico")

    # Добавляем основной файл
    cmd.append("ui/main_window.py")

    # Запускаем сборку
    print("\nЗапуск PyInstaller...")
    print(" ".join(cmd))
    print("-" * 50)

    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n" + "=" * 50)
        print("✅ СБОРКА УСПЕШНО ЗАВЕРШЕНА!")
        print("=" * 50)

        # Показываем где находится exe
        exe_path = os.path.join("dist", "MedicalExpert.exe")
        if os.path.exists(exe_path):
            size = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"\nEXE файл создан: {exe_path}")
            print(f"Размер: {size:.2f} MB")
    else:
        print("\n❌ Ошибка при сборке!")


def create_folder_exe():
    """Создание папки с exe (для больших проектов)"""
    print("=" * 50)
    print("СБОРКА ПАПКИ С EXE")
    print("=" * 50)

    # Очищаем предыдущие сборки
    clean_build()

    # Определяем команду в зависимости от ОС
    if platform.system() == "Windows":
        separator = ";"
    else:
        separator = ":"

    # Параметры для создания папки (не одного файла)
    cmd = [
        "pyinstaller",
        "--name=MedicalExpert",
        "--windowed",
        "--add-data=modules/hip_module/config.yaml" + separator + "modules/hip_module",
        "--add-data=modules/hip_module/weights" + separator + "modules/hip_module/weights",
        "--hidden-import=PyQt5.sip",
        "--hidden-import=pydicom",
        "--hidden-import=cv2",
        "--hidden-import=torch",
        "--hidden-import=yaml",
    ]

    if os.path.exists("icon.ico"):
        cmd.append("--icon=icon.ico")

    cmd.append("ui/main_window.py")

    # Запускаем сборку
    print("\nЗапуск PyInstaller...")
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n" + "=" * 50)
        print("✅ СБОРКА УСПЕШНО ЗАВЕРШЕНА!")
        print("=" * 50)

        folder_path = os.path.join("dist", "MedicalExpert")
        if os.path.exists(folder_path):
            print(f"\nПапка с программой: {folder_path}")
            print(f"Запускаемый файл: {os.path.join(folder_path, 'MedicalExpert.exe')}")

def create_portable_version():
    """Создание портативной версии с данными"""
    print("=" * 50)
    print("СОЗДАНИЕ ПОРТАТИВНОЙ ВЕРСИИ")
    print("=" * 50)

    # Сначала создаем папку с exe
    create_folder_exe()

    # Копируем необходимые данные
    dist_folder = os.path.join("dist", "MedicalExpert")
    if os.path.exists(dist_folder):
        # Создаем папку для данных
        data_folder = os.path.join(dist_folder, "data")
        os.makedirs(data_folder, exist_ok=True)

        # Копируем пример данных (если есть)
        if os.path.exists("data/test"):
            shutil.copytree("data/test", os.path.join(data_folder, "test"), dirs_exist_ok=True)
            print("Скопированы тестовые данные")

        # Создаем README
        readme_path = os.path.join(dist_folder, "README.txt")
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write("ДИАГНОСТИКА ДИСПЛАЗИИ ТАЗОБЕДРЕННЫХ СУСТАВОВ\n")
            f.write("=" * 50 + "\n\n")
            f.write("Для запуска программы:\n")
            f.write("1. Запустите MedicalExpert.exe\n")
            f.write("2. Загрузите рентгеновский снимок (кнопка Загрузить)\n")
            f.write("3. Нажмите Выполнить анализ\n\n")
            f.write("Режимы работы:\n")
            f.write("- Режим врача: быстрая диагностика\n")
            f.write("- Режим обучения: детальная визуализация\n\n")
            f.write("Форматы файлов: DICOM (.dcm), JPEG, PNG\n")

        print(f"Создан README.txt")
        print(f"\n✅ Портативная версия готова: {dist_folder}")

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("СБОРЩИК EXE ДЛЯ ПРОЕКТА")
    print("=" * 50)
    print("\nВыберите тип сборки:")
    print("1. Один EXE файл (рекомендуется для распространения)")
    print("2. Папка с EXE (для отладки)")
    print("3. Портативная версия с данными")
    print("4. Очистить все сборки")

    choice = input("\nВаш выбор (1-4): ").strip()

    if choice == "1":
        create_standalone_exe()
    elif choice == "2":
        create_folder_exe()
    elif choice == "3":
        create_portable_version()
    elif choice == "4":
        clean_build()
        print("Очистка завершена")
    else:
        print("Неверный выбор!")


def create_debug_exe():
    """Создание отладочной версии с консолью"""
    print("=" * 50)
    print("СОЗДАНИЕ ОТЛАДОЧНОЙ ВЕРСИИ")
    print("=" * 50)

    # Простая команда без сложных настроек
    cmd = [
        "pyinstaller",
        "--onefile",
        "--console",  # Важно! Показывает консоль
        "--name=HipDiagnostic_Debug",
        "ui/main_window.py"
    ]

    print("Запуск:", " ".join(cmd))
    subprocess.run(cmd)

    print("\n✅ Отладочная версия создана: dist/HipDiagnostic_Debug.exe")
    print("Запустите ее из командной строки, чтобы увидеть ошибки")
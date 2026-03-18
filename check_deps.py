# check_deps.py
import sys
import importlib
import os

def check_module(module_name):
    """Проверка наличия модуля"""
    try:
        module = importlib.import_module(module_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"  ✓ {module_name} (версия {version})")
        return True
    except ImportError as e:
        print(f"  ✗ {module_name}: {e}")
        return False

print("=" * 60)
print("ПРОВЕРКА ЗАВИСИМОСТЕЙ")
print("=" * 60)
print(f"Python: {sys.version}")
print(f"Путь: {sys.executable}")
print("-" * 60)

# Критически важные модули
critical_modules = [
    'PyQt5',
    'cv2',
    'numpy',
    'pydicom',
    'torch',
    'yaml',
]

print("\nПРОВЕРКА КРИТИЧЕСКИХ МОДУЛЕЙ:")
all_good = True
for module in critical_modules:
    if not check_module(module):
        all_good = False

# Проверка файлов проекта
print("\nПРОВЕРКА ФАЙЛОВ ПРОЕКТА:")
files_to_check = [
    'ui/main_window.py',
    'ui/doctor_mode.py',
    'ui/education_mode.py',
    'ui/components/image_widget.py',
    'ui/components/metrics_panel.py',
    'modules/hip_module/config.yaml',
    'core/engine.py',
]

for file_path in files_to_check:
    if os.path.exists(file_path):
        print(f"  ✓ {file_path}")
    else:
        print(f"  ✗ {file_path} (ОТСУТСТВУЕТ!)")
        all_good = False

print("-" * 60)
if all_good:
    print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ - можно собирать EXE")
else:
    print("❌ ЕСТЬ ПРОБЛЕМЫ - исправьте их перед сборкой")

print("=" * 60)
input("\nНажмите Enter для выхода...")
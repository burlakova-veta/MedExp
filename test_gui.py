# check_main.py
import sys
import traceback

print("=" * 50)
print("ПРОВЕРКА MAIN_WINDOW.PY")
print("=" * 50)

try:
    # Попытка импортировать ваш main_window
    print("Импорт main_window...")
    from ui.main_window import MainWindow

    print("✓ main_window импортирован")

    # Создание приложения
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    print("✓ QApplication создан")

    # Создание окна
    print("Создание MainWindow...")
    window = MainWindow()
    print("✓ MainWindow создан")

    print("=" * 50)
    print("Попытка показать окно...")
    window.show()

    # Запуск
    sys.exit(app.exec_())

except Exception as e:
    print(f"❌ ОШИБКА: {e}")
    print("\nПОЛНАЯ ОШИБКА:")
    traceback.print_exc()

finally:
    input("\nНажмите Enter для выхода...")
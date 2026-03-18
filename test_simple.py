# test_simple.py
import sys
import os

print("=" * 50)
print("ТЕСТОВАЯ ПРОГРАММА")
print("=" * 50)
print(f"Python: {sys.version}")
print(f"Текущая папка: {os.getcwd()}")
print(f"Файл: {__file__}")
print("=" * 50)

input("\nНажмите Enter для выхода...")
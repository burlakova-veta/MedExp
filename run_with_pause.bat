@echo off
chcp 1251 > nul
echo Запуск с паузой...
echo ========================================
dist\MedicalExpert_Debug.exe
echo ========================================
echo Программа завершена. Код: %errorlevel%
pause

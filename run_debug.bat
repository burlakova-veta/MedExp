@echo off
chcp 1251 > nul
echo Запуск отладочной версии...
echo ========================================
echo Логи будут сохранены в error_log.txt
echo ========================================

dist\MedicalExpert_Debug.exe 2> error_log.txt

echo ========================================
echo Программа завершена. Код ошибки: %errorlevel%
echo ========================================

if %errorlevel% neq 0 (
    echo.
    echo ПОСЛЕДНИЕ 10 СТРОК ОШИБОК:
    echo ========================================
    powershell -Command "Get-Content error_log.txt -Tail 10"
    echo ========================================
)

pause
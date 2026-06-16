@echo off
chcp 1251 >nul
echo ========================================
echo   Sistema zashchity tekstovogo kontenta
echo   Diplomnaya rabota
echo ========================================
echo.

echo [1/3] Proverka nalichiya Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [Oshibka] Python ne najden!
    echo Ustanovite Python s saita https://python.org
    pause
    exit /b 1
)
echo [OK] Python najden
echo.

echo [2/3] Ustanovka zavisimostej...
pip install -r requirements.txt
if errorlevel 1 (
    echo [Oshibka] Ne udalos ustanovit zavisimosti
    pause
    exit /b 1
)
echo [OK] Zavisimosti ustanovleny
echo.

echo [3/3] Proverka bazy dannyh...
if not exist "instance\logs.db" (
    echo Baza dannyh ne najdena. Vypolnyaetsya inicializaciya...
    python init_db.py
)
echo [OK] Baza dannyh gotova
echo.

echo ========================================
echo   Zapusk prilozheniya...
echo   Otkrojte v brauzere: http://localhost:5000
echo   Dlya ostanovki nazhmite Ctrl+C
echo ========================================
echo.

python app.py

pause
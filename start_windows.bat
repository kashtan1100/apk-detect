@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem --- run.py ni topish (ikki marta arxivlangan bo'lsa ham) ---
if not exist "run.py" (
  for /d %%d in (*) do if exist "%%d\run.py" cd /d "%%d"
)
if not exist "run.py" (
  echo.
  echo  run.py topilmadi / run.py ne nayden.
  echo  Polozhite etot fayl v papku APK-Detect, ryadom s faylom run.py.
  echo  Bu faylni APK-Detect papkasiga, run.py yoniga qoying.
  echo.
  pause
  exit /b 1
)

rem --- Python ni topish ---
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo  Python topilmadi / Python ne nayden.
  echo  Ustanovite Python 3.10+ : https://www.python.org/downloads/
  echo  Postavte galochku "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

echo ============================================================
echo  APK-Detect: Python = %PY%
echo  Kutubxonalar ornatilmoqda / ustanovka bibliotek (1-2 min)...
echo ============================================================
%PY% -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo  Povtornaya popytka / qayta urinish...
  %PY% -m pip install --user --disable-pip-version-check -r requirements.txt
)
if errorlevel 1 (
  echo.
  echo  Oshibka ustanovki. Proverte internet i zapustite snova.
  echo.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  Zapusk / Ishga tushirish...  (okno ne zakryvayte)
echo ============================================================
%PY% run.py
echo.
pause

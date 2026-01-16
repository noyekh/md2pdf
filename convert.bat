@echo off
:: Glissez-deposez un fichier .md sur ce script pour le convertir en PDF
:: Utilise Anaconda Python si disponible

if "%~1"=="" (
    echo Usage: Glissez un fichier .md sur ce script
    echo    ou: convert.bat fichier.md
    pause
    exit /b 1
)

:: Chercher Python (Anaconda en priorite)
set PYTHON=
if exist "%USERPROFILE%\anaconda3\python.exe" (
    set PYTHON=%USERPROFILE%\anaconda3\python.exe
) else if exist "%USERPROFILE%\miniconda3\python.exe" (
    set PYTHON=%USERPROFILE%\miniconda3\python.exe
) else (
    where python >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=python
    ) else (
        where py >nul 2>&1
        if not errorlevel 1 (
            set PYTHON=py
        )
    )
)

if "%PYTHON%"=="" (
    echo [ERREUR] Python non trouve.
    pause
    exit /b 1
)

"%PYTHON%" "%~dp0md2pdf.py" "%~1"

if errorlevel 1 (
    echo.
    echo Conversion echouee.
    pause
    exit /b 1
)

echo.
echo Appuyez sur une touche pour fermer...
pause >nul

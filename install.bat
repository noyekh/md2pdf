@echo off
echo ============================================
echo   Installation de md2pdf
echo ============================================
echo.

:: Vérifier si Python est installé
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo [ERREUR] Python n'est pas installe.
        echo Telechargez-le sur https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set PYTHON=py
) else (
    set PYTHON=python
)

echo [OK] Python trouve
echo.

:: Installer reportlab
echo Installation de reportlab...
%PYTHON% -m pip install --upgrade reportlab

if errorlevel 1 (
    echo.
    echo [ERREUR] Impossible d'installer reportlab.
    echo Essayez: %PYTHON% -m pip install --user reportlab
    pause
    exit /b 1
)

echo.
echo ============================================
echo   Installation terminee !
echo ============================================
echo.
echo Usage:
echo   python md2pdf.py votre_fichier.md
echo.
pause

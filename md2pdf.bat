@echo off
:: Lance l'interface graphique md2pdf
:: Double-cliquez sur ce fichier pour ouvrir l'application

:: Chercher Python (Anaconda en priorite)
set PYTHON=
if exist "%USERPROFILE%\anaconda3\pythonw.exe" (
    set PYTHON=%USERPROFILE%\anaconda3\pythonw.exe
) else if exist "%USERPROFILE%\miniconda3\pythonw.exe" (
    set PYTHON=%USERPROFILE%\miniconda3\pythonw.exe
) else (
    where pythonw >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=pythonw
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
)

if "%PYTHON%"=="" (
    echo Python non trouve.
    echo Installez Python depuis https://www.python.org/downloads/
    pause
    exit /b 1
)

:: Lancer l'interface graphique
start "" "%PYTHON%" "%~dp0md2pdf_gui.pyw" %*

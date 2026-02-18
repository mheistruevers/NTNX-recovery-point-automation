@echo off
:: --- Konfiguration ---
:: Setzen Sie hier den Pfad zu Ihren Python-Skripten
set SCRIPT_DIR=D:\scripts\nutanix
set LOG_FILE=%SCRIPT_DIR%\rp_script_log.txt

:: Wechsel ins Skript-Verzeichnis
cd /d "%SCRIPT_DIR%"

:: Zeitstempel ins Log schreiben (fuer bessere Uebersicht)
echo. >> "%LOG_FILE%"
echo ======================================================== >> "%LOG_FILE%"
echo START: %DATE% %TIME% >> "%LOG_FILE%"
echo ======================================================== >> "%LOG_FILE%"

:: --- OPTION 1: Einzelne VM Sicherung (Standard) ---
:: Dies ruft das Skript auf, das fuer jede VM einzeln einen Snapshot erstellt.
echo Starte rp_single_vm.py... >> "%LOG_FILE%"
python rp_single_vm.py >> "%LOG_FILE%" 2>&1

:: --- OPTION 2: Gruppen-Sicherung mit Consistency Group (Optional) ---
:: Entfernen Sie 'REM' am Anfang der naechsten Zeile, um diese Option zu aktivieren.
:: Stellen Sie sicher, dass Sie Option 1 oben auskommentieren (mit REM), wenn Sie dies nutzen.
REM echo Starte rp_consistency_group.py... >> "%LOG_FILE%"
REM python rp_consistency_group.py >> "%LOG_FILE%" 2>&1

echo ENDE: %DATE% %TIME% >> "%LOG_FILE%"
echo. >> "%LOG_FILE%"
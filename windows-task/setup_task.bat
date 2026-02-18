@echo off
setlocal

:: ==============================================================================
:: KONFIGURATION - BITTE HIER ANPASSEN
:: ==============================================================================

:: Name der Aufgabe in der Aufgabenplanung
set TASK_NAME=Nutanix PC Recovery Point

:: Pfad zum Wrapper-Batch-Skript (Das Skript, das Python startet)
:: WICHTIG: Keine Anfuehrungszeichen hier, diese werden unten gesetzt.
set SCRIPT_PATH=d:\scripts\nutanix\run_rp_script.bat

:: Zeitplan: MINUTE, HOURLY, DAILY, WEEKLY, ONCE, ONSTART, ONLOGON
set SCHEDULE=HOURLY

:: Startzeit im Format HH:mm (24-Stunden-Format)
set START_TIME=16:52

:: Benutzerkonto, unter dem der Task laufen soll.
:: "SYSTEM" hat hohe Rechte und benoetigt kein Passwort (ideal fuer lokale Skripte).
:: Alternativ: "Dom\User" (dann fragt das Skript beim Ausfuehren nach dem Passwort)
set RUN_USER=SYSTEM

:: Optional: Startdatum (Format haengt vom System-Locale ab, z.B. DD/MM/YYYY)
:: Lassen Sie es leer, um ab "heute" zu starten.
set START_DATE=

:: ==============================================================================
:: ENDE DER KONFIGURATION
:: ==============================================================================

echo.
echo ========================================================
echo   Erstelle Windows Aufgabe: "%TASK_NAME%"
echo ========================================================
echo.
echo Konfiguration:
echo   Skript:    %SCRIPT_PATH%
echo   Plan:      %SCHEDULE% um %START_TIME% Uhr
echo   Benutzer:  %RUN_USER%
echo.

:: Pruefen, ob die Datei existiert
if not exist "%SCRIPT_PATH%" (
    echo [FEHLER] Die Datei "%SCRIPT_PATH%" wurde nicht gefunden!
    echo Bitte Pfad korrigieren und erneut starten.
    pause
    exit /b 1
)

:: Befehl zusammenbauen
:: /F erzwingt das Ueberschreiben, falls der Task schon existiert
:: /RL HIGHEST sorgt dafuer, dass der Task mit Admin-Rechten laeuft (wichtig fuer SYSTEM)

if "%START_DATE%"=="" (
    schtasks /create /tn "%TASK_NAME%" /tr "\"%SCRIPT_PATH%\"" /sc %SCHEDULE% /st %START_TIME% /ru "%RUN_USER%" /rl HIGHEST /f
) else (
    schtasks /create /tn "%TASK_NAME%" /tr "\"%SCRIPT_PATH%\"" /sc %SCHEDULE% /st %START_TIME% /sd %START_DATE% /ru "%RUN_USER%" /rl HIGHEST /f
)

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [ERFOLG] Die Aufgabe wurde erfolgreich erstellt!
    echo Sie koennen sie nun in der Aufgabenplanung ^(taskschd.msc^) pruefen.
    taskschd.msc
) else (
    echo.
    echo [FEHLER] Beim Erstellen der Aufgabe ist ein Fehler aufgetreten.
    echo Bitte stellen Sie sicher, dass Sie dieses Skript "Als Administrator" ausfuehren.
)

echo.
pause
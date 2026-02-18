
# Windows Server Automatisierung für Nutanix Recovery Points

Dieses Dokument beschreibt die Einrichtung der automatisierten Ausführung der Nutanix Backup-Skripte (`rp_single_vm.py` oder `rp_consistency_group.py`) über die **Windows Aufgabenplanung (Task Scheduler)**.

Im Repository befinden sich zwei Batch-Dateien, die diesen Prozess vereinfachen.

## Voraussetzungen auf dem Windows Server

1.  **Python 3.x Installation:**
    *   Achten Sie bei der Installation darauf, **"Add Python to PATH"** auszuwählen.
2.  **Python Module installieren:**
    *   `pip install requests urllib3`
3.  **Ordnerstruktur:**
    *   Es wird empfohlen, die Skripte in einem einfachen Pfad ohne Leerzeichen abzulegen (z. B. `C:\Scripts\Nutanix`).

---

## Die Batch-Skripte

### 1. `run_rp_script.bat` (Der Wrapper)
Dieses Skript dient als "Vermittler" zwischen der Windows Aufgabenplanung und Python.
*   **Funktion:** Es setzt das Arbeitsverzeichnis korrekt, führt das gewählte Python-Skript aus und leitet alle Ausgaben (inkl. Fehler) in eine Logdatei (`rp_script_log.txt`) um.
*   **Konfiguration:**
    *   Öffnen Sie die Datei, um den Pfad (`SCRIPT_DIR`) anzupassen.
    *   Standardmäßig wird `rp_single_vm.py` ausgeführt. Entfernen Sie die `REM`-Kommentare im unteren Teil, um stattdessen `rp_consistency_group.py` zu nutzen.

### 2. `setup_task.bat` (Der Installer)
Dieses Skript automatisiert das Anlegen der Windows-Aufgabe mittels `schtasks`.
*   **Funktion:** Erstellt einen Task namens **"Nutanix PC Recovery Point"**, der täglich um **02:00 Uhr** als `SYSTEM`-Benutzer ausgeführt wird.
*   **Konfiguration:**
    *   Öffnen Sie die Datei, um Zeitplan, Startzeit oder den Task-Namen über die Variablen am Anfang anzupassen.

---

## Einrichtung Schritt-für-Schritt

1.  **Dateien kopieren:** Legen Sie die Python-Skripte und die beiden Batch-Dateien in Ihren Zielordner (z. B. `C:\Scripts\Nutanix`).
2.  **Wrapper anpassen:**
    *   Bearbeiten Sie `run_rp_script.bat`.
    *   Prüfen Sie, ob `SCRIPT_DIR` korrekt ist.
3.  **Task installieren:**
    *   Klicken Sie mit der rechten Maustaste auf `setup_task.bat` und wählen Sie **"Als Administrator ausführen"**.
    *   Das Skript bestätigt die erfolgreiche Erstellung des Tasks.
4.  **Testen:**
    *   Starten Sie `run_rp_script.bat` einmal manuell per Doppelklick.
    *   Prüfen Sie, ob die Datei `rp_script_log.txt` erstellt wurde und "Erfolg" meldet.
    *   Der Task wird nun automatisch gemäß Zeitplan ausgeführt.

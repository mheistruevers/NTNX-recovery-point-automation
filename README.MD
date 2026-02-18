
# Nutanix Prism Central - Recovery Point Automatisierung

Diese Sammlung enthält Python-Skripte zur automatisierten Erstellung von Recovery Points (Snapshots) für virtuelle Maschinen in Nutanix Prism Central unter Verwendung der v4 API.

### Der Anwendungsfall (Use Case)
Diese Lösung wurde primär entwickelt, um **zusätzliche lokale Snapshots** (z. B. stündlich) für virtuelle Maschinen zu erstellen, die bereits durch eine **synchrone Replikation** (Protection Policy) geschützt sind. Da Prism Central aktuell nicht mehrere konkurrierende Protection Policies für dieselbe VM erlaubt, schließen diese Skripte die Lücke, indem sie zeitgesteuerte "On-Demand" Snapshots erzeugen, ohne die bestehende Replikation zu stören.

Das Besondere an diesen Skripten ist die **dynamische Filterung mittels Kategorien**. Anstatt statische Listen von VMs zu pflegen, weisen Sie in Prism Central einfach die entsprechende Kategorie (z. B. `Backup:Gold`) einer VM zu, und das Skript berücksichtigt diese automatisch beim nächsten Lauf.

## Voraussetzungen

*   **Python 3.x**
*   Python-Modul `requests` (`pip install requests`)
*   Netzwerkzugriff auf Prism Central (Port 9440)
*   Benutzer mit entsprechenden Rechten (Admin oder Operator mit Backup-Rechten)

---

## Enthaltene Skripte

### 1. Einzel-VM Sicherung (`rp_single_vm.py`) - *Empfohlen für Standard-Backups*
Dieses Skript ist die robusteste und flexibelste Variante.
*   **Funktion:** Ermittelt alle VMs der Kategorie und erstellt **nacheinander** für jede VM einen individuellen Recovery Point.
*   **Vorteil:**
    *   **Cluster-Unabhängig:** Sichert problemlos VMs, die auf verschiedenen Clustern verteilt sind.
    *   **Robust:** Fehler bei einer VM blockieren nicht die Sicherung der anderen.
    *   Keine Limits bezüglich Consistency Groups (CGs).

### 2. Gruppen-Sicherung (`rp_consistency_group.py`) - *Nur für spezielle Anforderungen*
Nutzen Sie dieses Skript **nur**, wenn Sie zwingend "Atomic Snapshots" benötigen (z. B. Webserver und Datenbank müssen exakt zeitgleich gesichert werden).

*   **Funktion:** Erstellt einen **Composite Recovery Point** für alle VMs gleichzeitig.
*   **Logik:** Verwaltet automatisch eine Consistency Group (CG) in Prism Central.
*   **⚠️ Wichtige Einschränkungen:**
    *   **Ein Cluster:** Alle VMs in einer Consistency Group müssen auf demselben Nutanix Cluster (Prism Element) laufen. Sind VMs aus verschiedenen Clustern in der Kategorie, schlägt die Erstellung fehl (422 Unprocessable Entity).
    *   **Limitierungen:** Das Skript prüft **nicht** die maximalen Limits für CGs (z. B. max. Anzahl VMs oder vDisks pro Gruppe). Konsultieren Sie hierfür die Nutanix Limits-Dokumentation.
    *   **Empfehlung:** Nutzen Sie dies nur für kleine, logisch zusammengehörige Gruppen (Applikations-Stacks).

---

## Konfiguration

Am Anfang beider Skripte befindet sich ein Konfigurationsblock, der vor der Ausführung angepasst werden muss:

```python
# --- KONFIGURATION ---
PC_IP = "172.23.0.5"         # IP von Prism Central
PC_USER = "admin"            # Benutzer
PC_PASSWORD = "password"     # Passwort

# Filter-Kategorie (Muss in PC existieren)
CAT_KEY = "MH"               # Schlüssel der Kategorie
CAT_VALUE = "DR-PP_RPO-1h"   # Wert der Kategorie

# Einstellungen
RP_NAME_PREFIX = "Script-Snap"  # Präfix für den Snapshot-Namen
RETENTION_DAYS = 2              # Aufbewahrungsdauer in Tagen
```

### Hinweis zu API-Versionen
Die API-Endpunkte sind als Variablen im Skriptkopf definiert (z. B. `.../v4.0/config/...`). Sollten Sie in Zukunft neuere API-Versionen (z. B. **v4.1** oder **v4.2**) nutzen wollen, können Sie diese URLs einfach im Skript anpassen, ohne die Logik ändern zu müssen.

---

## Automatisierung

Die Skripte sind dafür ausgelegt, regelmäßig (z. B. täglich) ausgeführt zu werden.

### Linux (Cronjob)
Auf einem Linux-System können Sie die Ausführung einfach über Crontab steuern:

```bash
# Beispiel: Täglich um 02:00 Uhr
0 2 * * * /usr/bin/python3 /opt/scripts/nutanix/rp_single_vm.py >> /var/log/nutanix_backup.log 2>&1
```

### Windows (Aufgabenplanung / Task Scheduler)
Für Windows-Systeme liegt diesem Repository ein Hilfs-Paket bei.
Schauen Sie in den Ordner **`windows-task`**.

Dort finden Sie:
*   `setup_task.bat`: Ein Installationsskript, das den Windows Task ("Nutanix PC Recovery Point") automatisch mit den richtigen Rechten anlegt.
*   `run_rp_script.bat`: Ein Wrapper-Skript, das die Python-Umgebung lädt und Logs schreibt.

---

## Funktionsweise & Fehlerbehebung

*   **Client-Side Filtering:** Die Skripte laden die VM-Liste (mit Pagination) und filtern lokal nach der Kategorie. Dies umgeht bekannte "500 Internal Server Error" Probleme bei serverseitigen API-Filtern.
*   **400 Bad Request:** Tritt oft bei fehlenden Headern auf. Die Skripte generieren automatisch eine `NTNX-Request-Id` (UUID), um dies zu verhindern.
*   **422 Unprocessable Entity (Nur CG Skript):**
    *   Bedeutet meistens, dass VMs aus **unterschiedlichen Clustern** in der Kategorie sind (nicht erlaubt für eine CG).
    *   Oder eine VM ist bereits Mitglied einer anderen Consistency Group.

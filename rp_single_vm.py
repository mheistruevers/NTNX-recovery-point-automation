import requests
import json
import urllib3
import uuid
from datetime import datetime, timedelta

# Unterdrückt SSL Warnungen (für selbst-signierte Zertifikate)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- KONFIGURATION ---
PC_IP = "10.1.2.3"
PC_USER = "admin"
PC_PASSWORD = "password"

# Die gewünschte Kategorie (Key und Value getrennt)
CAT_KEY = "Kategorie-Key"
CAT_VALUE = "Kategorie-Value"

# Recovery Point Einstellungen (Name und Retention)
RP_NAME_PREFIX = "Script-Snap"
RETENTION_DAYS = 2  # <-- NEU: Hier Anzahl der Tage definieren (z.B. 1, 7, 30)

# --- ENDPOINTS ---
BASE_URL = f"https://{PC_IP}:9440/api"
URL_CATEGORIES = f"{BASE_URL}/prism/v4.0/config/categories"
URL_VMS = f"{BASE_URL}/vmm/v4.0/ahv/config/vms"
URL_CREATE_RP = f"{BASE_URL}/dataprotection/v4.0/config/recovery-points"

def get_auth_headers():
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "NTNX-Request-Id": str(uuid.uuid4()) # UUID für jeden Request neu generieren
    }

def get_category_ext_id(key, value):
    print(f"Suche nach Kategorie-UUID für {key}:{value}...")
    params = { "$filter": f"key eq '{key}'" }
    try:
        response = requests.get(URL_CATEGORIES, auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), params=params, verify=False)
        response.raise_for_status()
        for item in response.json().get('data', []):
            if item.get('value') == value:
                return item.get('extId')
        print(f"Fehler: Kategorie nicht gefunden.")
        return None
    except Exception as e:
        print(f"Fehler bei Kategorie-Suche: {e}")
        return None

def get_vms_by_category_client_side(category_ext_id):
    print(f"Suche VMs für Kategorie-UUID: {category_ext_id}...")
    vm_list = []
    page = 0
    limit = 100 

    while True:
        params = {"$select": "extId,name,categories", "$limit": limit, "$page": page}
        try:
            response = requests.get(URL_VMS, auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), params=params, verify=False)
            response.raise_for_status()
            data = response.json().get('data', [])
            if not data: break

            for vm in data:
                for cat in vm.get('categories', []):
                    if cat.get('extId') == category_ext_id:
                        vm_list.append({"name": vm.get('name'), "extId": vm.get('extId')})
                        break
            if len(data) < limit: break
            page += 1
        except Exception as e:
            print(f"Fehler beim VM-Abruf: {e}")
            return []
    return vm_list

def create_single_recovery_point(vm):
    """ Erstellt einen RP für GENAU EINE VM """
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d_%H-%M-%S")

    # Name enthält jetzt den VM-Namen für bessere Übersicht
    rp_name = f"{RP_NAME_PREFIX}-{vm['name']}-{timestamp_str}"

    # --- DYNAMISCHE EXPIRATION BERECHNUNG ---
    # Aktuelle Zeit + Anzahl der Tage aus der Konfiguration
    expire_date = now + timedelta(days=RETENTION_DAYS)
    expiration_time_iso = expire_date.isoformat() + "Z"

    # Payload enthält nur EINE VM
    payload = {
        "name": rp_name,
        "expirationTime": expiration_time_iso,
        "recoveryPointType": "CRASH_CONSISTENT",
        "vmRecoveryPoints": [
            { "vmExtId": vm['extId'] }
        ]
    }

    print(f"  -> Siche VM '{vm['name']}' ... ", end="")

    try:
        # WICHTIG: Neue Request-ID für jeden Aufruf!
        headers = get_auth_headers()
        response = requests.post(URL_CREATE_RP, auth=(PC_USER, PC_PASSWORD), headers=headers, json=payload, verify=False)

        if response.status_code >= 400:
            print(f"FEHLER {response.status_code}: {response.text}")
        else:
            task_id = response.json().get('data', {}).get('extId', 'unbekannt')
            print(f"OK (Task: {task_id})")

    except Exception as e:
        print(f"EXCEPTION: {e}")

# --- START ---
if __name__ == "__main__":
    cat_id = get_category_ext_id(CAT_KEY, CAT_VALUE)

    if cat_id:
        vms = get_vms_by_category_client_side(cat_id)

        if vms:
            print(f"Starte Sicherung für {len(vms)} VMs sequenziell:")
            for vm in vms:
                create_single_recovery_point(vm)
            print("Fertig.")
        else:
            print("Keine VMs gefunden.")
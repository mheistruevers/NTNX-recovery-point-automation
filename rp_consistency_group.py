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

# Consistency Group Name (Wird erstellt, falls nicht vorhanden)
CG_NAME = "CG-Script-Auto-Group"

# Recovery Point Einstellungen (Name und Retention)
RP_NAME_PREFIX = "Script-Group-Snap"
RETENTION_DAYS = 2

# --- ENDPOINTS ---
BASE_URL = f"https://{PC_IP}:9440/api"
URL_CATEGORIES = f"{BASE_URL}/prism/v4.0/config/categories"
URL_VMS = f"{BASE_URL}/vmm/v4.0/ahv/config/vms"
URL_CGS = f"{BASE_URL}/dataprotection/v4.0/config/consistency-groups"
URL_CREATE_RP = f"{BASE_URL}/dataprotection/v4.0/config/recovery-points"

def get_auth_headers(etag=None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "NTNX-Request-Id": str(uuid.uuid4())
    }
    if etag:
        headers["If-Match"] = etag
    return headers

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

def get_consistency_group(name):
    print(f"Prüfe Existenz der Consistency Group '{name}'...")
    page = 0
    limit = 50
    while True:
        params = {"$limit": limit, "$page": page}
        try:
            response = requests.get(URL_CGS, auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), params=params, verify=False)
            response.raise_for_status()
            data = response.json().get('data', [])
            if not data: break
            for cg in data:
                if cg.get('name') == name:
                    cg_ext_id = cg.get('extId')
                    detail_resp = requests.get(f"{URL_CGS}/{cg_ext_id}", auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), verify=False)
                    return detail_resp.json().get('data'), detail_resp.headers.get('ETag')
            if len(data) < limit: break
            page += 1
        except Exception as e:
            print(f"Fehler beim CG-Abruf: {e}")
            return None, None
    return None, None

def create_consistency_group(name, vms):
    """ Erstellt eine neue CG mit den initialen VMs """
    print(f"Erstelle neue Consistency Group '{name}'...")

    # Payload muss VOR dem try-Block definiert werden!
    members = [{"entityExtId": vm['extId'], "entityType": "VM"} for vm in vms]

    payload = {
        "name": name,
        "members": members
    }

    try:
        response = requests.post(URL_CGS, auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), json=payload, verify=False)
        response.raise_for_status()
        new_id = response.json().get('data', {}).get('extId')
        print(f"CG erstellt. ID: {new_id}")
        return new_id
    except Exception as e:
        print(f"Fehler beim Erstellen der CG: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"DETAILS: {e.response.text}")
        return None

def update_consistency_group(cg_data, etag, target_vms):
    cg_id = cg_data.get('extId')
    current_members = cg_data.get('members', [])
    current_vm_ids = set()
    for member in current_members:
        if member.get('entityType') == 'VM':
            current_vm_ids.add(member.get('entityExtId'))
    target_vm_ids = set(vm['extId'] for vm in target_vms)

    if target_vm_ids.issubset(current_vm_ids):
        print("CG ist aktuell.")
        return True

    print("CG muss aktualisiert werden...")
    all_ids = current_vm_ids.union(target_vm_ids)
    new_members_payload = [{"entityExtId": vid, "entityType": "VM"} for vid in all_ids]
    payload = { "name": cg_data.get('name'), "members": new_members_payload }

    try:
        response = requests.put(f"{URL_CGS}/{cg_id}", auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(etag), json=payload, verify=False)
        response.raise_for_status()
        print("CG aktualisiert.")
        return True
    except Exception as e:
        print(f"Fehler Update CG: {e}")
        return False

# --- KORRIGIERTE FUNKTION ---
def create_composite_recovery_point(vms, cg_ext_id):
    """ Erstellt einen RP mit Referenz auf die Consistency Group """
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d_%H-%M-%S")
    rp_name = f"{RP_NAME_PREFIX}-{timestamp_str}"

    expire_date = now + timedelta(days=RETENTION_DAYS)

    vm_payload = [{"vmExtId": vm['extId']} for vm in vms]

    payload = {
        "name": rp_name,
        "expirationTime": expire_date.isoformat() + "Z",
        "recoveryPointType": "CRASH_CONSISTENT",
        "vmRecoveryPoints": vm_payload,
        # Die CG muss explizit genannt werden!
        "consistencyGroupExtId": cg_ext_id 
    }

    print(f"Erstelle RP '{rp_name}' für CG {cg_ext_id}...")
    # Debug:
    # print(json.dumps(payload, indent=2))

    try:
        response = requests.post(URL_CREATE_RP, auth=(PC_USER, PC_PASSWORD), headers=get_auth_headers(), json=payload, verify=False)

        if response.status_code >= 400:
            print(f"FEHLER {response.status_code}: {response.text}")
        else:
            task_id = response.json().get('data', {}).get('extId', 'unbekannt')
            print(f"ERFOLG! Task ID: {task_id}")

    except Exception as e:
        print(f"EXCEPTION: {e}")

# --- START ---
if __name__ == "__main__":
    cat_id = get_category_ext_id(CAT_KEY, CAT_VALUE)
    if not cat_id: exit(1)

    target_vms = get_vms_by_category_client_side(cat_id)
    if not target_vms:
        print("Keine VMs gefunden.")
        exit(0)

    print(f"Ziel-VMs: " + ", ".join([v['name'] for v in target_vms]))

    # CG Management
    cg_data, cg_etag = get_consistency_group(CG_NAME)

    final_cg_id = None
    if cg_data:
        if update_consistency_group(cg_data, cg_etag, target_vms):
            final_cg_id = cg_data.get('extId')
    else:
        final_cg_id = create_consistency_group(CG_NAME, target_vms)

    # Snapshot
    if final_cg_id:
        create_composite_recovery_point(target_vms, final_cg_id)
    else:
        print("Fehler: Keine gültige CG ID vorhanden.")
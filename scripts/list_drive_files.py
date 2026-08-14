#!/usr/bin/env python3
"""Lista todos los archivos creados por el ETL en las carpetas de Google Drive."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.gsheet_conn import get_access_token
import requests

FOLDERS = [
    ("biciscargapedidos", "1wu96FFLKTIQ1JuDdq2XoqmbX75OXluAH"),
    ("crediticios",        "1ddYePI3kDopGzwb5N_3VI7FNi8YRhJ_b"),
    ("transporteplanta",   "1-Ce53rqR1WvdIUjaqeclrGd-RYYH5mzs"),
    ("transportes_gsheet", "1A1N9ze9hwMuvPDtIk8-UsYLGtsleKE6n"),
    ("transportes_excel",  "1pcO1k8X2nzpnNo93KdDZaZ1_ihsFQkqW"),
    ("gestioncompras",     "1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7"),
]

def list_files_in_folder(folder_id, token):
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "q": f"'{folder_id}' in parents and trashed = false",
        "fields": "files(id, name, mimeType, size, createdTime, modifiedTime, owners(emailAddress))",
        "supportsAllDrives": "true",
        "includeItemsFromAllDrives": "true",
        "pageSize": 100,
    }
    resp = requests.get(
        "https://www.googleapis.com/drive/v3/files",
        headers=headers, params=params
    )
    if resp.status_code != 200:
        print(f"  [ERROR] {resp.status_code}: {resp.text[:200]}")
        return []
    return resp.json().get("files", [])

def format_size(size_str):
    if not size_str:
        return "?"
    size = int(size_str)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"

def get_folder_name(folder_id, token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(
        f"https://www.googleapis.com/drive/v3/files/{folder_id}",
        headers=headers,
        params={"fields": "name", "supportsAllDrives": "true"}
    )
    if resp.status_code == 200:
        return resp.json().get("name", folder_id)
    return folder_id

def list_my_drive_files(token):
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "q": "'me' in owners and trashed = false",
        "fields": "files(id, name, mimeType, size, createdTime, owners(emailAddress), parents)",
        "pageSize": 200,
    }
    all_files = []
    while True:
        resp = requests.get("https://www.googleapis.com/drive/v3/files", headers=headers, params=params)
        if resp.status_code != 200:
            print(f"  [ERROR] My Drive: {resp.status_code} - {resp.text[:200]}")
            break
        data = resp.json()
        all_files.extend(data.get("files", []))
        if "nextPageToken" in data:
            params["pageToken"] = data["nextPageToken"]
        else:
            break
    return all_files

def list_trash_files(token):
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "q": "trashed = true",
        "fields": "files(id, name, mimeType, size)",
        "pageSize": 200,
    }
    resp = requests.get("https://www.googleapis.com/drive/v3/files", headers=headers, params=params)
    if resp.status_code != 200:
        print(f"  [ERROR] Trash: {resp.status_code}")
        return []
    return resp.json().get("files", [])

def get_storage_quota(token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get("https://www.googleapis.com/drive/v3/about?fields=storageQuota", headers=headers)
    if resp.status_code == 200:
        return resp.json().get("storageQuota", {})
    return {}

def main():
    token = get_access_token()
    if not token:
        print("[ERROR] No se pudo obtener token de Google Drive")
        sys.exit(1)

    quota = get_storage_quota(token)
    print(f"  CUOTA DE ALMACENAMIENTO")
    print(f"  Límite:     {format_size(quota.get('limit', '0'))}")
    print(f"  Usado:      {format_size(quota.get('usage', '0'))}")
    if quota.get('usageInDrive'):
        print(f"  - Drive:    {format_size(quota['usageInDrive'])}")
    if quota.get('usageInDriveTrash'):
        print(f"  - Papelera: {format_size(quota['usageInDriveTrash'])}")

    total_files = 0
    total_size = 0

    print(f"\n{'='*70}")
    print(f"  CARPETAS COMPARTIDAS (archivos del ETL)")
    print(f"{'='*70}")

    for tablero, folder_id in FOLDERS:
        folder_name = get_folder_name(folder_id, token)
        print(f"\n  {tablero} → {folder_name}")
        files = list_files_in_folder(folder_id, token)
        if not files:
            print("    (sin archivos)")
            continue
        for f in files:
            size_fmt = format_size(f.get("size"))
            owner_email = f.get("owners", [{}])[0].get("emailAddress", "?")
            print(f"    [{size_fmt:>8s}] {f['name']}")
            total_files += 1
            if f.get("size"):
                total_size += int(f.get("size", 0))

    print(f"\n{'='*70}")
    print(f"  MY DRIVE - ARCHIVOS PROPIOS DE LA SERVICE ACCOUNT")
    print(f"{'='*70}")
    mydrive = list_my_drive_files(token)
    mydrive_size = 0
    if not mydrive:
        print("  (sin archivos propios)")
    else:
        for f in mydrive:
            size_fmt = format_size(f.get("size"))
            print(f"    [{size_fmt:>8s}] {f['name']} ({f.get('mimeType','').split('/')[-1]})")
            total_files += 1
            mydrive_size += int(f.get("size", 0))
            if f.get("size"):
                total_size += int(f.get("size", 0))
        print(f"\n  Subtotal My Drive: {format_size(str(mydrive_size))}")

    print(f"\n{'='*70}")
    print(f"  PAPELERA (trashed)")
    print(f"{'='*70}")
    trash = list_trash_files(token)
    trash_size = 0
    if not trash:
        print("  (papelera vacía)")
    else:
        for f in trash:
            size_fmt = format_size(f.get("size"))
            print(f"    [{size_fmt:>8s}] {f['name']}")
            trash_size += int(f.get("size", 0))
        print(f"\n  Subtotal Papelera: {format_size(str(trash_size))}")

    print(f"\n{'='*70}")
    print(f"  RESUMEN GENERAL")
    print(f"{'='*70}")
    print(f"  Archivos en carpetas compartidas: {total_files - len(mydrive)}")
    print(f"  Archivos en My Drive:             {len(mydrive)}")
    print(f"  Archivos en Papelera:             {len(trash)}")
    print(f"  Total espacio (sin papelera):     {format_size(str(total_size))}")
    print(f"  Cuota usada (según Google):       {format_size(quota.get('usage', '0'))}")
    print()

if __name__ == "__main__":
    main()

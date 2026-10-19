import io
import os
import json
import pandas as pd
import requests
from lib.gsheet_conn import get_access_token
from lib.etl_logger import log_info


def upload_to_drive(df, folder_id, file_name):
    try:
        log_info(f"[DRIVE EXPORT] Preparando Excel para '{file_name}'...")

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Datos')

        excel_data = output.getvalue()
        output.close()

        access_token = get_access_token()
        if not access_token:
            log_info("[ERROR] No se pudo obtener el token de acceso para Drive.")
            return False

        headers = {"Authorization": f"Bearer {access_token}"}

        search_url = "https://www.googleapis.com/drive/v3/files"
        query = f"name = '{file_name}.xlsx' and '{folder_id}' in parents and trashed = false"
        params = {
            "q": query,
            "fields": "files(id, name)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true"
        }

        resp = requests.get(search_url, headers=headers, params=params)
        if resp.status_code != 200:
            log_info(f"[ERROR] Error al buscar archivo en Drive: {resp.status_code}")
            return False

        files = resp.json().get('files', [])
        file_id = files[0]['id'] if files else None

        if file_id:
            log_info(f"[DRIVE EXPORT] Actualizando archivo existente (ID: {file_id})...")
            upload_url = f"https://www.googleapis.com/upload/drive/v3/files/{file_id}?uploadType=media&supportsAllDrives=true"
            headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            resp = requests.patch(upload_url, headers=headers, data=excel_data)
            if resp.status_code not in [200, 204]:
                log_info(f"[WARN] Drive update fall\u00f3 ({resp.status_code}), guardando localmente...")
                os.makedirs('exports/drive', exist_ok=True)
                local_path = f"exports/drive/{file_name}.xlsx"
                with open(local_path, 'wb') as f:
                    f.write(excel_data)
                log_info(f"[LOCAL] Guardado en: {local_path}")
                return True
        else:
            log_info(f"[DRIVE EXPORT] Creando nuevo archivo en folder '{folder_id}'...")

            drive_id_param = ""
            try:
                folder_resp = requests.get(
                    f"https://www.googleapis.com/drive/v3/files/{folder_id}",
                    headers={"Authorization": f"Bearer {access_token}"},
                    params={"fields": "id,driveId", "supportsAllDrives": "true"}
                )
                if folder_resp.status_code == 200:
                    folder_data = folder_resp.json()
                    if "driveId" in folder_data:
                        drive_id_param = f"&driveId={folder_data['driveId']}"
            except Exception:
                pass

            metadata = {
                "name": f"{file_name}.xlsx",
                "parents": [folder_id],
                "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            }

            upload_url = f"https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true{drive_id_param}"
            boundary = "-------314159265358979323846"
            headers["Content-Type"] = f"multipart/related; boundary={boundary}"

            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}\r\n"
                "Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n"
            ).encode('utf-8')

            body += excel_data
            body += f"\r\n--{boundary}--".encode('utf-8')

            resp = requests.post(upload_url, headers=headers, data=body)

        if resp.status_code in [200, 204]:
            log_info(f"[DRIVE EXPORT] OK: '{file_name}.xlsx' subido correctamente.")
            return True
        else:
            log_info(f"[WARN] Drive fall\u00f3 ({resp.status_code}), guardando localmente...")
            os.makedirs('exports/drive', exist_ok=True)
            local_path = f"exports/drive/{file_name}.xlsx"
            with open(local_path, 'wb') as f:
                f.write(excel_data)
            log_info(f"[LOCAL] Guardado en: {local_path}")
            return True

    except Exception as e:
        log_info(f"[ERROR] Exception en upload_to_drive: {e}")
        import traceback
        traceback.print_exc()
        return False


def upload_csv_to_drive(df, folder_id, file_name):
    try:
        log_info(f"[DRIVE CSV EXPORT] Preparando CSV para '{file_name}'...")

        csv_data = df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8-sig')

        access_token = get_access_token()
        if not access_token:
            log_info("[ERROR] No se pudo obtener el token de acceso para Drive.")
            return False

        headers = {"Authorization": f"Bearer {access_token}"}

        search_url = "https://www.googleapis.com/drive/v3/files"
        query = f"name = '{file_name}.csv' and '{folder_id}' in parents and trashed = false"
        params = {
            "q": query,
            "fields": "files(id, name)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true"
        }

        resp = requests.get(search_url, headers=headers, params=params)
        if resp.status_code != 200:
            log_info(f"[ERROR] Error al buscar archivo en Drive: {resp.status_code}")
            return False

        files = resp.json().get('files', [])
        file_id = files[0]['id'] if files else None

        if file_id:
            log_info(f"[DRIVE CSV EXPORT] Actualizando archivo existente (ID: {file_id})...")
            upload_url = f"https://www.googleapis.com/upload/drive/v3/files/{file_id}?uploadType=media&supportsAllDrives=true"
            headers["Content-Type"] = "text/csv; charset=utf-8-sig"
            resp = requests.patch(upload_url, headers=headers, data=csv_data)
            if resp.status_code not in [200, 204]:
                log_info(f"[WARN] Drive update fall\u00f3 ({resp.status_code}), guardando localmente...")
                os.makedirs('exports/drive', exist_ok=True)
                local_path = f"exports/drive/{file_name}.csv"
                with open(local_path, 'wb') as f:
                    f.write(csv_data)
                log_info(f"[LOCAL] Guardado en: {local_path}")
                return True
        else:
            log_info(f"[DRIVE CSV EXPORT] Creando nuevo archivo en folder '{folder_id}'...")

            drive_id_param = ""
            try:
                folder_resp = requests.get(
                    f"https://www.googleapis.com/drive/v3/files/{folder_id}",
                    headers={"Authorization": f"Bearer {access_token}"},
                    params={"fields": "id,driveId", "supportsAllDrives": "true"}
                )
                if folder_resp.status_code == 200:
                    folder_data = folder_resp.json()
                    if "driveId" in folder_data:
                        drive_id_param = f"&driveId={folder_data['driveId']}"
            except Exception:
                pass

            metadata = {
                "name": f"{file_name}.csv",
                "parents": [folder_id],
                "mimeType": "text/csv; charset=utf-8-sig"
            }

            upload_url = f"https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true{drive_id_param}"
            boundary = "-------314159265358979323846"
            headers["Content-Type"] = f"multipart/related; boundary={boundary}"

            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}\r\n"
                "Content-Type: text/csv; charset=utf-8-sig\r\n\r\n"
            ).encode('utf-8')

            body += csv_data
            body += f"\r\n--{boundary}--".encode('utf-8')

            resp = requests.post(upload_url, headers=headers, data=body)

        if resp.status_code in [200, 204]:
            log_info(f"[DRIVE CSV EXPORT] OK: '{file_name}.csv' subido correctamente.")
            return True
        else:
            log_info(f"[WARN] Drive fall\u00f3 ({resp.status_code}), guardando localmente...")
            os.makedirs('exports/drive', exist_ok=True)
            local_path = f"exports/drive/{file_name}.csv"
            with open(local_path, 'wb') as f:
                f.write(csv_data)
            log_info(f"[LOCAL] Guardado en: {local_path}")
            return True

    except Exception as e:
        log_info(f"[ERROR] Exception en upload_csv_to_drive: {e}")
        import traceback
        traceback.print_exc()
        return False


def upload_json_to_drive(df, folder_id, file_name):
    try:
        log_info(f"[DRIVE JSON EXPORT] Preparando JSON para '{file_name}'...")

        if isinstance(df, list):
            json_data = json.dumps(df, ensure_ascii=False, indent=2, default=str)
        else:
            json_data = df.to_json(orient='records', date_format='iso', indent=2, force_ascii=False)
        json_bytes = json_data.encode('utf-8')

        access_token = get_access_token()
        if not access_token:
            log_info("[ERROR] No se pudo obtener el token de acceso para Drive.")
            return False

        headers = {"Authorization": f"Bearer {access_token}"}

        search_url = "https://www.googleapis.com/drive/v3/files"
        query = f"name = '{file_name}.json' and '{folder_id}' in parents and trashed = false"
        params = {
            "q": query,
            "fields": "files(id, name)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true"
        }

        resp = requests.get(search_url, headers=headers, params=params)
        if resp.status_code != 200:
            log_info(f"[ERROR] Error al buscar archivo en Drive: {resp.status_code}")
            return False

        files = resp.json().get('files', [])
        file_id = files[0]['id'] if files else None

        if file_id:
            log_info(f"[DRIVE JSON EXPORT] Actualizando archivo existente (ID: {file_id})...")
            upload_url = f"https://www.googleapis.com/upload/drive/v3/files/{file_id}?uploadType=media&supportsAllDrives=true"
            headers["Content-Type"] = "application/json"
            resp = requests.patch(upload_url, headers=headers, data=json_bytes)
            if resp.status_code not in [200, 204]:
                log_info(f"[WARN] Drive update fall\u00f3 ({resp.status_code}), guardando localmente...")
                os.makedirs('exports/drive', exist_ok=True)
                local_path = f"exports/drive/{file_name}.json"
                with open(local_path, 'wb') as f:
                    f.write(json_bytes)
                log_info(f"[LOCAL] Guardado en: {local_path}")
                return True
        else:
            log_info(f"[DRIVE JSON EXPORT] Creando nuevo archivo en folder '{folder_id}'...")

            drive_id_param = ""
            try:
                folder_resp = requests.get(
                    f"https://www.googleapis.com/drive/v3/files/{folder_id}",
                    headers={"Authorization": f"Bearer {access_token}"},
                    params={"fields": "id,driveId", "supportsAllDrives": "true"}
                )
                if folder_resp.status_code == 200:
                    folder_data = folder_resp.json()
                    if "driveId" in folder_data:
                        drive_id_param = f"&driveId={folder_data['driveId']}"
            except Exception:
                pass

            metadata = {
                "name": f"{file_name}.json",
                "parents": [folder_id],
                "mimeType": "application/json"
            }

            upload_url = f"https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true{drive_id_param}"
            boundary = "-------314159265358979323846"
            headers["Content-Type"] = f"multipart/related; boundary={boundary}"

            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}\r\n"
                "Content-Type: application/json\r\n\r\n"
            ).encode('utf-8')

            body += json_bytes
            body += f"\r\n--{boundary}--".encode('utf-8')

            resp = requests.post(upload_url, headers=headers, data=body)

        if resp.status_code in [200, 204]:
            log_info(f"[DRIVE JSON EXPORT] OK: '{file_name}.json' subido correctamente.")
            return True
        else:
            log_info(f"[WARN] Drive fall\u00f3 ({resp.status_code}), guardando localmente...")
            os.makedirs('exports/drive', exist_ok=True)
            local_path = f"exports/drive/{file_name}.json"
            with open(local_path, 'wb') as f:
                f.write(json_bytes)
            log_info(f"[LOCAL] Guardado en: {local_path}")
            return True

    except Exception as e:
        log_info(f"[ERROR] Exception en upload_json_to_drive: {e}")
        import traceback
        traceback.print_exc()
        return False

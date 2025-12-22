import os
from datetime import datetime
from pathlib import Path
from googleapiclient.discovery import build
from google.oauth2 import service_account

SCOPES  = ['https://www.googleapis.com/auth/drive.file']
FOLDER  = 'PhoneRepairInventoryBackups'   # will be created in Drive

def _drive_service():
    creds = service_account.Credentials.from_service_account_file(
        Path(__file__).with_name('service_account.json'), scopes=SCOPES)
    return build('drive', 'v3', credentials=creds)

def _get_or_create_folder(service):
    resp = service.files().list(q=f"name='{FOLDER}' and mimeType='application/vnd.google-apps.folder' and trashed=false",
                               spaces='drive', fields='files(id)').execute()
    if resp['files']:
        return resp['files'][0]['id']
    folder = service.files().create(body={'name': FOLDER, 'mimeType': 'application/vnd.google-apps.folder'},
                                   fields='id').execute()
    return folder['id']

def nightly_backup():
    """Upload current-month DB if changed since last backup."""
    from config import DB_ENCRYPTED_PATH, SALT_PATH
    service = _drive_service()
    folder_id = _get_or_create_folder(service)

    for local_file in (DB_ENCRYPTED_PATH, SALT_PATH):
        name = f"nightly-{local_file.name}-{datetime.utcnow().strftime('%Y%m%d')}"
        media = MediaFileUpload(local_file, mimetype='application/octet-stream')
        service.files().create(body={'name': name, 'parents': [folder_id]},
                              media_body=media,
                              fields='id').execute()
    print('[GDRIVE] Nightly backup uploaded')

def month_end_backup():
    """Keep one copy per month forever."""
    from config import DB_ENCRYPTED_PATH, SALT_PATH
    service = _drive_service()
    folder_id = _get_or_create_folder(service)

    month = datetime.utcnow().strftime('%Y-%m')
    for local_file in (DB_ENCRYPTED_PATH, SALT_PATH):
        name = f"month-end-{local_file.name}-{month}"
        # delete older month-end with same prefix
        q = f"name contains 'month-end-{local_file.name}-{month}' and '{folder_id}' in parents"
        old = service.files().list(q=q, spaces='drive', fields='files(id)').execute()
        for f in old['files']:
            service.files().delete(fileId=f['id']).execute()
        media = MediaFileUpload(local_file, mimetype='application/octet-stream')
        service.files().create(body={'name': name, 'parents': [folder_id]},
                              media_body=media,
                              fields='id').execute()
    print('[GDRIVE] Month-end backup uploaded')
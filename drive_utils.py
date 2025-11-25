# drive_utils.py
from __future__ import print_function
import os.path
import mimetypes
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Use only these permissions
SCOPES = ['https://www.googleapis.com/auth/drive.file']

TOKEN_PATH = "token.pickle"
CREDENTIAL_PATH = "credential.json"

# ---------- AUTH ----------
def get_drive_service():
    """Authenticate and return a Google Drive service client."""
    creds = None

    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    # Re-authenticate if token missing or invalid
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIAL_PATH):
                raise FileNotFoundError(
                    f"Missing {CREDENTIAL_PATH}. Please download your OAuth credentials from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIAL_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save the credentials for next time
        with open(TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    service = build('drive', 'v3', credentials=creds)
    return service

# ---------- UPLOAD ----------
def upload_to_drive(file_path, folder_id):
    """Uploads a file to a specific Google Drive folder."""
    service = get_drive_service()

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    file_name = os.path.basename(file_path)
    mime_type, _ = mimetypes.guess_type(file_path)
    mime_type = mime_type or "application/octet-stream"

    file_metadata = {"name": file_name, "parents": [folder_id]}
    media = MediaFileUpload(file_path, mimetype=mime_type, resumable=True)

    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id"
    ).execute()

    file_id = file.get("id")
    drive_url = f"https://drive.google.com/file/d/{file_id}/view?usp=drivesdk"
    return drive_url

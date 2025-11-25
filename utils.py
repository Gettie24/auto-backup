# utils.py
import json, os, time

CONFIG_FILE = "config.json"
HISTORY_FILE = "history.json"
META_FILE = "history_meta.json"  # Track last used Drive folder ID


# ---------- CONFIG MANAGEMENT ----------
def load_config():
    """Load configuration from config.json or create default."""
    if not os.path.exists(CONFIG_FILE):
        default = {
            "watch_folder": "",
            "backup_mode": "gdrive",
            "gdrive_folder_id": ""
        }
        save_config(default)
        return default

    with open(CONFIG_FILE, "r") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=4)


# ---------- HISTORY MANAGEMENT ----------
def init_history():
    """Create history.json if missing."""
    if not os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "w") as f:
            json.dump([], f)


def load_history():
    """Load backup history from JSON file."""
    if not os.path.exists(HISTORY_FILE):
        init_history()
    with open(HISTORY_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_history(data):
    with open(HISTORY_FILE, "w") as f:
        json.dump(data, f, indent=4)


def log_history(file_path, drive_link, status="Backed up"):
    """Add or update file record with timestamp and status."""
    history = load_history()
    timestamp = os.path.getmtime(file_path)
    found = False

    for entry in history:
        if entry["path"] == file_path:
            entry["link"] = drive_link
            entry["timestamp"] = timestamp
            entry["status"] = status
            found = True
            break

    if not found:
        history.append({
            "path": file_path,
            "link": drive_link,
            "timestamp": timestamp,
            "status": status
        })

    save_history(history)


def get_history():
    """Return formatted history for web UI."""
    data = load_history()
    rows = []
    for entry in data:
        rows.append({
            "src_path": entry.get("path", ""),
            "backup_ref": entry.get("link", ""),
            "status": entry.get("status", "Unknown"),
            "timestamp": entry.get("timestamp")  
        })
    return rows


# ---------- DRIVE FOLDER TRACKING ----------
def get_last_folder_id():
    """Read last used Drive folder ID."""
    if not os.path.exists(META_FILE):
        return None
    with open(META_FILE, "r") as f:
        try:
            data = json.load(f)
            return data.get("last_folder_id")
        except json.JSONDecodeError:
            return None


def save_last_folder_id(folder_id):
    """Store last used Drive folder ID."""
    with open(META_FILE, "w") as f:
        json.dump({"last_folder_id": folder_id}, f, indent=4)


def reset_history():
    """Clear all previous file history."""
    with open(HISTORY_FILE, "w") as f:
        json.dump([], f)

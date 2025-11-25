# monitor.py
import os, time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from drive_utils import upload_to_drive
from utils import (
    load_config, log_history, load_history,
    get_last_folder_id, save_last_folder_id, reset_history
)

processed_files = {}

def load_previous_history():
    """Load previously backed up files from history.json."""
    history = load_history()
    for entry in history:
        processed_files[entry["path"]] = entry["timestamp"]

def file_needs_backup(path):
    """Check if file is new or modified since last backup."""
    try:
        last_modified = os.path.getmtime(path)
    except FileNotFoundError:
        return False
    prev_time = processed_files.get(path)
    return prev_time is None or last_modified > prev_time

def upload_and_log(file_path, folder_id):
    """Upload file and record result."""
    try:
        # Skip temporary or Office lock files
        if os.path.basename(file_path).startswith("~$") or file_path.endswith(".tmp"):
            print(f"Ignored temp file: {file_path}") 
            return

        link = upload_to_drive(file_path, folder_id)
        log_history(file_path, link, status="Backed up")
        processed_files[file_path] = os.path.getmtime(file_path)
        print(f"[ Uploaded: {file_path}") 
    except Exception as e:
        log_history(file_path, "", status=f"Error: {e}")
        print(f"[ Upload failed for {file_path}: {e}") 

def initial_scan(folder, folder_id):
    """Upload new or modified files at startup."""
    print(" Initial scan — checking existing files...") 
    for root, _, files in os.walk(folder):
        for file in files:
            file_path = os.path.join(root, file)

            # Skip temporary or Office lock files
            if os.path.basename(file_path).startswith("~$") or file_path.endswith(".tmp"):
                print(f"[Skipped temp: {file_path}") 
                continue

            if file_needs_backup(file_path):
                upload_and_log(file_path, folder_id)
            else:
                print(f" Skipped (already backed up): {file_path}") 

class WatchHandler(FileSystemEventHandler):
    def __init__(self, folder_id):
        super().__init__()
        self.folder_id = folder_id

    def on_modified(self, event):
        if event.is_directory:
            return
        file_path = event.src_path

        # Skip temporary or Office lock files
        if os.path.basename(file_path).startswith("~$") or file_path.endswith(".tmp"):
            return

        if file_needs_backup(file_path):
            upload_and_log(file_path, self.folder_id)

    def on_created(self, event):
        if event.is_directory:
            return
        file_path = event.src_path

        # Skip temporary or Office lock files
        if os.path.basename(file_path).startswith("~$") or file_path.endswith(".tmp"):
            return

        if file_needs_backup(file_path):
            upload_and_log(file_path, self.folder_id)

def main():
    cfg = load_config()
    watch_folder = cfg.get("watch_folder")
    folder_id = cfg.get("gdrive_folder_id")

    if not watch_folder or not os.path.exists(watch_folder):
        print(" Watch folder not set or missing.") 
        return
    if not folder_id:
        print(" Google Drive folder ID missing.") 
        return

    last_folder = get_last_folder_id()
    if last_folder != folder_id:
        print(" Drive folder ID changed — starting fresh backup.") 
        reset_history()
        save_last_folder_id(folder_id)
    else:
        print(" Using existing Drive folder history.") 

    print(f" Real-time monitoring started for: {watch_folder}") 

    load_previous_history()
    initial_scan(watch_folder, folder_id)

    event_handler = WatchHandler(folder_id)
    observer = Observer()
    observer.schedule(event_handler, watch_folder, recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    main()

# app.py
from flask import Flask, render_template, request, redirect, url_for, jsonify
import subprocess, sys, os
from datetime import datetime
from utils import load_config, save_config, get_history
from drive_utils import get_drive_service

app = Flask(__name__)

monitor_process = None

# ---------- JINJA FILTER ----------
@app.template_filter('datetimeformat')
def datetimeformat(value):
    """Convert UNIX timestamp to human-readable format."""
    try:
        return datetime.fromtimestamp(value).strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        return "N/A"

# ---------- MONITOR CONTROL ----------
def start_monitor_subprocess():
    """Start monitor.py as a background process."""
    global monitor_process
    if monitor_process is not None:
        print(" Monitor already running.") 
        return
    monitor_process = subprocess.Popen([sys.executable, "monitor.py"])
    print(f" Monitor subprocess started (PID: {monitor_process.pid})") 

def stop_monitor_subprocess():
    """Stop running monitor process."""
    global monitor_process
    if monitor_process:
        monitor_process.terminate()
        monitor_process.wait()
        monitor_process = None
        print(" Monitor subprocess stopped.") 

def monitor_status():
    """Check if the monitor is active."""
    return monitor_process is not None

# ---------- ROUTES ----------
@app.route("/")
def index():
    cfg = load_config()
    status = "Running" if monitor_status() else "Stopped"
    return render_template("index.html", cfg=cfg, status=status)

@app.route("/settings", methods=["GET", "POST"])
def settings():
    cfg = load_config()
    if request.method == "POST":
        watch_folder = request.form.get("watch_folder")
        gdrive_folder_id = request.form.get("gdrive_folder_id")

        cfg.update({
            "watch_folder": watch_folder,
            "backup_mode": "gdrive",
            "gdrive_folder_id": gdrive_folder_id
        })
        save_config(cfg)

        # Restart monitor with new settings
        stop_monitor_subprocess()
        if watch_folder:
            start_monitor_subprocess()

        return redirect(url_for("index"))
    return render_template("settings.html", cfg=cfg)

@app.route("/history")
def history():
    rows = get_history()
    return render_template("history.html", rows=rows)

@app.route("/reauth")
def reauth():
    try:
        get_drive_service()
        print(" Google Drive re-authentication successful.") 
    except Exception as e:
        print(" Re-auth failed:", e) 
    return redirect(url_for("index"))

# ---------- BUTTON ROUTES ----------
@app.route("/start_monitor", methods=["POST"])
def start_monitor():
    start_monitor_subprocess()
    return redirect(url_for("index"))

@app.route("/stop_monitor", methods=["POST"])
def stop_monitor():
    stop_monitor_subprocess()
    return redirect(url_for("index"))

# ---------- API ROUTES ----------
@app.route("/api/start", methods=["POST"])
def api_start():
    start_monitor_subprocess()
    return jsonify({"status": "started"})

@app.route("/api/stop", methods=["POST"])
def api_stop():
    stop_monitor_subprocess()
    return jsonify({"status": "stopped"})

@app.route("/api/config", methods=["GET"])
def api_config():
    return jsonify(load_config())

# ---------- APP START ----------
if __name__ == "__main__":
    print(" Starting Flask App")

    cfg = load_config()
    # Start monitoring automatically if folder is configured
    if cfg.get("watch_folder"):
        start_monitor_subprocess()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )

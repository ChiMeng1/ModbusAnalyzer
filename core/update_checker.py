import threading
import urllib.request
import json
from tkinter import messagebox

VERSION = "4.0.0"
UPDATE_URL = "https://raw.githubusercontent.com/yourusername/ModbusMasterAnalyzer/main/version.json"

def check_update(callback=None):
    def _check():
        try:
            with urllib.request.urlopen(UPDATE_URL, timeout=3) as resp:
                data = json.loads(resp.read().decode())
                latest = data.get("version", "")
                if latest and latest != VERSION:
                    if callback:
                        callback(True, latest, data.get("download_url", ""))
        except:
            pass
    threading.Thread(target=_check, daemon=True).start()
"""APK-Detect ni ishga tushirish:  python run.py
Brauzerda oching: http://127.0.0.1:8000
"""
import os
import sys
import threading
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn  # noqa: E402

from apkdetect import db  # noqa: E402

if __name__ == "__main__":
    host = os.environ.get("APKDETECT_HOST", "127.0.0.1")
    port = int(os.environ.get("APKDETECT_PORT", "8000"))
    pw = db.ensure_admin()
    print("=" * 60)
    print(" APK-Detect — tergovchi yordamchisi / помощник следователя")
    print(f" Manzil / Адрес:  http://{host}:{port}")
    if pw:
        print(" Birinchi kirish / Первый вход:")
        print(f"   login: admin    parol: {pw}")
        print(f"   (data/BIRINCHI_KIRISH.txt faylida ham saqlandi)")
    print("=" * 60)
    if host in ("127.0.0.1", "localhost") and "--no-browser" not in sys.argv:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://{host}:{port}")).start()
    uvicorn.run("apkdetect.server:app", host=host, port=port, log_level="warning")

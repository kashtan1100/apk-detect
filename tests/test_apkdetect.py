"""Avtomatik testlar:  python -m pytest -q   (yoki  python tests/test_apkiz.py)"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["APKDETECT_DATA"] = tempfile.mkdtemp()
os.environ["APKDETECT_ADMIN_PASSWORD"] = "Test-parol-123"

from apkdetect import analyzer, axml, dex  # noqa: E402

S = os.path.join(ROOT, "demo", "namunalar")


def load(n):
    return analyzer.analyze(open(os.path.join(S, n), "rb").read(), n)


def test_axml_roundtrip():
    tree = ("manifest", {"package": "a.b", "versionCode": 3}, [("uses-permission", {"name": "android.permission.READ_SMS"}, [])])
    root, _ = axml.decode(axml.encode(tree))
    m = root["children"][0]
    assert m["attrs"]["package"] == "a.b" and m["attrs"]["versionCode"] == 3
    assert m["children"][0]["attrs"]["name"] == "android.permission.READ_SMS"


def test_dex_roundtrip():
    assert set(dex.read_strings(dex.build(["salom", "https://x.example/a"]))) == {"salom", "https://x.example/a"}


def test_stealer_detected():
    r = load("sud_chaqiruvi.apk")
    assert r["verdict"] == "danger"
    kinds = {i["kind"] for i in r["iocs"]}
    assert {"tg_token", "tg_chat"} <= kinds
    assert any(b["id"] == "hidden_icon" for b in r["behaviors"])


def test_hidden_base64_token():
    r = load("toy_taklifnoma.apk")
    tok = [i for i in r["iocs"] if i["kind"] == "tg_token"]
    assert tok and tok[0]["hidden"]


def test_double_extension():
    r = load("toy_video.mp4.apk")
    assert any(d["id"] == "double_ext" for d in r["disguise"])


def test_banker():
    r = load("payme_yangilash.apk")
    assert r["family"]["uz"].startswith("Bank-troyan")


def test_clean_app():
    r = load("kalkulyator.apk")
    assert r["verdict"] == "clean" and r["score"] < 40


def test_dropper_inner_stealer():
    r = load("rasm_2026.jpg.apk")
    assert r["verdict"] == "danger" and r["nested"] and r["nested"][0]["verdict"] == "danger"
    assert any(i["kind"] == "tg_chat" and "update.apk" in i["src"] for i in r["iocs"])


def test_packer_and_native():
    r = load("video_kuryer.apk")
    assert r["packer"] and any(i["kind"] == "ip" and i["src"].endswith(".so") for i in r["iocs"])


def test_encrypted_payload():
    r = load("yangi_ilova.apk")
    assert r["encrypted_blobs"] and r["verdict"] != "clean"


def test_rat_detected():
    r = load("ota_nazorati.apk")
    ids = {b["id"] for b in r["behaviors"]}
    assert r["verdict"] == "danger" and "RAT" in r["family"]["ru"]
    assert {"remote_control", "screen_capture", "self_uninstall"} <= ids


def test_legit_capabilities_not_danger():
    # kamera+mikrofon+ekran, lekin yashirinlik yo'q -> danger BO'LMASLIGI kerak
    r = load("video_aloqa.apk")
    assert r["verdict"] != "danger" and not r["mal_context"]
    ids = {b["id"] for b in r["behaviors"]}
    assert "camera_spy" not in ids and "screen_capture" not in ids


def test_legit_messenger_not_flagged():
    # WhatsApp/Telegram uslubidagi qonuniy messenjer (kamera, mikrofon, SMS-kod, siqilgan til paketlari) -> toza
    r = load("messenjer_legit.apk")
    assert r["verdict"] != "danger", r["family"]["ru"]
    assert not r["mal_context"]
    assert r["legit_signals"]["score"] >= 3


def test_not_apk():
    try:
        analyzer.analyze(b"bu apk emas", "x.apk")
        assert False
    except ValueError:
        pass


def test_linking_end_to_end():
    from fastapi.testclient import TestClient
    from apkdetect import db
    from apkdetect.server import app
    db.ensure_admin()
    c = TestClient(app)
    assert c.post("/api/login", json={"username": "admin", "password": "Test-parol-123"}).status_code == 200
    assert c.post("/api/demo/load").status_code == 200
    with open(os.path.join(S, "jarima_xabarnoma.apk"), "rb") as f:
        r = c.post("/api/cases", files={"file": ("jarima_xabarnoma.apk", f)},
                   data={"case_no": "T-1", "region": "Xorazm viloyati", "date": "2026-12-19", "loss": "100"})
    d = c.get(f"/api/cases/{r.json()['id']}").json()
    assert len(d["linked"]) == 4 and d["group"]["count"] == 5
    assert c.get(f"/api/report/case/{r.json()['id']}?lang=ru").content[:4] == b"%PDF"
    with open(os.path.join(S, "rasm_2026.jpg.apk"), "rb") as f:
        r2 = c.post("/api/cases", files={"file": ("rasm_2026.jpg.apk", f)},
                    data={"case_no": "T-2", "region": "Sirdaryo viloyati", "date": "2026-12-19", "loss": "1"})
    d2 = c.get(f"/api/cases/{r2.json()['id']}").json()
    assert d2["group"]["id"] == d["group"]["id"]  # dropper ham o'sha guruhga tushadi


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("OK ", k)

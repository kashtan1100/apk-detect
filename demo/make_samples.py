"""ZARARSIZ o'quv namunalarini yaratish.

Har bir namuna — haqiqiy APK tuzilmasidagi fayl (AndroidManifest.xml, classes.dex,
imzo). Lekin ichida HECH QANDAY bajariladigan kod yo'q: DEX faqat satrlar
jadvalidan iborat, class_defs = 0. Telefonga o'rnatib bo'lmaydi va hech narsa
qila olmaydi. Satrlar ichidagi bot tokenlari, domenlar (.example/.test) va IP
manzillar (203.0.113.x, 198.51.100.x — RFC 5737 hujjatlar uchun ajratilgan)
SOXTA va hech qayerga olib bormaydi. Maqsad — tahlil tizimini namoyish qilish.

Ishga tushirish:  python demo/make_samples.py
"""
import base64
import datetime
import hashlib
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from apkdetect import axml, dex  # noqa: E402

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID

OUT = os.path.join(os.path.dirname(__file__), "namunalar")
MARK = "APKDETECT-DEMO-SAMPLE: zararsiz o'quv namunasi, kod yo'q"


def tok(num, tag):
    body = ("AAH" + tag).ljust(35, "x")[:35]
    return f"{num}:{body}"


def make_cert(cn, org=None):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    attrs = [x509.NameAttribute(NameOID.COMMON_NAME, cn)]
    if org:
        attrs.append(x509.NameAttribute(NameOID.ORGANIZATION_NAME, org))
    name = x509.Name(attrs)
    now = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=9000))
            .sign(key, hashes.SHA256()))
    return key, cert


def sign_v1(entries, key, cert):
    """JAR (v1) imzo: MANIFEST.MF, CERT.SF, CERT.RSA."""
    b64 = lambda d: base64.b64encode(d).decode()
    mf = "Manifest-Version: 1.0\r\nCreated-By: 1.0 (Android)\r\n\r\n"
    sf_entries = ""
    for name, data in entries.items():
        sec = f"Name: {name}\r\nSHA-256-Digest: {b64(hashlib.sha256(data).digest())}\r\n\r\n"
        mf += sec
        sf_entries += f"Name: {name}\r\nSHA-256-Digest: {b64(hashlib.sha256(sec.encode()).digest())}\r\n\r\n"
    mfb = mf.encode()
    sf = ("Signature-Version: 1.0\r\nCreated-By: 1.0 (Android)\r\n"
          f"SHA-256-Digest-Manifest: {b64(hashlib.sha256(mfb).digest())}\r\n\r\n" + sf_entries).encode()
    rsa_blob = (pkcs7.PKCS7SignatureBuilder().set_data(sf).add_signer(cert, key, hashes.SHA256())
                .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.DetachedSignature,
                                                   pkcs7.PKCS7Options.NoAttributes]))
    return {"META-INF/MANIFEST.MF": mfb, "META-INF/CERT.SF": sf, "META-INF/CERT.RSA": rsa_blob}


def manifest(pkg, label, perms, launcher=True, sms_receiver=False, accessibility=False,
             boot=False, version=("1.0", 1), app_class=None):
    A = "android.permission."
    kids = [("uses-sdk", {"minSdkVersion": 21, "targetSdkVersion": 28}, [])]
    kids += [("uses-permission", {"name": A + p}, []) for p in perms]
    app = []
    act_kids = []
    if launcher:
        act_kids = [("intent-filter", {}, [
            ("action", {"name": "android.intent.action.MAIN"}, []),
            ("category", {"name": "android.intent.category.LAUNCHER"}, [])])]
    app.append(("activity", {"name": pkg + ".MainActivity", "exported": True}, act_kids))
    if sms_receiver:
        app.append(("receiver", {"name": pkg + ".SmsReceiver", "exported": True,
                                 "permission": "android.permission.BROADCAST_SMS"},
                    [("intent-filter", {"priority": 999}, [
                        ("action", {"name": "android.provider.Telephony.SMS_RECEIVED"}, [])])]))
    if boot:
        app.append(("receiver", {"name": pkg + ".BootReceiver", "exported": True},
                    [("intent-filter", {}, [("action", {"name": "android.intent.action.BOOT_COMPLETED"}, [])])]))
    if accessibility:
        app.append(("service", {"name": pkg + ".HelperService", "exported": True,
                                "permission": "android.permission.BIND_ACCESSIBILITY_SERVICE"},
                    [("intent-filter", {}, [("action", {"name": "android.accessibilityservice.AccessibilityService"}, [])])]))
    aattrs = {"label": label, "allowBackup": True, "usesCleartextTraffic": True}
    if app_class:
        aattrs["name"] = app_class
    kids.append(("application", aattrs, app))
    return ("manifest", {"versionCode": version[1], "versionName": version[0], "package": pkg}, kids)


STEALER_STR = ["android.provider.Telephony.SMS_RECEIVED", "createFromPdu", "getMessageBody",
               "getOriginatingAddress", "pdus", "Build.MODEL", "Qurilma ulandi: ", "Yangi SMS: "]


def apk_bytes(man, strings, cert, assets=None, extra=None):
    ent = {"AndroidManifest.xml": axml.encode(man),
           "classes.dex": dex.build(strings + [MARK])}
    for k, v in (assets or {}).items():
        ent["assets/" + k] = v.encode() if isinstance(v, str) else v
    for k, v in (extra or {}).items():
        ent[k] = v
    ent["res/raw/readme.txt"] = (MARK + "\n").encode()
    ent.update(sign_v1(ent, *cert))
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in ent.items():
            z.writestr(k, v)
    return bio.getvalue()


def build_apk(fname, man, strings, cert, assets=None, extra=None):
    with open(os.path.join(OUT, fname), "wb") as f:
        f.write(apk_bytes(man, strings, cert, assets, extra))
    print("  +", fname)


def fake_so(strings):
    """ELF sarlavhasiga o'xshash INERT fayl: faqat matn, mashina kodi yo'q."""
    head = b"\x7fELF\x02\x01\x01" + b"\x00" * 57
    return head + b"\x00".join(x.encode() for x in strings + [MARK]) + b"\x00"


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Zararsiz demo-namunalar yaratilmoqda ->", OUT)

    # --- A guruh: «Sud chaqiruvi» — SMS-o'g'ri, Telegram-bot orqali
    certA = make_cert("Android", "Google Inc.")  # Google nomiga soxta o'xshatish
    tA, chatA = tok(7111111111, "DEMO_SUD_GURUH"), "-1009000000101"
    tgA = ["https://api.telegram.org/bot" + tA + "/sendMessage", "chat_id", chatA, "parse_mode"] + STEALER_STR
    permsA = ["RECEIVE_SMS", "READ_SMS", "INTERNET", "READ_PHONE_STATE", "RECEIVE_BOOT_COMPLETED"]
    build_apk("sud_chaqiruvi.apk", manifest("uz.sud.chaqiruv", "Sud chaqiruvi", permsA, launcher=False,
              sms_receiver=True, boot=True), tgA + ["Luz/sud/chaqiruv/SmsReceiver;"], certA)
    build_apk("sud_qarori.pdf.apk", manifest("com.adliya.qaror", "Sud qarori PDF", permsA, launcher=False,
              sms_receiver=True, boot=True, version=("1.2", 3)), tgA + ["Lcom/adliya/qaror/SmsReceiver;"], certA)
    build_apk("jarima_xabarnoma.apk", manifest("uz.jarima.info", "Jarima xabarnomasi", permsA + ["READ_CONTACTS"],
              launcher=False, sms_receiver=True, boot=True, version=("2.0", 5)),
              tgA + ["Luz/jarima/info/SmsReceiver;", "content://contacts"], certA)

    # --- B guruh: «To'y taklifnomasi» — server orqali, token base64 da yashirilgan
    certB = make_cert("Unknown")
    tB = tok(7222222222, "DEMO_TOY_GURUH")
    hidden = base64.b64encode(("https://api.telegram.org/bot" + tB + "/sendMessage").encode()).decode()
    cfgB = '{"gate":"http://203.0.113.45:8080/gate.php","backup":"https://toy-taklif.example/api/sms","k":"%s"}' % hidden
    strB = ["http://203.0.113.45:8080/gate.php", "https://toy-taklif.example/api/sms", hidden, "-1009000000202"] + STEALER_STR
    permsB = ["RECEIVE_SMS", "READ_SMS", "SEND_SMS", "INTERNET", "REQUEST_INSTALL_PACKAGES"]
    build_apk("toy_taklifnoma.apk", manifest("uz.toy.taklif", "To'y taklifnomasi", permsB, sms_receiver=True),
              strB + ["Luz/toy/taklif/SmsReceiver;"], certB, {"config.json": cfgB})
    build_apk("toy_video.mp4.apk", manifest("com.video.toy2026", "To'y videosi", permsB, launcher=False,
              sms_receiver=True), strB + ["Lcom/video/toy2026/SmsReceiver;"], certB, {"config.json": cfgB})

    # --- C guruh: «Payme/Click bonus» — overlay bank-troyan (accessibility)
    certC = make_cert("Payme Developer", "Payme")
    strC = ["wss://bonus-panel.test/ws", "http://198.51.100.23/inject/", "performGlobalAction",
            "TYPE_APPLICATION_OVERLAY", "com.payme.app", "uz.click.evo", "uz.kapitalbank.android",
            "Kartani tasdiqlang", "SMS-kodni kiriting"] + STEALER_STR
    permsC = ["RECEIVE_SMS", "READ_SMS", "INTERNET", "SYSTEM_ALERT_WINDOW", "QUERY_ALL_PACKAGES",
              "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "READ_CONTACTS"]
    build_apk("payme_yangilash.apk", manifest("com.payme.update.pro", "Payme Yangilanish", permsC,
              sms_receiver=True, accessibility=True), strC, certC)
    build_apk("click_bonus.apk", manifest("uz.click.bonus.gift", "Click Bonus 500 000", permsC,
              sms_receiver=True, accessibility=True), strC, certC)

    # --- D: DROPPER — tashqi ilova "rasm", ichida A guruhining SMS-o'g'risi yashirilgan
    inner = apk_bytes(manifest("uz.sud.yangilanish", "Sud xizmati", permsA, launcher=False, sms_receiver=True, boot=True,
                               version=("3.1", 9)), tgA + ["Luz/sud/yangilanish/SmsReceiver;"], certA)
    certD = make_cert("Gallery")
    build_apk("rasm_2026.jpg.apk", manifest("com.gallery.photo.view", "Rasm ko'rish", ["INTERNET", "REQUEST_INSTALL_PACKAGES"]),
              ["Rasm yuklanmoqda...", "application/vnd.android.package-archive", "update.apk", "Lcom/gallery/photo/view/Installer;",
               "android.intent.action.INSTALL_PACKAGE"], certD, {"update.apk": inner})

    # --- E: «O'RALGAN» (packer) — Jiagu ga o'xshash; server manzili faqat .so ichida (B guruhi serveri)
    certE = make_cert("Unknown", "Video")
    build_apk("video_kuryer.apk", manifest("uz.kuryer.video", "Kuryer: video", ["RECEIVE_SMS", "READ_SMS", "INTERNET", "READ_PHONE_STATE"],
                                           sms_receiver=True, app_class="com.stub.StubApp"),
              ["Lcom/stub/StubApp;", "attachBaseContext", "dalvik.system.DexClassLoader", "libjiagu.so"], certE,
              extra={"lib/arm64-v8a/libjiagu_64.so": fake_so(["http://203.0.113.45:8080/gate.php", "JNI_OnLoad", "decrypt_payload"])})

    # --- F: SHIFRLANGAN YUKLAMA — assets ichida tasodifiy (yuqori entropiyali) blok, iz topilmaydi
    certF = make_cert("Android Debug")
    rnd = hashlib.sha256(b"apkdetect-demo").digest()
    blob = b"".join(hashlib.sha256(rnd + i.to_bytes(4, "big")).digest() for i in range(8000))  # 256 KB "shovqin"
    build_apk("yangi_ilova.apk", manifest("org.app.newupdate", "Yangi ilova", ["RECEIVE_SMS", "INTERNET", "SYSTEM_ALERT_WINDOW",
                                          "REQUEST_INSTALL_PACKAGES"], launcher=False, sms_receiver=True),
              ["dalvik.system.DexClassLoader", "loadClass", "Cipher", "AES/CBC/PKCS5Padding", "core.dat"], certF,
              {"core.dat": blob})

    # --- G: RAT — masofadan boshqaruv/josuslik (ekran, kamera, boshqaruv, o'zini o'chirish)
    certG = make_cert("Android Debug", "Android")
    ratperms = ["RECEIVE_SMS", "READ_SMS", "SEND_SMS", "INTERNET", "SYSTEM_ALERT_WINDOW", "CAMERA",
                "RECORD_AUDIO", "FOREGROUND_SERVICE", "RECEIVE_BOOT_COMPLETED", "QUERY_ALL_PACKAGES",
                "REQUEST_DELETE_PACKAGES", "READ_PHONE_STATE"]
    man = manifest("uz.nazorat.pro", "Ota nazorati", ratperms, sms_receiver=True, accessibility=True, boot=True)
    # xizmatlar (kamera/ekran) va iz-belgili API satrlari — ichida bajariladigan kod YO'Q
    rat_str = ["Landroid/accessibilityservice/AccessibilityService;", "performGlobalAction", "dispatchGesture",
               "getRootInActiveWindow", "Landroid/media/projection/MediaProjectionManager;", "createScreenCaptureIntent",
               "createVirtualDisplay", "Landroid/hardware/camera2/CameraManager;", "takePicture", "openCamera",
               "Landroid/media/MediaRecorder;", "getActiveNotifications", "Ljava/net/ServerSocket;",
               "http://127.0.0.1:8080", "https://nazorat-panel.example/ws", "android.intent.action.DELETE",
               "Luz/nazorat/pro/ControlService;", "Luz/nazorat/pro/ScreenService;", "Luz/nazorat/pro/CameraService;",
               "Qurilma ulandi", "Ekran uzatilmoqda"]
    build_apk("ota_nazorati.apk", man, rat_str, certG,
              extra={"lib/arm64-v8a/libnative-lib.so": fake_so(["https://nazorat-panel.example/ws", "JNI_OnLoad"])})

    # --- H: QONUNIY uslubdagi ilova (video-aloqa): kamera+mikrofon+kontakt, LEKIN yashirinlik/o'g'irlik yo'q
    # Imkoniyatlar yolg'iz o'zi xavf emasligini ko'rsatadi (messenjer kabi).
    certH = make_cert("Video Chat Inc", "Video Chat Inc")
    build_apk("video_aloqa.apk", manifest("uz.videochat.app", "Video aloqa",
              ["CAMERA", "RECORD_AUDIO", "INTERNET", "READ_CONTACTS", "ACCESS_NETWORK_STATE", "FOREGROUND_SERVICE"],
              launcher=True), ["Landroid/hardware/camera2/CameraManager;", "takePicture", "openCamera",
              "Landroid/media/MediaRecorder;", "Landroid/media/projection/MediaProjectionManager;", "createScreenCaptureIntent",
              "Luz/videochat/app/MainActivity;", "Luz/videochat/app/CallService;", "getInstalledApplications"], certH)

    # --- I: QONUNIY MESSENJER (WhatsApp/Telegram uslubi) — kamera/mikrofon/SMS-kod + siqilgan til paketlari
    # Ko'p komponent, Google Play Services, katta hajm. Tizim buni «toza» deb topishi KERAK (yolg'on signalga qarshi).
    certI = make_cert("Messenger LLC", "Messenger LLC")
    mperms = ["CAMERA", "RECORD_AUDIO", "RECEIVE_SMS", "INTERNET", "READ_CONTACTS", "ACCESS_NETWORK_STATE",
              "SYSTEM_ALERT_WINDOW", "FOREGROUND_SERVICE", "POST_NOTIFICATIONS", "VIBRATE"]
    A = "android.permission."
    kids = [("uses-sdk", {"minSdkVersion": 21, "targetSdkVersion": 34}, [])]
    kids += [("uses-permission", {"name": A + x}, []) for x in mperms]
    app_kids = [("activity", {"name": "com.msg.app.MainActivity", "exported": True},
                [("intent-filter", {}, [("action", {"name": "android.intent.action.MAIN"}, []),
                                        ("category", {"name": "android.intent.category.LAUNCHER"}, [])])])]
    for nm in ["CallActivity", "ChatActivity", "ContactsActivity", "SettingsActivity", "MediaActivity"]:
        app_kids.append(("activity", {"name": "com.msg.app." + nm, "exported": False}, []))
    for nm in ["CallService", "MessageService", "MediaService", "SyncService",
               "com.google.android.gms.measurement.AppMeasurementService"]:
        app_kids.append(("service", {"name": nm if nm.startswith("com.google") else "com.msg.app." + nm}, []))
    for nm in ["BootReceiver", "com.google.android.gms.measurement.AppMeasurementReceiver",
               "com.google.firebase.iid.FirebaseInstanceIdReceiver"]:
        app_kids.append(("receiver", {"name": nm if nm.startswith("com.") else "com.msg.app." + nm, "exported": True}, []))
    kids.append(("application", {"label": "Messenger", "allowBackup": True}, app_kids))
    man_i = ("manifest", {"versionCode": 240000, "versionName": "2.24.1", "package": "com.msg.app"}, kids)
    gms_str = ["Lcom/google/android/gms/common/GoogleApiAvailability;", "Lcom/google/firebase/messaging/FirebaseMessaging;",
               "Lcom/google/android/gms/measurement/AppMeasurement;", "Landroid/hardware/camera2/CameraManager;",
               "takePicture", "Landroid/media/MediaRecorder;", "Landroid/media/projection/MediaProjectionManager;",
               "createScreenCaptureIntent", "getActiveNotifications", "https://www.messenger-app.example/privacy",
               "https://api.messenger-app.example/v2", "content://sms", "SMS kodini kiriting"]
    # siqilgan til paketlari va emoji (yuqori entropiyali, LEKIN resurs) + katta hajm
    import os as _os
    assets = {}
    for lang in ["af", "ar", "de", "es", "ru", "uz"]:
        assets["compressed/strings/strings_%s.spo" % lang] = _os.urandom(130 * 1024)
    assets["compressed/emojis.oba"] = _os.urandom(900 * 1024)
    extra = {"assets/" + k: v for k, v in assets.items()}
    extra["lib/arm64-v8a/libmessenger.so"] = fake_so(["https://api.messenger-app.example/v2", "JNI_OnLoad"])
    build_apk("messenjer_legit.apk", man_i, gms_str, certI, extra=extra)

    # --- Toza ilova (xato signal yo'qligini ko'rsatish uchun)
    certN = make_cert("Maktab IT klubi", "Maktab IT klubi")
    build_apk("kalkulyator.apk", manifest("uz.maktab.kalkulyator", "Kalkulyator", []),
              ["Kalkulyator", "Natija: ", "Luz/maktab/kalkulyator/MainActivity;", "onClick"], certN)
    print("Tayyor.")


if __name__ == "__main__":
    main()

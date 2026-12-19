"""APK statik tahlili. Fayl HECH QACHON ishga tushirilmaydi — faqat o'qiladi."""
import base64
import binascii
import hashlib
import io
import re
import struct
import zipfile

from . import axml, dex

MAX_ENTRY = 64 * 1024 * 1024
MAX_TEXT = 2 * 1024 * 1024

# (ball, darajasi, uz, ru)
PERMS = {
    "RECEIVE_SMS": (25, "high", "Kelayotgan SMS larni ushlaydi (bank tasdiqlash kodlari ham)", "Перехватывает входящие СМС (включая коды банка)"),
    "READ_SMS": (25, "high", "Telefondagi barcha SMS larni o'qiydi", "Читает все СМС на телефоне"),
    "SEND_SMS": (15, "high", "Egasining nomidan SMS yuboradi", "Отправляет СМС от имени владельца"),
    "BIND_ACCESSIBILITY_SERVICE": (25, "high", "Ekrandagi hamma narsani ko'radi va o'zi bosadi", "Видит всё на экране и сам нажимает кнопки"),
    "SYSTEM_ALERT_WINDOW": (15, "high", "Bank ilovasi ustidan soxta oyna chiqaradi", "Показывает поддельное окно поверх банковского приложения"),
    "BIND_NOTIFICATION_LISTENER_SERVICE": (15, "high", "Bildirishnomalardagi kodlarni o'qiydi", "Читает коды из уведомлений"),
    "BIND_DEVICE_ADMIN": (15, "high", "O'zini o'chirishdan himoya qiladi", "Защищает себя от удаления"),
    "READ_CONTACTS": (10, "medium", "Kontaktlarni oladi — keyingi qurbonlarga tarqatish uchun", "Забирает контакты — для рассылки следующим жертвам"),
    "READ_CALL_LOG": (10, "medium", "Qo'ng'iroqlar tarixini o'qiydi", "Читает историю звонков"),
    "REQUEST_INSTALL_PACKAGES": (10, "medium", "Boshqa ilovalarni o'rnatishi mumkin", "Может устанавливать другие приложения"),
    "CALL_PHONE": (5, "medium", "O'zi qo'ng'iroq qila oladi", "Может сам звонить"),
    "READ_PHONE_STATE": (5, "medium", "Telefon raqami va qurilma ID sini oladi", "Получает номер телефона и ID устройства"),
    "RECEIVE_BOOT_COMPLETED": (5, "medium", "Telefon yoqilishi bilan o'zi ishga tushadi", "Запускается сам при включении телефона"),
    "QUERY_ALL_PACKAGES": (5, "medium", "Qaysi bank ilovalari o'rnatilganini aniqlaydi", "Узнаёт, какие банковские приложения установлены"),
    "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS": (5, "medium", "Fonda to'xtovsiz ishlaydi", "Работает в фоне без остановки"),
    "INTERNET": (0, "low", "Internetga chiqadi", "Выход в интернет"),
}

LURE = ["sud", "chaqiruv", "qaror", "jarima", "taklif", "to'y", "toy", "video", "rasm", "foto", "surat",
        "hujjat", "soliq", "payme", "click", "uzcard", "humo", "mygov", "kredit", "bonus", "yutuq", "sovg",
        "ta'ziya", "vafot", "суд", "повестк", "штраф", "фото", "приглаш", "свадьб", "кредит", "бонус"]
BRANDS = ["payme", "click", "uzcard", "humo", "mygov", "kapital", "hamkor", "anor", "tbc", "uzum", "agrobank", "xalq"]
BANK_APPS = {"com.payme.app": "Payme", "uz.click.evo": "Click", "uz.kapitalbank.android": "Kapitalbank",
             "uz.uzum.app": "Uzum", "uz.tbcbank.mobile": "TBC", "uz.hamkorbank.mobile": "Hamkorbank",
             "uz.anorbank.mobile": "Anorbank", "uz.agrobank.mobile": "Agrobank"}
ALLOW_HOSTS = {"schemas.android.com", "android.com", "www.android.com", "www.w3.org", "w3.org", "apache.org",
               "www.apache.org", "google.com", "www.google.com", "play.google.com", "googleapis.com",
               "www.googleapis.com", "gstatic.com", "www.gstatic.com", "xmlpull.org", "ns.adobe.com",
               "json.org", "www.json.org", "xml.org", "purl.org", "developer.android.com", "issuetracker.google.com", "youtrack.jetbrains.com", "android.googlesource.com",
               "kotlinlang.org", "square.github.io", "github.com", "githubusercontent.com", "goo.gl", "g.co",
               "crashlytics.com", "firebase.google.com", "gradle.org", "maven.apache.org", "schemas.microsoft.com",
               "bugs.openjdk.org", "openjdk.java.net", "slf4j.org", "reactivex.io",
               "twitter.com", "x.com", "facebook.com", "fb.com", "fbcdn.net", "instagram.com", "stripe.com",
               "ns.google.com", "ns.adobe.com", "apache.org", "eclipse.org", "jquery.com", "sentry.io",
               "crashlytics.com", "appsflyer.com", "adjust.com", "branch.io", "onesignal.com", "amplitude.com",
               "cloudflare.com", "jsdelivr.net", "unpkg.com", "mozilla.org", "whatwg.org", "unicode.org", "dashif.org"}
NON_LINKING_HOSTS = {"api.telegram.org", "t.me", "telegram.org"}

RX_TOKEN = re.compile(r"(?<![\d])(\d{8,10}:[A-Za-z0-9_-]{35})(?![A-Za-z0-9_-])")
RX_URL = re.compile(r"\b(?:https?|wss?)://[^\s\"'<>\\`]+", re.I)
RX_CHAT_CTX = re.compile(r"chat_id\"?\s*[:=]\s*\"?(-?\d{6,14})")
RX_CHAT = re.compile(r"^-?(?:100\d{10}|\d{9,10})$")
RX_IPSTR = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})(?::\d{1,5})?(?:/.*)?$")
RX_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
RX_PHONE = re.compile(r"(?<!\d)\+?998\d{9}(?!\d)")
RX_CARD = re.compile(r"(?<!\d)(?:8600|9860|5614)\d{12}(?!\d)")
RX_B64 = re.compile(r"^[A-Za-z0-9+/]{20,}={0,2}$")
RX_DOUBLE_EXT = re.compile(r"\.(jpe?g|png|gif|pdf|mp4|mov|docx?|xlsx?|txt)\.apk$", re.I)

PACKER_LIBS = {"libjiagu": "Qihoo 360 Jiagu", "libdexhelper": "SecNeo DexHelper", "libsecexe": "Bangcle",
               "libsecmain": "Bangcle", "libexecmain": "Ijiami", "libexec.so": "Ijiami", "libshella": "Tencent Legu",
               "libshellx": "Tencent Legu", "libmobisec": "Alibaba", "libnqshield": "NQ Shield", "libapkprotect": "APKProtect",
               "libbaiduprotect": "Baidu", "libtosprotection": "Tencent", "libprotectclass": "Qihoo 360", "libsgmain": "Alibaba SG"}
STUB_APPS = {"com.stub.stubapp": "Qihoo 360 Jiagu", "com.secneo.apkwrapper": "SecNeo DexHelper", "com.tencent.stubshell": "Tencent Legu",
             "s.h.e.l.l.": "Ijiami", "com.baidu.protect": "Baidu", "com.shell.superapplication": "Ijiami",
             "com.bangcle.": "Bangcle", "com.qihoo.util.stubapp": "Qihoo 360 Jiagu"}
MEDIA_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp3", ".mp4", ".ogg", ".wav", ".ttf", ".otf", ".woff", ".zip", ".gz", ".mov")
# Siqilgan resurslar (til paketlari, emoji, shriftlar, ML modellari): yuqori entropiya — bu virus emas
RES_EXT = (".spo", ".oba", ".pack", ".jsc", ".bundle", ".so", ".webp", ".heic", ".flac", ".aac", ".m4a",
           ".tflite", ".onnx", ".pb", ".model", ".bin.gz", ".br", ".zst", ".lz4", ".xz", ".bz2", ".7z", ".woff2")
RES_PATH_HINTS = ("compressed/", "strings/", "/i18n/", "locale", "emoji", "font", "/ml/", "model", "lottie",
                  "animations/", "lang/", "translations/", "/res/raw/firebase", "mlkit", "tensor")


def _is_resource_path(fn):
    low = fn.lower()
    return any(h in low for h in RES_PATH_HINTS)
RX_ASCII = re.compile(rb"[\x20-\x7e]{6,}")


def _entropy(b):
    import math
    if not b:
        return 0.0
    cnt = [0] * 256
    for x in b:
        cnt[x] += 1
    n = len(b)
    return -sum(c / n * math.log2(c / n) for c in cnt if c)


LINK_KINDS = {"tg_token", "tg_chat", "domain", "ip", "cert", "card", "email", "phone", "sha256", "package"}


def _hashes(b):
    return {"md5": hashlib.md5(b).hexdigest(), "sha1": hashlib.sha1(b).hexdigest(),
            "sha256": hashlib.sha256(b).hexdigest()}


def _open_zip(data, notes):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        z.testzip  # noqa
        if any(i.flag_bits & 0x1 for i in z.infolist()):
            raise RuntimeError("enc")
        return z
    except RuntimeError:
        pass
    except zipfile.BadZipFile:
        raise ValueError("Fayl APK (ZIP) emas yoki buzilgan")
    # soxta "shifrlangan" bayrog'i — tahlilchilarni chalg'itish usuli
    notes.append("fake_encryption")
    b = bytearray(data)
    for sig, off in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = b.find(sig)
        while i != -1:
            b[i + off] &= 0xFE
            i = b.find(sig, i + 4)
    return zipfile.ZipFile(io.BytesIO(bytes(b)))


def _read(z, info):
    if info.file_size > MAX_ENTRY:
        return b""
    with z.open(info) as f:
        return f.read(MAX_ENTRY)


def _cert_info(der):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    c = x509.load_der_x509_certificate(der)
    subj, iss = c.subject.rfc4514_string(), c.issuer.rfc4514_string()
    try:
        nb, na = c.not_valid_before_utc, c.not_valid_after_utc
    except AttributeError:
        nb, na = c.not_valid_before, c.not_valid_after
    return {"subject": subj, "issuer": iss, "sha256": c.fingerprint(hashes.SHA256()).hex(),
            "self_signed": subj == iss, "not_before": nb.strftime("%Y-%m-%d"),
            "not_after": na.strftime("%Y-%m-%d"), "serial": format(c.serial_number, "x")}


def _sig_block_certs(data):
    """APK Signature Scheme v2/v3 blokidan sertifikatlar."""
    out, schemes = [], []
    eocd = data.rfind(b"PK\x05\x06", max(0, len(data) - 70000))
    if eocd < 0:
        return out, schemes
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    if cd_off < 24 or data[cd_off - 16:cd_off] != b"APK Sig Block 42":
        return out, schemes
    size = struct.unpack_from("<Q", data, cd_off - 24)[0]
    start = cd_off - size - 8
    p, end = start + 8, cd_off - 24
    while p + 12 <= end:
        ln, bid = struct.unpack_from("<QI", data, p)
        val = data[p + 12:p + 8 + ln]
        if bid in (0x7109871a, 0xf05368c0):
            schemes.append("v2" if bid == 0x7109871a else "v3")
            try:
                q = 4  # signers seq length
                sl = struct.unpack_from("<I", val, q)[0]; q += 4
                sd_len = struct.unpack_from("<I", val, q)[0]; q += 4
                sd = val[q:q + sd_len]
                dl = struct.unpack_from("<I", sd, 0)[0]
                r = 4 + dl
                cl = struct.unpack_from("<I", sd, r)[0]; r += 4
                ce = r + cl
                while r < ce:
                    one = struct.unpack_from("<I", sd, r)[0]; r += 4
                    out.append(sd[r:r + one]); r += one
                del sl
            except Exception:
                pass
        p += 8 + ln
    return out, schemes


def _b64_decode(s):
    if len(s) % 4 or not RX_B64.match(s):
        return None
    try:
        d = base64.b64decode(s, validate=True)
        t = d.decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None
    if not t or sum(ch.isprintable() for ch in t) / len(t) < 0.95:
        return None
    return t


class _Iocs:
    def __init__(self):
        self.items, self.seen = [], set()

    def add(self, kind, value, src, hidden=False):
        key = (kind, value)
        if key in self.seen:
            for it in self.items:
                if (it["kind"], it["value"]) == key and hidden:
                    it["hidden"] = True
            return
        self.seen.add(key)
        self.items.append({"kind": kind, "value": value, "src": src, "hidden": hidden})


def _scan_text(text, src, io_, hidden=False, depth=0):
    for m in RX_TOKEN.finditer(text):
        io_.add("tg_token", m.group(1), src, hidden)
    for m in RX_CHAT_CTX.finditer(text):
        io_.add("tg_chat", m.group(1), src, hidden)
    for m in RX_URL.finditer(text):
        url = m.group(0).rstrip(".,);]}")
        host = re.sub(r"^[a-z]+://", "", url, flags=re.I).split("/")[0].split("?")[0]
        host = host.split("@")[-1].split(":")[0].lower()
        if not host or host in ALLOW_HOSTS or any(host.endswith("." + a) for a in ALLOW_HOSTS):
            continue
        if host in ("example.com", "www.example.com", "example.org", "example.net", "localhost"):
            continue
        if host == "api.telegram.org":
            url = RX_TOKEN.sub("<TOKEN>", url)
        io_.add("url", url, src, hidden)
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
            o = host.split(".")
            if all(int(x) <= 255 for x in o) and not (o[0] in ("127", "0", "10") or host.startswith("192.168.")
                    or (o[0] == "172" and 16 <= int(o[1]) <= 31) or o[0] == "255"):
                io_.add("ip", host, src, hidden)
        elif host not in NON_LINKING_HOSTS and "." in host:
            io_.add("domain", host, src, hidden)
    for m in RX_EMAIL.finditer(text):
        dom = m.group(0).rsplit("@", 1)[-1].lower()
        if dom in ALLOW_HOSTS or any(dom.endswith("." + a) for a in ALLOW_HOSTS) or dom in ("android.com", "google.com", "example.com"):
            continue
        io_.add("email", m.group(0), src, hidden)
    for m in RX_PHONE.finditer(text):
        v = m.group(0)
        io_.add("phone", v if v.startswith("+") else "+" + v, src, hidden)
    for m in RX_CARD.finditer(text):
        io_.add("card", m.group(0), src, hidden)
    if depth < 2:
        for tokn in re.findall(r"[A-Za-z0-9+/]{20,}={0,2}", text):
            dec = _b64_decode(tokn)
            if dec:
                _scan_text(dec, src + " (base64)", io_, True, depth + 1)


def analyze(data, filename="sample.apk", _depth=0):
    notes = []
    res = {"file": {"name": filename, "size": len(data), **_hashes(data)}, "notes": notes}
    z = _open_zip(data, notes)
    infos = z.infolist()
    names = [i.filename for i in infos]
    res["entries"] = len(names)

    # ---- manifest
    man, man_strings = None, []
    if "AndroidManifest.xml" in names:
        raw = _read(z, z.getinfo("AndroidManifest.xml"))
        try:
            man, man_strings = axml.decode(raw)
        except Exception:
            notes.append("broken_manifest")
    else:
        notes.append("no_manifest")
    root = next((c for c in man["children"] if c["tag"] == "manifest"), None) if man else None
    ma = root["attrs"] if root else {}
    res["package"] = str(ma.get("package", "?"))
    res["version_name"] = str(ma.get("versionName", ""))
    res["version_code"] = ma.get("versionCode", "")
    sdk = next(axml.find_all(root, "uses-sdk"), None) if root else None
    res["min_sdk"] = sdk["attrs"].get("minSdkVersion") if sdk else None
    res["target_sdk"] = sdk["attrs"].get("targetSdkVersion") if sdk else None
    app = next(axml.find_all(root, "application"), None) if root else None
    label = app["attrs"].get("label", "") if app else ""
    res["label"] = label if isinstance(label, str) and not label.startswith("@0x") else ""

    perms = []
    if root:
        for p in axml.find_all(root, "uses-permission"):
            n = str(p["attrs"].get("name", ""))
            if n and n not in perms:
                perms.append(n)

    def comp(tag):
        out = []
        for c in (axml.find_all(app, tag) if app else []):
            acts = [str(a["attrs"].get("name", "")) for a in axml.find_all(c, "action")]
            cats = [str(a["attrs"].get("name", "")) for a in axml.find_all(c, "category")]
            pr = [f["attrs"].get("priority") for f in axml.find_all(c, "intent-filter") if "priority" in f["attrs"]]
            out.append({"name": str(c["attrs"].get("name", "")), "permission": str(c["attrs"].get("permission", "") or ""),
                        "actions": acts, "categories": cats, "priority": pr[0] if pr else None})
        return out
    acts = comp("activity") + comp("activity-alias")
    recv, serv = comp("receiver"), comp("service")
    launcher = any("android.intent.category.LAUNCHER" in a["categories"] for a in acts)
    res["components"] = {"activities": [a["name"] for a in acts], "receivers": recv, "services": serv, "launcher": launcher}
    bound = {s["permission"].split(".")[-1] for s in serv if s["permission"]}

    perm_rows, score = [], 0
    for n in perms:
        short = n.split(".")[-1]
        pts, lvl, uz, ru = PERMS.get(short, (0, "low", "", ""))
        score += pts
        perm_rows.append({"name": n, "short": short, "level": lvl, "points": pts, "uz": uz, "ru": ru})
    for b in bound:
        if b in PERMS and b.startswith("BIND_"):
            pts, lvl, uz, ru = PERMS[b]
            score += pts
            perm_rows.append({"name": "android.permission." + b, "short": b, "level": lvl, "points": pts, "uz": uz, "ru": ru, "service": True})
    perm_rows.sort(key=lambda r: -r["points"])
    res["permissions"] = perm_rows
    pset = {r["short"] for r in perm_rows}
    perm_total = score

    # ---- sertifikat
    certs, schemes = [], []
    for n in names:
        if re.match(r"META-INF/[^/]+\.(RSA|DSA|EC)$", n, re.I):
            try:
                from cryptography.hazmat.primitives.serialization import pkcs7, Encoding
                for c in pkcs7.load_der_pkcs7_certificates(_read(z, z.getinfo(n))):
                    certs.append(c.public_bytes(Encoding.DER))
                schemes.append("v1")
            except Exception:
                notes.append("bad_v1_signature")
    c2, s2 = _sig_block_certs(data)
    certs += c2
    schemes += s2
    cert = None
    if certs:
        try:
            cert = _cert_info(certs[0])
        except Exception:
            cert = None
    res["cert"] = {**(cert or {}), "schemes": sorted(set(schemes))} if cert else {"schemes": sorted(set(schemes))}

    # ---- satrlar
    io_ = _Iocs()
    dex_strings, dex_count = [], 0
    for i in infos:
        if re.match(r"(classes\d*\.dex)$", i.filename):
            dex_count += 1
            try:
                dex_strings += dex.read_strings(_read(z, i))
            except Exception:
                notes.append("bad_dex")
    res["dex_count"], res["strings_count"] = dex_count, len(dex_strings)
    for s in dex_strings:
        if len(s) < 4000:
            _scan_text(s, "classes.dex", io_)
    for s in man_strings:
        _scan_text(s, "AndroidManifest.xml", io_)
    for i in infos:
        fn = i.filename
        if fn.startswith(("assets/", "res/raw/")) or fn.endswith((".json", ".txt", ".xml", ".properties", ".js", ".html")):
            if fn == "AndroidManifest.xml" or i.file_size > MAX_TEXT:
                continue
            try:
                t = _read(z, i).decode("utf-8")
            except Exception:
                continue
            _scan_text(t, fn, io_)
    # ---- native kutubxonalar (.so)
    native_hit, packer = False, None
    for i in infos:
        fn = i.filename
        if fn.startswith("lib/") and fn.endswith(".so"):
            low = fn.rsplit("/", 1)[-1].lower()
            for k, v in PACKER_LIBS.items():
                if low.startswith(k) or low == k:
                    packer = packer or v
            if i.file_size <= 32 * 1024 * 1024:
                before = len(io_.items)
                for m in RX_ASCII.findall(_read(z, i))[:200000]:
                    _scan_text(m.decode("ascii"), fn, io_)
                if len(io_.items) > before:
                    native_hit = True
    app_cls = str(app["attrs"].get("name", "")) if app else ""
    for k, v in STUB_APPS.items():
        if app_cls.lower().startswith(k):
            packer = packer or v
    res["app_class"] = app_cls
    res["packer"] = packer

    # ---- ichki yuklamalar: APK/DEX ichidagi APK/DEX, shifrlangan bloklar
    nested, blobs = [], []
    for i in infos:
        fn = i.filename
        if not fn.startswith(("assets/", "res/raw/")) or i.file_size > 40 * 1024 * 1024 or i.file_size < 64:
            continue
        b = _read(z, i)
        if b[:4] == b"dex\n":
            try:
                for s_ in dex.read_strings(b):
                    _scan_text(s_, fn, io_)
                nested.append({"path": fn, "type": "dex", "verdict": None})
            except Exception:
                pass
        elif b[:4] == b"PK\x03\x04" and _depth < 2:
            try:
                inner = analyze(b, fn.rsplit("/", 1)[-1], _depth + 1)
            except Exception:
                inner = None
            if inner and inner.get("package") not in (None, "?"):
                for it in inner["iocs"]:
                    io_.add(it["kind"], it["value"], fn + " → " + it["src"], True)
                nested.append({"path": fn, "type": "apk", "package": inner["package"], "label": inner["label"],
                               "score": inner["score"], "verdict": inner["verdict"], "family": inner["family"],
                               "permissions": [p["short"] for p in inner["permissions"] if p["points"] > 0],
                               "sha256": inner["file"]["sha256"]})
        elif not fn.lower().endswith(MEDIA_EXT + RES_EXT) and not _is_resource_path(fn) \
                and i.file_size >= 32 * 1024 and _entropy(b[:65536]) > 7.6:
            blobs.append({"path": fn, "size": i.file_size})
    # Ko'p "yuqori entropiyali" fayl — bu deyarli har doim siqilgan resurslar (til paketlari, emoji),
    # yashirin virus yuklamasi emas. Bitta-ikkita bo'lsagina shubhali.
    if len(blobs) > 4:
        blobs = []
    res["nested"], res["encrypted_blobs"] = nested, blobs

    has_token = any(x["kind"] == "tg_token" for x in io_.items)
    if has_token or any(s == "chat_id" for s in dex_strings):
        for s in dex_strings:
            if RX_CHAT.match(s):
                io_.add("tg_chat", s, "classes.dex")
    if cert and cert.get("sha256"):
        io_.add("cert", cert["sha256"], "META-INF")
    res["iocs"] = io_.items
    joined = "\n".join(dex_strings[:200000])
    res["demo_sample"] = "APKDETECT-DEMO-SAMPLE" in joined
    api = joined  # dex satrlari: API sinflari va metodlari shu yerda

    def has(*subs):
        return any(x in api for x in subs)

    # ---- xulq-atvor
    beh = []

    def B(bid, pts, sev, uz, ru):
        nonlocal score
        score += pts
        beh.append({"id": bid, "points": pts, "sev": sev, "uz": uz, "ru": ru})
    sms_perm = bool(pset & {"RECEIVE_SMS", "READ_SMS"})
    sms_recv = [r for r in recv if "android.provider.Telephony.SMS_RECEIVED" in r["actions"]]
    kinds = {x["kind"] for x in io_.items}
    tg = has_token or "api.telegram.org" in joined
    server_c2 = bool(kinds & {"ip", "domain"})
    if sms_recv:
        pr = sms_recv[0]["priority"]
        B("sms_intercept", 10, "high", f"SMS kelishi bilan uni ushlaydi{' (priority ' + str(pr) + ' — boshqa ilovalardan oldin)' if pr else ''}",
          f"Перехватывает СМС в момент получения{' (priority ' + str(pr) + ' — раньше других приложений)' if pr else ''}")
    if sms_perm and tg:
        B("sms_to_telegram", 20, "high", "O'g'irlangan SMS larni jinoyatchining Telegram-botiga yuboradi",
          "Пересылает украденные СМС в Telegram-бот преступника")
    if sms_perm and server_c2:
        B("sms_to_server", 15, "high", "Ma'lumotlarni jinoyatchi serveriga yuboradi", "Отправляет данные на сервер преступника")
    if root and not launcher:
        B("hidden_icon", 10, "high", "O'rnatilgandan keyin ilova belgisi ko'rinmaydi — odam uni topib o'chira olmaydi",
          "После установки иконка не видна — человек не может найти и удалить приложение")
    if any("android.intent.action.BOOT_COMPLETED" in r["actions"] for r in recv):
        B("autostart", 5, "medium", "Telefon qayta yoqilganda o'zi ishga tushadi", "Сам запускается после перезагрузки телефона")
    targets = sorted({v for k, v in BANK_APPS.items() if k in joined})
    if targets and (pset & {"SYSTEM_ALERT_WINDOW", "BIND_ACCESSIBILITY_SERVICE"} or "TYPE_APPLICATION_OVERLAY" in joined):
        B("overlay_bank", 15, "high", "Bank ilovalarini kuzatadi va ular ustidan soxta oyna chiqaradi: " + ", ".join(targets),
          "Следит за банковскими приложениями и показывает поверх них поддельное окно: " + ", ".join(targets))
    if any(x["hidden"] and "base64" in x["src"] for x in io_.items):
        B("obfuscation", 10, "high", "Manzil va tokenlar base64 bilan yashirilgan — tekshiruvdan qochish uchun",
          "Адреса и токены спрятаны в base64 — чтобы обойти проверку")
    if "READ_CONTACTS" in pset and (pset & {"SEND_SMS"} or tg):
        B("spread", 5, "medium", "Kontaktlarni olib, keyingi qurbonlarga tarqalishi mumkin", "Может забрать контакты и разослать себя следующим жертвам")
    if "fake_encryption" in notes or "broken_manifest" in notes:
        B("anti_analysis", 10, "high", "Faylda tahlilni buzish uchun ataylab qilingan nuqsonlar bor", "Файл специально испорчен, чтобы помешать анализу")
    # --- API iz-belgilari bo'yicha xatti-harakatlar (strings jadvalidan)
    accessibility = "BIND_ACCESSIBILITY_SERVICE" in bound or has("android/accessibilityservice/AccessibilityService")
    remote_ctrl = accessibility and has("performGlobalAction", "dispatchGesture", "getRootInActiveWindow")
    if remote_ctrl:
        B("remote_control", 20, "high", "Ekrandagi harakatlarni o'zi bajaradi (bosish, yozish, tasdiqlash) — qurilmani masofadan boshqaradi",
          "Сам выполняет действия на экране (нажатия, ввод, подтверждения) — удалённое управление устройством")
    if has("createScreenCaptureIntent", "MediaProjectionManager", "createVirtualDisplay") or "FOREGROUND_SERVICE_MEDIA_PROJECTION" in pset:
        B("screen_capture", 15, "high", "Ekran tasvirini uzatadi/yozib oladi (MediaProjection) — parol va kodlarni ko'radi",
          "Передаёт/записывает изображение экрана (MediaProjection) — видит пароли и коды")
    cam = ("CAMERA" in pset or "FOREGROUND_SERVICE_CAMERA" in pset) and has("takePicture", "openCamera", "ProcessCameraProvider", "camera2/CameraManager")
    if cam and any(s.get("name", "").lower().endswith("service") for s in serv):
        B("camera_spy", 15, "high", "Kamerani fon xizmatida ishlatadi — yashirincha suratga oladi/video uzatadi",
          "Использует камеру в фоновой службе — скрытно снимает/передаёт видео")
    if has("MediaRecorder", "AudioRecord") and "RECORD_AUDIO" in pset:
        B("mic_spy", 15, "high", "Mikrofondan ovoz yozib oladi", "Записывает звук с микрофона")
    if "BIND_NOTIFICATION_LISTENER_SERVICE" in bound or has("onNotificationPosted", "getActiveNotifications"):
        B("notif_read", 10, "high", "Bildirishnomalarni o'qiydi — bank va Telegram kodlari ko'rinadi",
          "Читает уведомления — видны коды банка и Telegram")
    if has("ServerSocket") or re.search(r"https?://127\.0\.0\.1|http://0\.0\.0\.0|:8080", api):
        B("local_server", 10, "high", "O'z serverini ochadi — qurilmani boshqa joydan ulanib boshqarish mumkin",
          "Поднимает свой сервер — к устройству можно подключаться и управлять им извне")
    if has("REQUEST_DELETE_PACKAGES", "ACTION_UNINSTALL_PACKAGE", "android.intent.action.DELETE", "PackageInstaller") or "REQUEST_DELETE_PACKAGES" in pset:
        B("self_uninstall", 10, "high", "Ilovalarni o'chirishni boshqaradi (o'zini yoki boshqasini olib tashlashi mumkin)",
          "Управляет удалением приложений (может убрать себя или другое)")
    if "BIND_DEVICE_ADMIN" in bound or has("DeviceAdminReceiver", "DevicePolicyManager"):
        B("device_admin", 10, "high", "Qurilma administratori huquqini so'raydi — o'chirishga qarshi himoyalanadi",
          "Запрашивает права администратора устройства — защищается от удаления")
    inner_bad = [n for n in nested if n.get("verdict") in ("danger", "suspicious")]
    for n in nested:
        if n["type"] == "apk":
            bad = n["verdict"] == "danger"
            B("dropper", 50 if bad else 15, "high",
              f"Ichida yashirin ikkinchi ilova bor ({n['path']}) — o'rnatilgach uni o'rnatadi. Ichki ilova: {n['family']['uz']}, {n['score']}/100",
              f"Внутри спрятано второе приложение ({n['path']}) — после установки оно его ставит. Вложенное: {n['family']['ru']}, {n['score']}/100")
        else:
            B("nested_dex", 10, "high", f"Ichida qo'shimcha kod fayli bor ({n['path']}) — keyin yuklanadi",
              f"Внутри спрятан дополнительный файл кода ({n['path']}) — загружается позже")
    if packer:
        B("packed", 15, "high", f"Fayl «{packer}» himoyachisi bilan o'ralgan: asl kod shifrlangan. Statik tahlil cheklangan — dinamik tahlil kerak",
          f"Файл упакован защитником «{packer}»: настоящий код зашифрован. Статический анализ ограничен — нужен динамический")
    if blobs and has("DexClassLoader", "InMemoryDexClassLoader", "loadDex", "Cipher", "AES/"):
        paths = ", ".join(b["path"] for b in blobs[:3])
        B("encrypted_payload", 15, "high", f"Shifrlangan yashirin yuklama ({paths}) — telefonda ochilib ishga tushadi",
          f"Зашифрованная скрытая начинка ({paths}) — расшифровывается и запускается на телефоне")
    if native_hit:
        B("native_ioc", 5, "high", "Jinoyat izlari native kutubxonada (.so) yashirilgan", "Следы преступника спрятаны в нативной библиотеке (.so)")
    if any(k in joined for k in ("DexClassLoader", "InMemoryDexClassLoader", "PathClassLoader;->loadClass")):
        B("dynamic_load", 5, "medium", "Kodni ish vaqtida yuklaydi (DexClassLoader) — haqiqiy vazifasi yashirilgan bo'lishi mumkin",
          "Загружает код во время работы (DexClassLoader) — настоящая функция может быть скрыта")

    # ---- niqob
    dis = []
    fname = filename.lower()
    if RX_DOUBLE_EXT.search(fname):
        ext = RX_DOUBLE_EXT.search(fname).group(1)
        score += 10
        dis.append({"id": "double_ext", "uz": f"Fayl nomi .{ext} ga o'xshatilgan, aslida bu ilova (.apk)",
                    "ru": f"Имя файла притворяется .{ext}, а на самом деле это приложение (.apk)"})
    blob = (fname + " " + res["label"].lower() + " " + res["package"].lower())
    lure = sorted({w for w in LURE if w in blob})
    if lure:
        score += 5
        dis.append({"id": "lure", "uz": "Ishonchni qozonish uchun nom tanlangan: " + ", ".join(lure),
                    "ru": "Название подобрано, чтобы вызвать доверие: " + ", ".join(lure)})
    brands = sorted({b for b in BRANDS if b in blob})
    if brands and cert and cert.get("self_signed"):
        score += 5
        dis.append({"id": "brand", "uz": "Rasmiy brend nomidan foydalanadi (" + ", ".join(brands) + "), lekin rasmiy imzosi yo'q",
                    "ru": "Использует название бренда (" + ", ".join(brands) + "), но без официальной подписи"})
    if cert and "Google" in cert.get("subject", "") and cert.get("self_signed"):
        score += 5
        dis.append({"id": "fake_cert", "uz": "Sertifikat Google nomidan, lekin o'z-o'zidan imzolangan — soxta",
                    "ru": "Сертификат от имени Google, но самоподписанный — подделка"})
    res["disguise"] = dis

    # ---- YOLG'ON SIGNALGA QARSHI: imkoniyatlar faqat yashirinlik/o'g'irlik belgisi bilan birga xavfli hisoblanadi
    # (oddiy messenjer ham kamera, mikrofon, ekran, kontaktlardan foydalanadi)
    GATED = {"screen_capture", "camera_spy", "mic_spy", "notif_read", "remote_control",
             "local_server", "self_uninstall", "device_admin", "spread", "dynamic_load"}
    MAL = {"sms_to_telegram", "sms_to_server", "sms_intercept", "hidden_icon", "dropper", "nested_dex",
           "packed", "encrypted_payload", "obfuscation", "overlay_bank", "anti_analysis"}
    ids_b = {b["id"] for b in beh}
    b64_tok = any(x["hidden"] and "base64" in x["src"] and x["kind"] == "tg_token" for x in io_.items)
    # qonuniylik belgilari (mashhur SDK, katta hajm, ko'p komponent, ishonchli zamonaviy imzo)
    gms = any(k in joined for k in ("Lcom/google/android/gms/", "Lcom/google/firebase/", "Lcom/android/billingclient/"))
    comp_n = len(acts) + len(recv) + len(serv)
    debug_cert = bool(cert and "Android Debug" in cert.get("subject", ""))
    modern_sig = bool(cert and set(cert.get("schemes", [])) & {"v2", "v3"}) and not debug_cert
    big = res["file"]["size"] > 1_500_000 and dex_count >= 2
    legit = sum([gms, comp_n >= 12, modern_sig, big, bool(res["components"]["launcher"] and comp_n >= 6)])
    res["legit_signals"] = {"gms": gms, "components": comp_n, "modern_signature": modern_sig, "large": big, "score": legit}

    # QATTIQ vredonos belgisi — hatto katta/imzolangan ilovada ham xavf deb hisoblanadi
    has_tg_token = any(x["kind"] == "tg_token" for x in io_.items)
    hard_mal = bool(
        (has_tg_token and sms_perm) or b64_tok
        or ("hidden_icon" in ids_b and sms_perm)
        or "dropper" in ids_b
        or "overlay_bank" in ids_b
        or any(d["id"] in ("double_ext", "fake_cert") for d in dis)
        or ("packed" in ids_b and sms_perm and not modern_sig)
        or ("anti_analysis" in ids_b and (sms_perm or "obfuscation" in ids_b))
    )
    # YUMSHOQ belgi — qonuniy messenjer ham qiladi (o'z serveriga ma'lumot, SMS-kod, siqilgan resurs)
    SOFT_MAL = {"sms_to_telegram", "sms_to_server", "sms_intercept", "encrypted_payload", "obfuscation", "nested_dex", "packed", "anti_analysis"}
    soft_ctx = bool(ids_b & SOFT_MAL)
    # Ishonchli, yirik, mashhur SDK li, zamonaviy imzolangan ilova qattiq belgisiz xavfli deb topilmaydi
    strong_legit = legit >= 3  # yirik + mashhur SDK + ko'p komponent: deyarli har doim qonuniy
    mal_ctx = hard_mal or (soft_ctx and not strong_legit)
    res["mal_context"] = mal_ctx
    res["hard_mal"] = hard_mal

    if not mal_ctx:
        DROP = GATED | SOFT_MAL | {"native_ioc"}
        dropped = [b for b in beh if b["id"] in DROP]
        beh = [b for b in beh if b["id"] not in DROP]
        score -= sum(b["points"] for b in dropped)
        if perm_total > 20:  # imkoniyat ruxsatlari yolg'iz o'zi xavf deb hisoblanmaydi
            score -= perm_total - 20
        cap = 12 if strong_legit else 15 if legit >= 3 else 30 if legit == 2 else 45 if legit == 1 else 100
        score = min(score, cap)
    res["behaviors"] = beh

    score = max(0, min(100, score))
    res["score"] = score
    res["verdict"] = "danger" if score >= 70 else "suspicious" if score >= 40 else "clean"
    bids = {b["id"] for b in beh}
    if {"remote_control", "screen_capture"} & bids and (cam or "notif_read" in bids or remote_ctrl):
        pass  # RAT nomi quyida
    if inner_bad and nested[0]["type"] == "apk":
        f0 = inner_bad[0]["family"]
        fam = ("Dropper (yashirin o'rnatuvchi) → " + f0["uz"], "Дроппер (скрытый установщик) → " + f0["ru"])
    elif mal_ctx and {"remote_control", "screen_capture", "camera_spy", "local_server"} & bids and len({"remote_control", "screen_capture", "camera_spy", "mic_spy", "notif_read", "local_server", "self_uninstall"} & bids) >= 2:
        fam = ("Masofadan boshqaruv / josuslik ilovasi (RAT)", "Приложение удалённого управления / слежки (RAT)")
    elif "BIND_ACCESSIBILITY_SERVICE" in pset and (targets or "SYSTEM_ALERT_WINDOW" in pset):
        fam = ("Bank-troyan: soxta oyna + maxsus imkoniyatlar", "Банковский троян: поддельное окно + спецвозможности")
    elif sms_perm and tg:
        fam = ("SMS-o'g'ri: Telegram-bot orqali", "СМС-стилер: через Telegram-бот")
    elif sms_perm and server_c2:
        fam = ("SMS-o'g'ri: server orqali", "СМС-стилер: через сервер")
    elif (packer or blobs) and score >= 40:
        fam = ("O'ralgan/shifrlangan zararli ilova — dinamik tahlil kerak", "Упакованное/зашифрованное вредоносное ПО — нужен динамический анализ")
    elif score >= 40:
        fam = ("Shubhali ilova", "Подозрительное приложение")
    else:
        fam = ("Xavfli belgilar topilmadi", "Опасных признаков не найдено")
    if res["verdict"] == "clean":  # toza verdikt — zararli oila nomi ko'rsatilmaydi
        fam = ("Xavfli belgilar topilmadi", "Опасных признаков не найдено")
        res["packer"] = None
        res["encrypted_blobs"] = []
    res["family"] = {"uz": fam[0], "ru": fam[1]}
    res["actions"] = recommendations(res)
    return res


def recommendations(r):
    k = {x["kind"] for x in r["iocs"]}
    out = []
    A = lambda uz, ru: out.append({"uz": uz, "ru": ru})
    if r["verdict"] != "clean":
        A("Jabrlanuvchi: ilovani o'chirish, bank kartasini bloklab qayta chiqarish, Telegram va bank ilovasidagi boshqa seanslarni yakunlash",
          "Потерпевшему: удалить приложение, заблокировать и перевыпустить карту, завершить другие сеансы в Telegram и банковском приложении")
    if "tg_token" in k:
        A("Telegram kompaniyasiga bot egasi va yaratilgan sana haqida rasmiy so'rov yuborish; botni bloklashni talab qilish",
          "Направить официальный запрос в Telegram о владельце бота и дате создания; потребовать блокировку бота")
    if "tg_chat" in k:
        A("chat_id — o'g'irlangan SMS lar boradigan akkaunt/guruh. Uning egasini Telegram orqali aniqlash",
          "chat_id — аккаунт/группа, куда приходят украденные СМС. Установить владельца через Telegram")
    if k & {"domain", "ip"}:
        A("Server/domen bo'yicha hosting provayder va registratorga so'rov; UZCERT orqali bloklash",
          "Запрос хостинг-провайдеру и регистратору по серверу/домену; блокировка через UZCERT")
    if "card" in k:
        A("Topilgan karta raqamlari bo'yicha banklarga so'rov va kartalarni bloklash",
          "Запрос в банки по найденным номерам карт и их блокировка")
    bset = {b["id"] for b in r["behaviors"]}
    if {"remote_control", "screen_capture", "camera_spy", "mic_spy", "local_server"} & bset:
        A("Dinamik tahlil: qurilmani masofadan boshqarish/uzatish qayerga borishini aniqlash uchun tarmoq trafigini yozib olish (qum qutisi)",
          "Динамический анализ: записать сетевой трафик в песочнице, чтобы установить, куда идёт управление/передача с устройства")
    if r.get("packer") or r.get("encrypted_blobs"):
        A("Faylni izolyatsiya qilingan qum qutisida (Android emulyator, internetsiz yoki nazoratli tarmoqda) ishga tushirib, tarmoq so'rovlarini yozib olish — dinamik tahlil",
          "Запустить файл в изолированной песочнице (эмулятор Android без интернета или с контролируемой сетью) и записать сетевые запросы — динамический анализ")
    if any(n["type"] == "apk" for n in r.get("nested", [])):
        A("Ichki (yashirin) ilovani alohida dalil sifatida qayd etish: SHA-256 " + r["nested"][0].get("sha256", "")[:16] + "…",
          "Зафиксировать вложенное (скрытое) приложение как отдельное доказательство: SHA-256 " + r["nested"][0].get("sha256", "")[:16] + "…")
    if r["verdict"] != "clean":
        A("Fayl xeshini (SHA-256) dalil sifatida qayd etish; boshqa hududlardagi o'xshash ishlarni tekshirish",
          "Зафиксировать хеш файла (SHA-256) как доказательство; проверить похожие дела в других регионах")
    return out

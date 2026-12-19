"""SQLite ombori, foydalanuvchilar, audit va ishlarni guruhlarga bog'lash."""
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading

from cryptography.fernet import Fernet

from .analyzer import LINK_KINDS

DATA = os.environ.get("APKDETECT_DATA", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"))
os.makedirs(os.path.join(DATA, "karantin"), exist_ok=True)
DB_PATH = os.path.join(DATA, "apkdetect.db")
_lock = threading.RLock()

REGIONS = ["Qoraqalpog'iston Respublikasi", "Andijon viloyati", "Buxoro viloyati", "Farg'ona viloyati",
           "Jizzax viloyati", "Xorazm viloyati", "Namangan viloyati", "Navoiy viloyati",
           "Qashqadaryo viloyati", "Samarqand viloyati", "Sirdaryo viloyati", "Surxondaryo viloyati",
           "Toshkent viloyati", "Toshkent shahri"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, pw TEXT, salt TEXT,
  role TEXT, full_name TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, expires TEXT);
CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY, sha256 TEXT UNIQUE, md5 TEXT, sha1 TEXT, size INTEGER,
  filename TEXT, package TEXT, label TEXT, score INTEGER, verdict TEXT, family_uz TEXT, family_ru TEXT,
  analysis TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS iocs(id INTEGER PRIMARY KEY, sample_id INTEGER, kind TEXT, value TEXT, src TEXT, hidden INTEGER);
CREATE INDEX IF NOT EXISTS ix_iocs ON iocs(kind, value);
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, case_no TEXT, region TEXT, incident_date TEXT, loss INTEGER,
  channel TEXT, note TEXT, sample_id INTEGER, created_by TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS watchlist(id INTEGER PRIMARY KEY, kind TEXT, value TEXT, label TEXT, created_by TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, username TEXT, action TEXT, detail TEXT, ip TEXT);
"""


def now():
    return dt.datetime.now().replace(microsecond=0).isoformat(sep=" ")


def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


_c = None


def db():
    global _c
    if _c is None:
        _c = conn()
        _c.executescript(SCHEMA)
        _c.commit()
    return _c


def q(sql, args=(), one=False):
    with _lock:
        cur = db().execute(sql, args)
        rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def x(sql, args=()):
    with _lock:
        cur = db().execute(sql, args)
        db().commit()
        return cur.lastrowid


# ------------------------------------------------------------ shifrlash
def _key():
    p = os.path.join(DATA, "secret.key")
    if not os.path.exists(p):
        with open(p, "wb") as f:
            f.write(Fernet.generate_key())
    return open(p, "rb").read()


def store_sample_file(sha256, data):
    """Namuna karantinda SHIFRLANGAN holda saqlanadi — tasodifan ochib bo'lmaydi."""
    p = os.path.join(DATA, "karantin", sha256 + ".enc")
    if not os.path.exists(p):
        with open(p, "wb") as f:
            f.write(Fernet(_key()).encrypt(data))


# ------------------------------------------------------------ foydalanuvchilar
def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def create_user(username, pw, role="investigator", full_name=""):
    salt = secrets.token_hex(16)
    return x("INSERT INTO users(username,pw,salt,role,full_name,created) VALUES(?,?,?,?,?,?)",
             (username, _hash(pw, salt), salt, role, full_name, now()))


def ensure_admin():
    if q("SELECT id FROM users LIMIT 1", one=True):
        return None
    pw = os.environ.get("APKDETECT_ADMIN_PASSWORD") or secrets.token_urlsafe(9)
    create_user("admin", pw, "admin", "Administrator")
    with open(os.path.join(DATA, "BIRINCHI_KIRISH.txt"), "w", encoding="utf-8") as f:
        f.write(f"Login: admin\nParol: {pw}\n\nKirgandan keyin ushbu faylni o'chiring.\n"
                f"После входа удалите этот файл.\n")
    return pw


def check_login(username, pw):
    u = q("SELECT * FROM users WHERE username=?", (username,), one=True)
    if not u or not hmac.compare_digest(u["pw"], _hash(pw, u["salt"])):
        return None
    return u


def new_session(user_id):
    t = secrets.token_urlsafe(32)
    exp = (dt.datetime.now() + dt.timedelta(hours=10)).isoformat()
    x("INSERT INTO sessions VALUES(?,?,?)", (t, user_id, exp))
    return t


def session_user(token):
    if not token:
        return None
    s = q("SELECT * FROM sessions WHERE token=?", (token,), one=True)
    if not s or s["expires"] < dt.datetime.now().isoformat():
        return None
    return q("SELECT id,username,role,full_name FROM users WHERE id=?", (s["user_id"],), one=True)


def drop_session(token):
    x("DELETE FROM sessions WHERE token=?", (token,))


def audit(user, action, detail="", ip=""):
    x("INSERT INTO audit(ts,username,action,detail,ip) VALUES(?,?,?,?,?)", (now(), user, action, detail, ip))


# ------------------------------------------------------------ namuna va ishlar
def save_sample(res, data):
    s = q("SELECT id FROM samples WHERE sha256=?", (res["file"]["sha256"],), one=True)
    if s:
        return s["id"]
    store_sample_file(res["file"]["sha256"], data)
    sid = x("""INSERT INTO samples(sha256,md5,sha1,size,filename,package,label,score,verdict,family_uz,family_ru,analysis,created)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (res["file"]["sha256"], res["file"]["md5"], res["file"]["sha1"], res["file"]["size"], res["file"]["name"],
             res["package"], res["label"], res["score"], res["verdict"], res["family"]["uz"], res["family"]["ru"],
             json.dumps(res, ensure_ascii=False), now()))
    for i in res["iocs"]:
        x("INSERT INTO iocs(sample_id,kind,value,src,hidden) VALUES(?,?,?,?,?)",
          (sid, i["kind"], i["value"], i["src"], int(i["hidden"])))
    x("INSERT INTO iocs(sample_id,kind,value,src,hidden) VALUES(?,?,?,?,0)", (sid, "sha256", res["file"]["sha256"], "fayl"))
    if res["verdict"] != "clean":
        x("INSERT INTO iocs(sample_id,kind,value,src,hidden) VALUES(?,?,?,?,0)", (sid, "package", res["package"], "manifest"))
    return sid


def add_case(case_no, region, date, loss, channel, note, sample_id, user):
    return x("""INSERT INTO cases(case_no,region,incident_date,loss,channel,note,sample_id,created_by,created)
                VALUES(?,?,?,?,?,?,?,?,?)""", (case_no, region, date, int(loss or 0), channel, note, sample_id, user, now()))


def sample(sid):
    r = q("SELECT * FROM samples WHERE id=?", (sid,), one=True)
    if not r:
        return None
    d = dict(r)
    d["analysis"] = json.loads(d["analysis"])
    return d


def case_rows():
    return [dict(r) for r in q("""SELECT c.*, s.verdict, s.score, s.family_uz, s.family_ru, s.filename, s.package, s.label, s.sha256
                                   FROM cases c LEFT JOIN samples s ON s.id=c.sample_id ORDER BY c.incident_date DESC, c.id DESC""")]


# ------------------------------------------------------------ guruhlash
def _link_iocs():
    rows = q("""SELECT i.kind,i.value,i.hidden,c.id AS case_id FROM iocs i JOIN cases c ON c.sample_id=i.sample_id
                JOIN samples s ON s.id=i.sample_id WHERE s.verdict!='clean'""")
    m = {}
    for r in rows:
        if r["kind"] in LINK_KINDS:
            m.setdefault((r["kind"], r["value"]), set()).add(r["case_id"])
    return m


def clusters():
    cases = {c["id"]: c for c in case_rows()}
    parent = {i: i for i in cases}

    def f(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    links = _link_iocs()
    for (_k, _v), ids in links.items():
        ids = [i for i in ids if i in parent]
        for i in ids[1:]:
            ra, rb = f(ids[0]), f(i)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
    groups = {}
    for i in cases:
        groups.setdefault(f(i), []).append(i)
    today = dt.date.today()
    watch = {(w["kind"], w["value"]): dict(w) for w in q("SELECT * FROM watchlist")}
    out = []
    for root, ids in groups.items():
        cs = sorted((cases[i] for i in ids), key=lambda c: c["incident_date"])
        if len(cs) < 2 or all(c["verdict"] == "clean" for c in cs):
            continue
        idset = set(ids)
        shared = []
        for (k, v), cids in links.items():
            inter = cids & idset
            if len(inter) >= 2 and k != "sha256":
                shared.append({"kind": k, "value": v, "cases": len(inter)})
            elif len(inter) >= 2:
                shared.append({"kind": k, "value": v, "cases": len(inter)})
        order = {"tg_chat": 0, "tg_token": 1, "ip": 2, "domain": 3, "card": 4, "phone": 5, "email": 6, "cert": 7, "package": 8, "sha256": 9}
        shared.sort(key=lambda s: (order.get(s["kind"], 99), -s["cases"]))
        dates = [dt.date.fromisoformat(c["incident_date"]) for c in cs]
        last7 = sum(1 for d in dates if (today - d).days < 7)
        prev7 = sum(1 for d in dates if 7 <= (today - d).days < 14)
        wl = [watch[(s["kind"], s["value"])] for s in shared if (s["kind"], s["value"]) in watch]
        fam = {}
        for c in cs:
            if c["family_uz"]:
                fam[(c["family_uz"], c["family_ru"])] = fam.get((c["family_uz"], c["family_ru"]), 0) + 1
        top = max(fam, key=fam.get) if fam else ("", "")
        out.append({
            "id": "G-%03d" % min(ids), "case_ids": [c["id"] for c in cs], "count": len(cs),
            "regions": sorted({c["region"] for c in cs}), "loss": sum(c["loss"] or 0 for c in cs),
            "first": cs[0]["incident_date"], "last": cs[-1]["incident_date"],
            "active": (today - max(dates)).days <= 14, "last7": last7, "prev7": prev7,
            "shared": shared, "watch": wl, "family_uz": top[0], "family_ru": top[1],
            "lures": sorted({c["label"] for c in cs if c["label"]}),
        })
    out.sort(key=lambda g: (-int(g["active"]), -g["loss"]))
    return out


def cluster_of(case_id):
    for g in clusters():
        if case_id in g["case_ids"]:
            return g
    return None


def linked_cases(case_id):
    """Shu ish bilan umumiy iz (IOC) ga ega boshqa ishlar va aynan qaysi izlar."""
    c = q("SELECT sample_id FROM cases WHERE id=?", (case_id,), one=True)
    if not c:
        return []
    mine = q("SELECT kind,value FROM iocs WHERE sample_id=?", (c["sample_id"],))
    res = {}
    for r in mine:
        if r["kind"] not in LINK_KINDS:
            continue
        for o in q("""SELECT c.id FROM iocs i JOIN cases c ON c.sample_id=i.sample_id JOIN samples s ON s.id=i.sample_id
                      WHERE i.kind=? AND i.value=? AND c.id!=? AND s.verdict!='clean'""", (r["kind"], r["value"], case_id)):
            res.setdefault(o["id"], []).append({"kind": r["kind"], "value": r["value"]})
    allc = {cc["id"]: cc for cc in case_rows()}
    out = []
    for cid, via in res.items():
        cc = allc.get(cid)
        if cc:
            out.append({"id": cid, "case_no": cc["case_no"], "region": cc["region"], "date": cc["incident_date"],
                        "loss": cc["loss"], "filename": cc["filename"], "via": via})
    out.sort(key=lambda o: o["date"])
    return out


def watch_hits(sample_id):
    return [dict(r) for r in q("""SELECT w.* FROM watchlist w JOIN iocs i ON i.kind=w.kind AND i.value=w.value
                                  WHERE i.sample_id=?""", (sample_id,))]


def graph(cluster_id=None):
    cs = case_rows()
    if cluster_id:
        g = next((g for g in clusters() if g["id"] == cluster_id), None)
        keep = set(g["case_ids"]) if g else set()
        cs = [c for c in cs if c["id"] in keep]
    nodes, edges, seen = [], [], set()
    cnt = {}
    sids = {c["sample_id"] for c in cs}
    ioc_rows = [dict(r) for r in q("SELECT * FROM iocs")] if sids else []
    for r in ioc_rows:
        if r["sample_id"] in sids:
            cnt[(r["kind"], r["value"])] = cnt.get((r["kind"], r["value"]), set()) | {r["sample_id"]}
    for c in cs:
        nodes.append({"id": "c%d" % c["id"], "type": "case", "label": c["case_no"], "region": c["region"],
                      "loss": c["loss"], "date": c["incident_date"], "case_id": c["id"]})
        sid = "s%d" % c["sample_id"]
        if sid not in seen:
            seen.add(sid)
            nodes.append({"id": sid, "type": "sample", "label": c["filename"], "verdict": c["verdict"], "case_id": c["id"]})
        edges.append({"from": "c%d" % c["id"], "to": sid})
    for r in ioc_rows:
        if r["sample_id"] not in sids or r["kind"] not in ("tg_token", "tg_chat", "ip", "domain", "cert", "card"):
            continue
        multi = len(cnt[(r["kind"], r["value"])]) > 1
        if r["kind"] == "cert" and not multi:
            continue
        nid = "i:%s:%s" % (r["kind"], r["value"])
        if nid not in seen:
            seen.add(nid)
            nodes.append({"id": nid, "type": r["kind"], "label": r["value"], "shared": multi})
        edges.append({"from": "s%d" % r["sample_id"], "to": nid})
    return {"nodes": nodes, "edges": edges}


def stats():
    cs = case_rows()
    today = dt.date.today()
    days = [(today - dt.timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    per_day = {d: 0 for d in days}
    reg = {r: {"cases": 0, "loss": 0} for r in REGIONS}
    for c in cs:
        if c["incident_date"] in per_day:
            per_day[c["incident_date"]] += 1
        if c["region"] in reg:
            reg[c["region"]]["cases"] += 1
            reg[c["region"]]["loss"] += c["loss"] or 0
    gs = clusters()
    return {"cases": len(cs), "loss": sum(c["loss"] or 0 for c in cs),
            "danger": sum(1 for c in cs if c["verdict"] == "danger"),
            "groups": len(gs), "active_groups": sum(1 for g in gs if g["active"]),
            "samples": q("SELECT COUNT(*) n FROM samples", one=True)["n"],
            "per_day": [{"d": d, "n": per_day[d]} for d in days], "regions": reg, "groups_top": gs[:5],
            "recent": cs[:6]}

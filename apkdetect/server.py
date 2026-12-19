"""APK-Detect veb-server (FastAPI)."""
import datetime as dt
import os
import re

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import analyzer, db, report

VERSION = "1.0"
HERE = os.path.dirname(__file__)
DEMO_DIR = os.path.join(os.path.dirname(HERE), "demo", "namunalar")
MAX_UPLOAD = 300 * 1024 * 1024

app = FastAPI(title="APK-Detect", version=VERSION, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")


@app.middleware("http")
async def sec_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                                               "script-src 'self'; font-src 'self' data:")
    return resp


def ip(req):
    return req.client.host if req.client else ""


def user(req, admin=False):
    u = db.session_user(req.cookies.get("apkdetect"))
    if not u:
        raise HTTPException(401, "login")
    if admin and u["role"] != "admin":
        raise HTTPException(403, "admin")
    return u


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"))


# ------------------------------------------------------------ auth
_fails = {}


@app.post("/api/login")
async def login(req: Request, resp: Response):
    body = await req.json()
    key = ip(req)
    n, t = _fails.get(key, (0, dt.datetime.min))
    if n >= 5 and (dt.datetime.now() - t).seconds < 300:
        raise HTTPException(429, "5 daqiqa kuting / Подождите 5 минут")
    u = db.check_login(str(body.get("username", "")), str(body.get("password", "")))
    if not u:
        _fails[key] = (n + 1, dt.datetime.now())
        db.audit(str(body.get("username", ""))[:40], "login_fail", "", key)
        raise HTTPException(401, "bad")
    _fails.pop(key, None)
    tok = db.new_session(u["id"])
    resp.set_cookie("apkdetect", tok, httponly=True, samesite="strict", max_age=36000)
    db.audit(u["username"], "login", "", key)
    return {"ok": True}


@app.post("/api/logout")
def logout(req: Request, resp: Response):
    db.drop_session(req.cookies.get("apkdetect"))
    resp.delete_cookie("apkdetect")
    return {"ok": True}


@app.get("/api/me")
def me(req: Request):
    u = user(req)
    return {"username": u["username"], "role": u["role"], "full_name": u["full_name"], "regions": db.REGIONS, "version": VERSION,
            "demo_available": os.path.isdir(DEMO_DIR)}


# ------------------------------------------------------------ ma'lumotlar
@app.get("/api/stats")
def stats(req: Request):
    user(req)
    return db.stats()


@app.get("/api/cases")
def cases(req: Request):
    user(req)
    gmap = {}
    for g in db.clusters():
        for cid in g["case_ids"]:
            gmap[cid] = g["id"]
    rows = db.case_rows()
    for r in rows:
        r["group"] = gmap.get(r["id"])
    return rows


def _process(data, filename, form, u, req):
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "too big")
    try:
        res = analyzer.analyze(data, filename)
    except ValueError as e:
        raise HTTPException(400, str(e))
    sid = db.save_sample(res, data)
    cid = db.add_case(form["case_no"], form["region"], form["date"], form["loss"], form.get("channel", ""),
                      form.get("note", ""), sid, u["username"])
    db.audit(u["username"], "upload", f"{form['case_no']} {filename} {res['file']['sha256'][:16]}", ip(req) if req else "")
    return cid


@app.post("/api/cases")
async def new_case(req: Request, file: UploadFile = File(...), case_no: str = Form(...), region: str = Form(...),
                   date: str = Form(...), loss: str = Form("0"), channel: str = Form(""), note: str = Form("")):
    u = user(req)
    if region not in db.REGIONS:
        raise HTTPException(400, "region")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise HTTPException(400, "date")
    data = await file.read(MAX_UPLOAD + 1)
    fname = os.path.basename(file.filename or "sample.apk")[:200]
    loss_n = int(re.sub(r"\D", "", loss) or 0)
    cid = _process(data, fname, {"case_no": case_no.strip()[:60], "region": region, "date": date, "loss": loss_n,
                                 "channel": channel[:60], "note": note[:2000]}, u, req)
    return {"id": cid}


@app.get("/api/cases/{cid}")
def case(cid: int, req: Request):
    u = user(req)
    c = db.q("SELECT * FROM cases WHERE id=?", (cid,), one=True)
    if not c:
        raise HTTPException(404)
    smp = db.sample(c["sample_id"])
    db.audit(u["username"], "view_case", str(c["case_no"]), ip(req))
    return {"case": dict(c), "sample": smp, "linked": db.linked_cases(cid), "group": db.cluster_of(cid),
            "watch": db.watch_hits(c["sample_id"])}


@app.get("/api/clusters")
def clusters(req: Request):
    user(req)
    return db.clusters()


@app.get("/api/graph")
def graph(req: Request, group: str = ""):
    user(req)
    return db.graph(group or None)


@app.get("/api/report/case/{cid}")
def case_report(cid: int, req: Request, lang: str = "uz"):
    u = user(req)
    L = "ru" if lang == "ru" else "uz"
    c = db.q("SELECT * FROM cases WHERE id=?", (cid,), one=True)
    if not c:
        raise HTTPException(404)
    pdf = report.case_pdf(dict(c), db.sample(c["sample_id"]), db.linked_cases(cid), db.cluster_of(cid),
                          db.watch_hits(c["sample_id"]), u["full_name"] or u["username"], L)
    db.audit(u["username"], "report_case", c["case_no"], ip(req))
    name = re.sub(r"[^A-Za-z0-9_-]", "_", c["case_no"]) + f"_xulosa_{L}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/report/group/{gid}")
def group_report(gid: str, req: Request, lang: str = "uz"):
    u = user(req)
    L = "ru" if lang == "ru" else "uz"
    g = next((g for g in db.clusters() if g["id"] == gid), None)
    if not g:
        raise HTTPException(404)
    allc = {c["id"]: c for c in db.case_rows()}
    pdf = report.group_pdf(g, [allc[i] for i in g["case_ids"]], u["full_name"] or u["username"], L)
    db.audit(u["username"], "report_group", gid, ip(req))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{gid}_{L}.pdf"'})


# ------------------------------------------------------------ kuzatuv ro'yxati
@app.get("/api/watchlist")
def watchlist(req: Request):
    user(req)
    rows = [dict(r) for r in db.q("SELECT * FROM watchlist ORDER BY id DESC")]
    for r in rows:
        r["hits"] = db.q("""SELECT COUNT(DISTINCT c.id) n FROM iocs i JOIN cases c ON c.sample_id=i.sample_id
                            WHERE i.kind=? AND i.value=?""", (r["kind"], r["value"]), one=True)["n"]
    return rows


@app.post("/api/watchlist")
async def watch_add(req: Request):
    u = user(req)
    b = await req.json()
    kind = str(b.get("kind", ""))
    if kind not in analyzer.LINK_KINDS:
        raise HTTPException(400, "kind")
    val, label = str(b.get("value", "")).strip()[:300], str(b.get("label", "")).strip()[:300]
    if not val:
        raise HTTPException(400, "value")
    db.x("INSERT INTO watchlist(kind,value,label,created_by,created) VALUES(?,?,?,?,?)", (kind, val, label, u["username"], db.now()))
    db.audit(u["username"], "watch_add", f"{kind}:{val}", ip(req))
    return {"ok": True}


@app.delete("/api/watchlist/{wid}")
def watch_del(wid: int, req: Request):
    u = user(req)
    db.x("DELETE FROM watchlist WHERE id=?", (wid,))
    db.audit(u["username"], "watch_del", str(wid), ip(req))
    return {"ok": True}


# ------------------------------------------------------------ admin
@app.get("/api/audit")
def audit_log(req: Request):
    user(req, admin=True)
    return [dict(r) for r in db.q("SELECT * FROM audit ORDER BY id DESC LIMIT 300")]


@app.get("/api/users")
def users(req: Request):
    user(req, admin=True)
    return [dict(r) for r in db.q("SELECT id,username,role,full_name,created FROM users")]


@app.post("/api/users")
async def add_user(req: Request):
    u = user(req, admin=True)
    b = await req.json()
    un, pw = str(b.get("username", "")).strip(), str(b.get("password", ""))
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", un) or len(pw) < 8:
        raise HTTPException(400, "Login 3-30 belgi, parol kamida 8 belgi / Логин 3-30 символов, пароль от 8 символов")
    if db.q("SELECT id FROM users WHERE username=?", (un,), one=True):
        raise HTTPException(400, "exists")
    db.create_user(un, pw, "admin" if b.get("role") == "admin" else "investigator", str(b.get("full_name", ""))[:80])
    db.audit(u["username"], "user_add", un, ip(req))
    return {"ok": True}


# ------------------------------------------------------------ demo
SEED = [  # (fayl, ish raqami, hudud, necha kun oldin, zarar, kanal)
    ("toy_taklifnoma.apk", "KJ-2026/0981", "Toshkent shahri", 26, 3_200_000, "Telegram, shaxsiy xabar"),
    ("sud_chaqiruvi.apk", "KJ-2026/1002", "Buxoro viloyati", 21, 4_500_000, "Telegram, shaxsiy xabar"),
    ("toy_taklifnoma.apk", "KJ-2026/1015", "Andijon viloyati", 18, 15_500_000, "Telegram, guruh"),
    ("sud_chaqiruvi.apk", "KJ-2026/1023", "Navoiy viloyati", 15, 12_000_000, "Telegram, shaxsiy xabar"),
    ("toy_video.mp4.apk", "KJ-2026/1040", "Farg'ona viloyati", 11, 9_900_000, "Telegram, guruh"),
    ("sud_qarori.pdf.apk", "KJ-2026/1047", "Qoraqalpog'iston Respublikasi", 9, 7_800_000, "Telegram, shaxsiy xabar"),
    ("payme_yangilash.apk", "KJ-2026/1059", "Toshkent viloyati", 6, 41_000_000, "SMS havola"),
    ("sud_qarori.pdf.apk", "KJ-2026/1064", "Samarqand viloyati", 4, 23_000_000, "Telegram, shaxsiy xabar"),
    ("kalkulyator.apk", "KJ-2026/1066", "Jizzax viloyati", 3, 0, "Tekshiruv uchun topshirilgan"),
    ("click_bonus.apk", "KJ-2026/1071", "Namangan viloyati", 2, 18_700_000, "Instagram reklama"),
    ("click_bonus.apk", "KJ-2026/1074", "Qashqadaryo viloyati", 1, 6_300_000, "Instagram reklama"),
]


@app.get("/api/demo/samples")
def demo_samples(req: Request):
    user(req)
    if not os.path.isdir(DEMO_DIR):
        return []
    return sorted(f for f in os.listdir(DEMO_DIR) if f.endswith(".apk"))


@app.get("/api/demo/sample/{name}")
def demo_sample(name: str, req: Request):
    user(req)
    p = os.path.join(DEMO_DIR, os.path.basename(name))
    if not p.endswith(".apk") or not os.path.exists(p):
        raise HTTPException(404)
    return FileResponse(p, filename=os.path.basename(p), media_type="application/octet-stream")


@app.post("/api/demo/load")
def demo_load(req: Request):
    u = user(req)
    if db.q("SELECT id FROM cases LIMIT 1", one=True):
        raise HTTPException(400, "Bazada allaqachon ishlar bor / В базе уже есть дела")
    today = dt.date.today()
    for fn, no, reg, ago, loss, ch in SEED:
        with open(os.path.join(DEMO_DIR, fn), "rb") as f:
            data = f.read()
        _process(data, fn, {"case_no": no, "region": reg, "date": (today - dt.timedelta(days=ago)).isoformat(),
                            "loss": loss, "channel": ch, "note": "Demo"}, u, req)
    db.x("INSERT INTO watchlist(kind,value,label,created_by,created) VALUES(?,?,?,?,?)",
         ("ip", "203.0.113.45", "UZCERT ogohlantirishi: zararli server (demo)", u["username"], db.now()))
    db.audit(u["username"], "demo_load", f"{len(SEED)} ish", ip(req))
    return {"ok": True, "count": len(SEED)}


@app.exception_handler(HTTPException)
async def http_err(_req, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

"""PDF xulosalar: ish bo'yicha ekspert xulosasi va guruh bo'yicha ma'lumotnoma."""
import datetime as dt
import io
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

FD = os.path.join(os.path.dirname(__file__), "fonts")
pdfmetrics.registerFont(TTFont("DV", os.path.join(FD, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", os.path.join(FD, "DejaVuSans-Bold.ttf")))

NAVY = colors.HexColor("#0b2545")
RED = colors.HexColor("#c81d25")
AMB = colors.HexColor("#b45309")
GRN = colors.HexColor("#15803d")
GREY = colors.HexColor("#e8edf3")

st = lambda name, **kw: ParagraphStyle(name, fontName=kw.pop("font", "DV"), fontSize=kw.pop("size", 9.5), leading=kw.pop("lead", 13), **kw)
S = {"h0": st("h0", font="DVB", size=15, lead=19, textColor=NAVY, alignment=TA_CENTER),
     "sub": st("sub", size=9, textColor=colors.HexColor("#475569"), alignment=TA_CENTER),
     "h": st("h", font="DVB", size=11.5, lead=15, textColor=NAVY, spaceBefore=9, spaceAfter=4),
     "p": st("p"), "b": st("b", font="DVB"), "small": st("small", size=8, lead=10, textColor=colors.HexColor("#475569")),
     "cell": st("cell", size=8.5, lead=11), "cellb": st("cellb", font="DVB", size=8.5, lead=11),
     "mono": st("mono", size=7.8, lead=10)}

T = {
    "uz": {"title": "EKSPERT XULOSASI", "sub": "Mobil ilova (APK) statik tahlili — APK-Detect tizimi",
           "case": "Ish raqami", "region": "Hudud", "date": "Hodisa sanasi", "loss": "Zarar", "an": "Tahlilchi",
           "gen": "Tuzilgan vaqti", "s1": "1. Xulosa", "verdict": "Baho", "score": "Xavf darajasi", "family": "Turi",
           "group": "Guruh", "s2": "2. Dalil fayl (o'zgartirilmaganini tasdiqlash uchun)", "fname": "Fayl nomi", "size": "Hajmi",
           "s3": "3. Ilova haqida", "pkg": "Paket", "label": "Nomi", "ver": "Versiya", "cert": "Sertifikat", "self": "o'z-o'zidan imzolangan",
           "s4": "4. Xavfli ruxsatlar", "perm": "Ruxsat", "mean": "Nima qiladi", "s5": "5. Aniqlangan xatti-harakatlar va niqob",
           "s6": "6. Jinoyat izlari (IOC)", "kind": "Turi", "val": "Qiymat", "src": "Qayerdan", "hid": "yashirilgan",
           "s7": "7. Bog'langan ishlar", "via": "Umumiy iz", "none": "Topilmadi",
           "s8": "8. Tavsiya etilgan tergov harakatlari", "watch": "KUZATUV RO'YXATIDA BOR",
           "foot": "Fayl ishga tushirilmagan: faqat statik tahlil o'tkazildi. Namuna karantinda shifrlangan holda saqlanadi.",
           "demo": "Diqqat: bu APK-Detect o'quv namunasi (zararsiz, bajariladigan kod yo'q).",
           "v": {"danger": "XAVFLI", "suspicious": "SHUBHALI", "clean": "XAVF ANIQLANMADI"},
           "gtitle": "JINOYAT GURUHI BO'YICHA MA'LUMOTNOMA", "gsub": "Umumiy izlar asosida bog'langan ishlar — APK-Detect tizimi",
           "gcases": "Ishlar soni", "gregions": "Hududlar", "gloss": "Umumiy zarar", "gper": "Davr", "gshared": "Ishlarni bog'lovchi izlar",
           "glist": "Guruhga kiruvchi ishlar", "gconc": "Xulosa",
           "gtext": "Turli hududlardagi {n} ta ish bir xil texnik izlarga ega. Bu ishlar bitta jinoyat guruhi tomonidan sodir etilgan bo'lishi ehtimoli yuqori. Ularni bitta ish yuritishga birlashtirish tavsiya etiladi.",
           "sum": "so'm", "page": "bet"},
    "ru": {"title": "ЗАКЛЮЧЕНИЕ СПЕЦИАЛИСТА", "sub": "Статический анализ мобильного приложения (APK) — система APK-Detect",
           "case": "Номер дела", "region": "Регион", "date": "Дата происшествия", "loss": "Ущерб", "an": "Аналитик",
           "gen": "Составлено", "s1": "1. Вывод", "verdict": "Оценка", "score": "Уровень опасности", "family": "Тип",
           "group": "Группа", "s2": "2. Файл-доказательство (контроль целостности)", "fname": "Имя файла", "size": "Размер",
           "s3": "3. О приложении", "pkg": "Пакет", "label": "Название", "ver": "Версия", "cert": "Сертификат", "self": "самоподписанный",
           "s4": "4. Опасные разрешения", "perm": "Разрешение", "mean": "Что делает", "s5": "5. Выявленное поведение и маскировка",
           "s6": "6. Следы преступления (IOC)", "kind": "Тип", "val": "Значение", "src": "Где найдено", "hid": "скрыто",
           "s7": "7. Связанные дела", "via": "Общий след", "none": "Не найдено",
           "s8": "8. Рекомендуемые следственные действия", "watch": "ЕСТЬ В СПИСКЕ НАБЛЮДЕНИЯ",
           "foot": "Файл не запускался: проведён только статический анализ. Образец хранится в карантине в зашифрованном виде.",
           "demo": "Внимание: это учебный образец APK-Detect (безвредный, исполняемого кода нет).",
           "v": {"danger": "ОПАСНО", "suspicious": "ПОДОЗРИТЕЛЬНО", "clean": "УГРОЗ НЕ ВЫЯВЛЕНО"},
           "gtitle": "СПРАВКА ПО ПРЕСТУПНОЙ ГРУППЕ", "gsub": "Дела, связанные по общим следам — система APK-Detect",
           "gcases": "Количество дел", "gregions": "Регионы", "gloss": "Общий ущерб", "gper": "Период", "gshared": "Следы, связывающие дела",
           "glist": "Дела в группе", "gconc": "Вывод",
           "gtext": "{n} дел(а) из разных регионов имеют одинаковые технические следы. С высокой вероятностью они совершены одной преступной группой. Рекомендуется объединить их в одно производство.",
           "sum": "сум", "page": "стр."},
}
KIND = {"uz": {"tg_token": "Telegram-bot tokeni", "tg_chat": "Telegram chat_id (qabul qiluvchi)", "url": "Havola", "domain": "Domen",
               "ip": "Server IP", "cert": "Imzo sertifikati", "card": "Bank kartasi", "phone": "Telefon", "email": "E-pochta",
               "package": "Paket nomi", "sha256": "Fayl xeshi"},
        "ru": {"tg_token": "Токен Telegram-бота", "tg_chat": "Telegram chat_id (получатель)", "url": "Ссылка", "domain": "Домен",
               "ip": "IP сервера", "cert": "Сертификат подписи", "card": "Банковская карта", "phone": "Телефон", "email": "E-mail",
               "package": "Имя пакета", "sha256": "Хеш файла"}}


def money(n, L):
    return f"{int(n or 0):,}".replace(",", " ") + " " + T[L]["sum"]


def P(t, s="p"):
    return Paragraph(escape(str(t)), S[s])


def _tbl(rows, widths, head=True):
    t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if head:
        style += [("BACKGROUND", (0, 0), (-1, 0), GREY)]
    t.setStyle(TableStyle(style))
    return t


def _kv(rows, L):
    return _tbl([[P(k, "cellb"), Paragraph(v if isinstance(v, str) and v.startswith("<") else escape(str(v)), S["cell"])] for k, v in rows],
                [45 * mm, 125 * mm], head=False)


def _doc(buf, L):
    def foot(c, d):
        c.saveState()
        c.setFont("DV", 7.5)
        c.setFillColor(colors.HexColor("#64748b"))
        c.drawString(18 * mm, 10 * mm, T[L]["foot"])
        c.drawRightString(192 * mm, 10 * mm, f"{d.page} {T[L]['page']}")
        c.restoreState()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                            title="APK-Detect", author="APK-Detect")
    return doc, foot


def case_pdf(case, smp, linked, group, watch, user, L="uz"):
    t = T[L]
    a = smp["analysis"]
    buf = io.BytesIO()
    doc, foot = _doc(buf, L)
    vcol = {"danger": RED, "suspicious": AMB, "clean": GRN}[a["verdict"]]
    E = [P(t["title"], "h0"), P(t["sub"], "sub"), Spacer(1, 6)]
    E.append(_kv([(t["case"], case["case_no"]), (t["region"], case["region"]), (t["date"], case["incident_date"]),
                  (t["loss"], money(case["loss"], L)), (t["an"], user), (t["gen"], dt.datetime.now().strftime("%Y-%m-%d %H:%M"))], L))
    if a.get("demo_sample"):
        E += [Spacer(1, 4), P(t["demo"], "small")]
    E.append(P(t["s1"], "h"))
    vt = Table([[Paragraph(f'<font color="white"><b>{t["v"][a["verdict"]]}</b> &nbsp; {a["score"]}/100</font>', st("vv", font="DVB", size=13, lead=17)),
                 Paragraph(f'<font color="white">{escape(a["family"][L])}</font>', st("vf", size=10, lead=13))]],
               colWidths=[60 * mm, 110 * mm])
    vt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), vcol), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    E.append(vt)
    if group:
        E += [Spacer(1, 4), P(f'{t["group"]}: {group["id"]} — {group["count"]} / {money(group["loss"], L)} / {", ".join(group["regions"])}', "b")]
    if watch:
        E += [Spacer(1, 3), Paragraph(f'<font color="#c81d25"><b>{t["watch"]}:</b></font> ' + escape("; ".join(w["label"] for w in watch)), S["p"])]

    E.append(P(t["s2"], "h"))
    f = a["file"]
    E.append(_kv([(t["fname"], f["name"]), (t["size"], f"{f['size']:,} B".replace(",", " ")), ("MD5", f["md5"]),
                  ("SHA-1", f["sha1"]), ("SHA-256", f["sha256"])], L))
    E.append(P(t["s3"], "h"))
    c = a.get("cert", {})
    cert_s = f'{c.get("subject", "—")}' + (f' ({t["self"]})' if c.get("self_signed") else "") + \
        (f'<br/><font size="7">SHA-256: {c.get("sha256", "")}</font>' if c.get("sha256") else "")
    E.append(_kv([(t["pkg"], a["package"]), (t["label"], a["label"] or "—"), (t["ver"], f'{a["version_name"]} ({a["version_code"]}), SDK {a["min_sdk"]}–{a["target_sdk"]}'),
                  (t["cert"], "<para>" + escape(c.get("subject", "—")) + (f' ({t["self"]})' if c.get("self_signed") else "") +
                   (f'<br/><font size="7">SHA-256: {c.get("sha256", "")}</font>' if c.get("sha256") else "") + "</para>")], L))
    del cert_s
    risky = [p for p in a["permissions"] if p["points"] > 0]
    if risky:
        E.append(P(t["s4"], "h"))
        E.append(_tbl([[P(t["perm"], "cellb"), P(t["mean"], "cellb")]] +
                      [[P(p["short"], "cell"), P(p[L], "cell")] for p in risky], [62 * mm, 108 * mm]))
    if a["behaviors"] or a["disguise"]:
        E.append(P(t["s5"], "h"))
        for b in a["behaviors"] + a["disguise"]:
            E.append(Paragraph("• " + escape(b[L]), S["p"]))
    E.append(P(t["s6"], "h"))
    iocs = [i for i in a["iocs"] if i["kind"] != "cert"]
    if iocs:
        E.append(_tbl([[P(t["kind"], "cellb"), P(t["val"], "cellb"), P(t["src"], "cellb")]] +
                      [[P(KIND[L].get(i["kind"], i["kind"]), "cell"), P(i["value"], "mono"),
                        P(i["src"] + (f' ({t["hid"]})' if i["hidden"] else ""), "cell")] for i in iocs],
                      [38 * mm, 92 * mm, 40 * mm]))
    else:
        E.append(P(t["none"]))
    E.append(P(t["s7"], "h"))
    if linked:
        E.append(_tbl([[P(t["case"], "cellb"), P(t["region"], "cellb"), P(t["date"], "cellb"), P(t["loss"], "cellb"), P(t["via"], "cellb")]] +
                      [[P(l["case_no"], "cell"), P(l["region"], "cell"), P(l["date"], "cell"), P(money(l["loss"], L), "cell"),
                        P(", ".join(sorted({KIND[L].get(v["kind"], v["kind"]) for v in l["via"]})), "cell")] for l in linked],
                      [30 * mm, 38 * mm, 24 * mm, 30 * mm, 48 * mm]))
    else:
        E.append(P(t["none"]))
    E.append(P(t["s8"], "h"))
    for i, r in enumerate(a["actions"], 1):
        E.append(P(f"{i}. {r[L]}"))
    doc.build(E, onFirstPage=foot, onLaterPages=foot)
    return buf.getvalue()


def group_pdf(g, cases, user, L="uz"):
    t = T[L]
    buf = io.BytesIO()
    doc, foot = _doc(buf, L)
    E = [P(t["gtitle"], "h0"), P(t["gsub"], "sub"), Spacer(1, 6)]
    E.append(_kv([(t["group"], g["id"]), (t["family"], g["family_" + L]), (t["gcases"], g["count"]),
                  (t["gregions"], ", ".join(g["regions"])), (t["gloss"], money(g["loss"], L)),
                  (t["gper"], f'{g["first"]} — {g["last"]}'), (t["an"], user),
                  (t["gen"], dt.datetime.now().strftime("%Y-%m-%d %H:%M"))], L))
    E.append(P(t["gconc"], "h"))
    E.append(P(t["gtext"].format(n=g["count"])))
    if g["watch"]:
        E += [Spacer(1, 3), Paragraph(f'<font color="#c81d25"><b>{t["watch"]}:</b></font> ' + escape("; ".join(w["label"] for w in g["watch"])), S["p"])]
    E.append(P(t["gshared"], "h"))
    E.append(_tbl([[P(t["kind"], "cellb"), P(t["val"], "cellb"), P(t["gcases"], "cellb")]] +
                  [[P(KIND[L].get(s["kind"], s["kind"]), "cell"), P(s["value"], "mono"), P(s["cases"], "cell")] for s in g["shared"]],
                  [42 * mm, 108 * mm, 20 * mm]))
    E.append(P(t["glist"], "h"))
    E.append(_tbl([[P(t["case"], "cellb"), P(t["region"], "cellb"), P(t["date"], "cellb"), P(t["loss"], "cellb"), P(t["fname"], "cellb")]] +
                  [[P(c["case_no"], "cell"), P(c["region"], "cell"), P(c["incident_date"], "cell"), P(money(c["loss"], L), "cell"),
                    P(c["filename"], "cell")] for c in cases], [28 * mm, 40 * mm, 24 * mm, 30 * mm, 48 * mm]))
    E.append(P(t["s8"][3:], "h"))
    kinds = {s["kind"] for s in g["shared"]}
    acts = []
    if "tg_chat" in kinds or "tg_token" in kinds:
        acts.append(("Telegram'ga bitta so'rov bilan barcha ishlar bo'yicha bot va chat egasini aniqlash", "Одним запросом в Telegram установить владельца бота и чата по всем делам"))
    if kinds & {"ip", "domain"}:
        acts.append(("Umumiy server bo'yicha hosting provayderga so'rov va serverni bloklash", "Запрос хостинг-провайдеру по общему серверу и его блокировка"))
    acts.append(("Ishlarni bitta ish yuritishga birlashtirish va hududiy bo'linmalar ishini muvofiqlashtirish", "Объединить дела в одно производство и скоординировать работу региональных подразделений"))
    acts.append(("Guruh ishlatgan niqob nomlari bo'yicha aholini ogohlantirish: " + ", ".join(g["lures"]), "Предупредить население о названиях-приманках этой группы: " + ", ".join(g["lures"])))
    for i, a in enumerate(acts, 1):
        E.append(P(f"{i}. {a[0] if L == 'uz' else a[1]}"))
    doc.build(E, onFirstPage=foot, onLaterPages=foot)
    return buf.getvalue()

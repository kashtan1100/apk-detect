<p align="center"><img src="docs/logo_horizontal.png" alt="APK-Detect" width="520"></p>

# APK-Detect — tergovchi yordamchisi / помощник следователя

Zararli APK fayllarni **ishga tushirmasdan** tahlil qiladi, jinoyat izlarini (Telegram-bot tokeni, chat_id, server, sertifikat) ajratib oladi, turli hududlardagi ishlarni **bitta jinoyat guruhiga bog'laydi** va tergov uchun PDF xulosa tayyorlaydi.

Анализирует вредоносные APK **без запуска**, извлекает следы преступника (токен Telegram-бота, chat_id, сервер, сертификат), **связывает дела из разных регионов в одну преступную группу** и готовит PDF-заключение для уголовного дела.

---

Пошаговая инструкция на русском: **INSTRUKCIYA.md**

## Ishga tushirish / Запуск

**Windows:** `start_windows.bat` faylini ikki marta bosing / дважды щёлкните `start_windows.bat`.
(Kerak / Нужно: Python 3.10+ — https://www.python.org/downloads/ , o'rnatishda «Add Python to PATH» belgilang.)

**Linux / macOS:** `./start.sh`

**Qo'lda / Вручную:**
```
pip install -r requirements.txt
python run.py
```
Brauzer o'zi ochiladi: http://127.0.0.1:8000
Birinchi ishga tushirishda admin paroli konsolda chiqadi va `data/BIRINCHI_KIRISH.txt` ga yoziladi.
Пароль администратора выводится в консоль при первом запуске и сохраняется в `data/BIRINCHI_KIRISH.txt`.
O'z parolingizni berish / Задать свой пароль: `APKDETECT_ADMIN_PASSWORD=... python run.py` (faqat birinchi ishga tushirishda / только при первом запуске).

**Docker:** `docker build -t apkdetect . && docker run -p 8000:8000 -v apkdetect-data:/app/data apkdetect`

## Demo (taqdimot uchun / для презентации)

1. Kiring → Bosh sahifa → **«Demo ma'lumotlarni yuklash»** (11 ta ish, 3 ta jinoyat guruhi).
2. **Yangi ish** → hudud «Xorazm», «o'quv namunasini tanlang» → `jarima_xabarnoma.apk` → **Tahlil qilish**.
3. Tizim darhol: XAVFLI 100/100 va «Bu ish 4 ta boshqa ish bilan bog'langan → G-002 guruhi».
Batafsil ssenariy: `DEMO_SSENARIY.md`.

## O'quv namunalari / Учебные образцы (`demo/namunalar/`)

Bu **zararsiz** fayllar: APK tuzilmasi haqiqiy (manifest, DEX, v1-imzo), lekin DEX ichida faqat matn satrlari bor —
**bajariladigan kod umuman yo'q**, telefonga o'rnatib bo'lmaydi. Tokenlar soxta, domenlar `.example`/`.test`,
IP-manzillar 203.0.113.x / 198.51.100.x (RFC 5737 — faqat hujjatlar uchun ajratilgan). Har bir faylda
`APKDETECT-DEMO-SAMPLE` belgisi bor, tizim ularni «O'quv namunasi» deb ko'rsatadi.

Это **безвредные** файлы: структура APK настоящая, но в DEX только текстовые строки — **никакого исполняемого кода**,
установить на телефон невозможно. Токены поддельные, домены зарезервированы, IP из диапазонов для документации.
Пересоздать: `python demo/make_samples.py`.

| Fayl | Guruh | Nima ko'rsatadi |
|---|---|---|
| sud_chaqiruvi.apk, sud_qarori.pdf.apk, jarima_xabarnoma.apk | G «Sud» | SMS-o'g'ri → Telegram-bot, belgisi yashirilgan, Google nomidan soxta sertifikat, `.pdf.apk` |
| toy_taklifnoma.apk, toy_video.mp4.apk | G «To'y» | Token **base64 da yashirilgan**, server 203.0.113.45, `.mp4.apk` |
| payme_yangilash.apk, click_bonus.apk | G «Bonus» | Bank-troyan: soxta oyna + accessibility, Payme/Click/Kapitalbank nishonda |
| rasm_2026.jpg.apk | G «Sud» | **Dropper**: ichida yashirin ikkinchi APK — tizim uni ochib, o'sha botni topadi |
| video_kuryer.apk | G «To'y» | **O'ralgan (Jiagu)**: server manzili faqat `.so` kutubxonada |
| yangi_ilova.apk | — | **Shifrlangan yuklama**: iz yo'q, tizim «dinamik tahlil kerak» deydi |
| messenjer_legit.apk | — | WhatsApp uslubi: kamera+mikrofon+SMS-kod+siqilgan til paketlari → **toza** (qattiq belgi yo'q) |
| video_aloqa.apk | — | Qonuniy uslub: kamera+mikrofon, lekin yashirinlik yo'q → **toza** (imkoniyat yolg'iz o'zi ayb emas) |
| ota_nazorati.apk | — | **RAT**: ekran uzatish, kamera, boshqaruv (accessibility), o'zini o'chirish, lokal server |
| kalkulyator.apk | — | Toza ilova — tizim xato signal bermasligini ko'rsatadi |

## Imkoniyatlar / Возможности

- **Statik tahlil** (fayl hech qachon ishga tushmaydi): ruxsatlar, komponentlar, yashirin belgi, SMS-ushlagich, avtostart, overlay, accessibility.
- **IOC**: Telegram-bot tokeni, chat_id, URL/domen/IP, karta raqamlari (8600/9860), telefon (+998), e-pochta, sertifikat; **base64 orqali yashirilganlarni ochadi**.
- **Masofadan boshqaruv/josuslik (RAT)**: ekran tasvirini uzatish (MediaProjection), accessibility orqali boshqaruv, kamera/mikrofon, bildirishnomalarni o'qish, lokal server, o'zini o'chirish.
- **Chuqur tahlil**: native kutubxonalar (.so), packer (Jiagu, DexHelper, Legu, Bangcle…), ichki APK/DEX (dropper), shifrlangan bloklar (entropiya), DexClassLoader.
- **Niqobni aniqlash**: `.jpg.apk`/`.pdf.apk`, «sud», «to'y», «Payme» kabi aldov nomlari, Google nomidan soxta sertifikat.
- **Ishlarni bog'lash**: umumiy izlar bo'yicha guruhlar (union-find), bog'lanishlar grafi, faol kampaniyalar bo'yicha **erta ogohlantirish**.
- **Kuzatuv ro'yxati**: boshqa operatsiyalardan olingan izlar — yangi faylda chiqsa darhol ogohlantiradi.
- **PDF**: ish bo'yicha ekspert xulosasi va guruh bo'yicha ma'lumotnoma (o'zbek / rus).
- **O'zbek / rus interfeysi**, telefonda ham ishlaydi.

## Yolg'on signalga qarshi / Против ложных срабатываний

Opasnost oculanadi harakat bo'yicha, imkoniyat bo'yicha emas. Kamera, mikrofon yoki ekran ruxsati o'zi xavf emas (messenjer ham ulardan foydalanadi). Imkoniyatlar faqat **yashirinlik yoki o'g'irlik belgisi** bilan birga (yashirin belgi, SMS ni botga/serverga uzatish, upaker, dropper, soxta sertifikat) xavfli deb baholanadi. Mashhur SDK, katta hajm va ko'p komponent faqat YUMSHOQ belgilarni (imzolar o'zi, o'z serveriga ma'lumot, siqilgan resurs) pasaytiradi. QATTIQ belgi — bot-token, yashirin belgi, dropper, soxta sertifikat, overlay — har qanday hajm va imzoda ham XAVF deb qoladi. Shuning uchun Google Play'dagi RAT ham ushlanadi, haqiqiy WhatsApp esa «toza». Natijada haqiqiy Telegram «toza», soxta «Sud chaqiruvi» esa «xavfli» deb topiladi.

## Xavfsizlik / Безопасность

- Fayllar **ishga tushirilmaydi**, faqat o'qiladi; ZIP-bomba va buzilgan fayllardan himoya (hajm cheklovlari, soxta shifrlash bayrog'i).
- Namunalar karantinda **shifrlangan** (Fernet/AES) holda saqlanadi.
- Parollar PBKDF2-SHA256 (200 000 iteratsiya); HttpOnly + SameSite cookie; parol tanlashdan himoya (5 urinish / 5 daqiqa).
- Rollar: administrator / tergovchi. Barcha harakatlar **audit jurnaliga** yoziladi (kim, qachon, qaysi ish, IP).
- Jabrlanuvchining shaxsiy ma'lumotlari (F.I.Sh., telefon) **saqlanmaydi** — faqat ish raqami, hudud, sana, zarar.
- CSP va boshqa xavfsizlik sarlavhalari; tashqi CDN yo'q — tizim **internetsiz** ishlaydi.

## Tuzilma / Структура

```
run.py                 ishga tushirish
apkdetect/analyzer.py      APK statik tahlili, IOC, xavf bahosi
apkdetect/axml.py          Android binary XML o'qish/yozish (o'zimiz yozganmiz)
apkdetect/dex.py           DEX satrlar jadvali
apkdetect/db.py            SQLite, guruhlash, graf, statistika, audit
apkdetect/report.py        PDF xulosalar
apkdetect/server.py        FastAPI API
apkdetect/static/          veb-interfeys (UZ/RU)
demo/make_samples.py   zararsiz o'quv namunalari generatori
tests/                 avtomatik testlar
```

Testlar / Тесты: `python tests/test_apkiz.py` (yoki `python -m pytest -q`).

Litsenziya: mualliflar jamoasi. Uchinchi tomon kutubxonalari: FastAPI, Uvicorn, ReportLab, cryptography (BSD/MIT/Apache), vis-network (MIT/Apache-2.0), DejaVu shriftlari (erkin litsenziya).

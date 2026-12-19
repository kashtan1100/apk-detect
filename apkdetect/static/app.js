/* APK-Detect — tergovchi yordamchisi. Frontend (UZ / RU). */
(() => {
'use strict';
const root = document.getElementById('root');
let LANG = (() => { try { return localStorage.getItem('apkiz_lang') || 'uz'; } catch (e) { return 'uz'; } })();
let ME = null, NET = null;

const I = {
uz: {
  sub: 'tergovchi yordamchisi', dash: 'Bosh sahifa', neu: 'Yangi ish', cases: 'Ishlar', groups: 'Guruhlar', graph: 'Bog\'lanishlar grafi',
  watch: 'Kuzatuv ro\'yxati', admin: 'Boshqaruv', logout: 'Chiqish', login: 'Kirish', user: 'Login', pass: 'Parol', badLogin: 'Login yoki parol noto\'g\'ri',
  loginSub: 'Zararli APK fayllarni tahlil qilish va jinoyat guruhlarini aniqlash tizimi',
  kCases: 'Ishlar', kLoss: 'Umumiy zarar', kGroups: 'Aniqlangan guruhlar', kActive: 'faol', kDanger: 'Xavfli namunalar',
  early: 'Erta ogohlantirish: faol kampaniyalar', earlySub: 'Bir xil izga ega ishlar avtomatik bitta guruhga birlashtiriladi',
  regions: 'Hududlar bo\'yicha', daily: 'So\'nggi 30 kun: yangi ishlar', recent: 'So\'nggi ishlar', noGroups: 'Hozircha guruh aniqlanmadi',
  emptyT: 'Baza bo\'sh', emptyP: 'Birinchi ishni qo\'shing yoki namoyish uchun demo-ma\'lumotlarni yuklang.', demoLoad: 'Demo ma\'lumotlarni yuklash',
  caseNo: 'Ish raqami', region: 'Hudud', date: 'Hodisa sanasi', loss: 'Zarar (so\'m)', channel: 'Fayl qanday kelgan', note: 'Izoh',
  file: 'APK fayl', drop: 'APK faylni shu yerga tashlang yoki bosing', dropSub: 'Fayl ishga tushirilmaydi — faqat o\'qiladi. Karantinda shifrlanib saqlanadi.',
  orDemo: 'yoki o\'quv namunasini tanlang', none: '— tanlanmagan —', analyze: 'Tahlil qilish', chosen: 'Tanlandi',
  st: ['Fayl qabul qilindi, xesh hisoblandi', 'AndroidManifest o\'qilmoqda', 'Ruxsatlar va komponentlar tekshirilmoqda', 'Kod satrlaridan izlar qidirilmoqda', 'Yashirilgan (base64) ma\'lumotlar ochilmoqda', 'Boshqa ishlar bilan solishtirilmoqda'],
  linkedT: 'DIQQAT! Bu ish {n} ta boshqa ish bilan bog\'langan', linkedP: '{g} guruhi: {c} ta ish, {r} ta hudud, umumiy zarar {l}. Hammasida bir xil iz: {via}.',
  seeGroup: 'Guruhni ochish', seeGraph: 'Grafda ko\'rish', watchHit: 'Kuzatuv ro\'yxatida bor:',
  score: 'xavf darajasi', v: {danger: 'XAVFLI', suspicious: 'SHUBHALI', clean: 'XAVF ANIQLANMADI'}, demoBadge: 'O\'quv namunasi (zararsiz)',
  pdfUz: 'Xulosa PDF (O\'zb)', pdfRu: 'Xulosa PDF (Rus)', behav: 'Nima qiladi', disg: 'Qanday aldaydi', perms: 'Ruxsatlar', iocs: 'Jinoyat izlari (IOC)',
  fileInfo: 'Fayl va imzo', comps: 'Komponentlar', actions: 'Tavsiya etilgan tergov harakatlari', linked: 'Bog\'langan ishlar', via: 'Umumiy iz',
  kind: 'Turi', val: 'Qiymat', src: 'Qayerdan', hidden: 'yashirilgan', copy: 'Nusxa', copied: 'Nusxalandi', addWatch: '+ Kuzatuvga',
  pkg: 'Paket', label: 'Nomi', ver: 'Versiya', cert: 'Sertifikat', self: 'o\'z-o\'zidan imzolangan', size: 'Hajmi', fname: 'Fayl nomi',
  hiddenIcon: 'Belgisi yashirilgan', packer: 'Himoyachi (packer)', nested: 'Ichki yuklama', limitT: 'Statik tahlil cheklangan', limitP: 'Fayl o\'ralgan yoki shifrlangan: asl kodning bir qismi faqat telefonda ochiladi. Xavf ruxsatlar bo\'yicha aniqlandi, to\'liq izlar uchun dinamik tahlil (qum qutisi) kerak.', yes: 'ha', no: 'yo\'q', receivers: 'SMS/hodisa qabul qiluvchilar', services: 'Xizmatlar', nothing: 'Topilmadi',
  gCases: 'ishlar', gRegions: 'hudud', gActive: 'FAOL', gWeek: 'shu hafta', gShared: 'Bog\'lovchi izlar', gList: 'Guruhdagi ishlar', gPdf: 'Guruh ma\'lumotnomasi PDF',
  gTitle: 'Jinoyat guruhi', gFirst: 'Birinchi holat', gLast: 'Oxirgi holat', lures: 'Niqob nomlari', all: 'Barcha guruhlar',
  legend: {case: 'Ish', bad: 'Zararli fayl', ok: 'Toza fayl', tg: 'Telegram bot/chat', srv: 'Server (IP/domen)', cert: 'Imzo sertifikati'},
  wKind: 'Iz turi', wVal: 'Qiymat', wLabel: 'Izoh (manba)', wAdd: 'Qo\'shish', wHits: 'Mos ishlar', del: 'O\'chirish',
  wInfo: 'Ro\'yxatdagi iz (masalan, boshqa operatsiyada topilgan bot yoki server) yangi faylda chiqsa, tizim darhol ogohlantiradi.',
  users: 'Foydalanuvchilar', addUser: 'Foydalanuvchi qo\'shish', fullName: 'F.I.Sh.', role: 'Roli', inv: 'Tergovchi', adm: 'Administrator',
  audit: 'Harakatlar jurnali (audit)', time: 'Vaqt', act: 'Harakat', det: 'Tafsilot', open: 'Ochish', sum: 'so\'m', ago: 'kun oldin', today: 'bugun',
  demoDl: 'O\'quv namunalarini yuklab olish', err: 'Xatolik', search: 'Qidirish…',
  k: {tg_token: 'Telegram-bot tokeni', tg_chat: 'Telegram chat_id', url: 'Havola', domain: 'Domen', ip: 'Server IP', cert: 'Sertifikat', card: 'Bank kartasi', phone: 'Telefon', email: 'E-pochta', package: 'Paket nomi', sha256: 'Fayl xeshi'}
},
ru: {
  sub: 'помощник следователя', dash: 'Главная', neu: 'Новое дело', cases: 'Дела', groups: 'Группы', graph: 'Граф связей',
  watch: 'Список наблюдения', admin: 'Управление', logout: 'Выход', login: 'Войти', user: 'Логин', pass: 'Пароль', badLogin: 'Неверный логин или пароль',
  loginSub: 'Система анализа вредоносных APK и выявления преступных групп',
  kCases: 'Дела', kLoss: 'Общий ущерб', kGroups: 'Выявлено групп', kActive: 'активных', kDanger: 'Опасных образцов',
  early: 'Раннее предупреждение: активные кампании', earlySub: 'Дела с одинаковыми следами автоматически объединяются в группу',
  regions: 'По регионам', daily: 'Последние 30 дней: новые дела', recent: 'Последние дела', noGroups: 'Группы пока не выявлены',
  emptyT: 'База пуста', emptyP: 'Добавьте первое дело или загрузите демо-данные для показа.', demoLoad: 'Загрузить демо-данные',
  caseNo: 'Номер дела', region: 'Регион', date: 'Дата происшествия', loss: 'Ущерб (сум)', channel: 'Как пришёл файл', note: 'Примечание',
  file: 'APK-файл', drop: 'Перетащите APK сюда или нажмите', dropSub: 'Файл не запускается — только читается. Хранится в карантине в зашифрованном виде.',
  orDemo: 'или выберите учебный образец', none: '— не выбран —', analyze: 'Анализировать', chosen: 'Выбран',
  st: ['Файл принят, посчитан хеш', 'Читается AndroidManifest', 'Проверяются разрешения и компоненты', 'Поиск следов в строках кода', 'Раскрытие скрытых (base64) данных', 'Сравнение с другими делами'],
  linkedT: 'ВНИМАНИЕ! Это дело связано ещё с {n} делами', linkedP: 'Группа {g}: {c} дел, {r} регионов, общий ущерб {l}. Везде одинаковый след: {via}.',
  seeGroup: 'Открыть группу', seeGraph: 'Показать на графе', watchHit: 'Есть в списке наблюдения:',
  score: 'уровень опасности', v: {danger: 'ОПАСНО', suspicious: 'ПОДОЗРИТЕЛЬНО', clean: 'УГРОЗ НЕ ВЫЯВЛЕНО'}, demoBadge: 'Учебный образец (безвредный)',
  pdfUz: 'Заключение PDF (узб)', pdfRu: 'Заключение PDF (рус)', behav: 'Что делает', disg: 'Как обманывает', perms: 'Разрешения', iocs: 'Следы преступления (IOC)',
  fileInfo: 'Файл и подпись', comps: 'Компоненты', actions: 'Рекомендуемые следственные действия', linked: 'Связанные дела', via: 'Общий след',
  kind: 'Тип', val: 'Значение', src: 'Где найдено', hidden: 'скрыто', copy: 'Копия', copied: 'Скопировано', addWatch: '+ В наблюдение',
  pkg: 'Пакет', label: 'Название', ver: 'Версия', cert: 'Сертификат', self: 'самоподписанный', size: 'Размер', fname: 'Имя файла',
  hiddenIcon: 'Иконка скрыта', packer: 'Упаковщик', nested: 'Вложенная начинка', limitT: 'Статический анализ ограничен', limitP: 'Файл упакован или зашифрован: часть кода раскрывается только на телефоне. Опасность определена по разрешениям, для полных следов нужен динамический анализ (песочница).', yes: 'да', no: 'нет', receivers: 'Приёмники СМС/событий', services: 'Службы', nothing: 'Не найдено',
  gCases: 'дел', gRegions: 'регионов', gActive: 'АКТИВНА', gWeek: 'за неделю', gShared: 'Связывающие следы', gList: 'Дела в группе', gPdf: 'Справка по группе PDF',
  gTitle: 'Преступная группа', gFirst: 'Первый случай', gLast: 'Последний случай', lures: 'Названия-приманки', all: 'Все группы',
  legend: {case: 'Дело', bad: 'Вредоносный файл', ok: 'Чистый файл', tg: 'Telegram бот/чат', srv: 'Сервер (IP/домен)', cert: 'Сертификат подписи'},
  wKind: 'Тип следа', wVal: 'Значение', wLabel: 'Пояснение (источник)', wAdd: 'Добавить', wHits: 'Совпадений', del: 'Удалить',
  wInfo: 'Если след из списка (например, бот или сервер из другой операции) появится в новом файле, система сразу предупредит.',
  users: 'Пользователи', addUser: 'Добавить пользователя', fullName: 'Ф.И.О.', role: 'Роль', inv: 'Следователь', adm: 'Администратор',
  audit: 'Журнал действий (аудит)', time: 'Время', act: 'Действие', det: 'Детали', open: 'Открыть', sum: 'сум', ago: 'дн. назад', today: 'сегодня',
  demoDl: 'Скачать учебные образцы', err: 'Ошибка', search: 'Поиск…',
  k: {tg_token: 'Токен Telegram-бота', tg_chat: 'Telegram chat_id', url: 'Ссылка', domain: 'Домен', ip: 'IP сервера', cert: 'Сертификат', card: 'Банковская карта', phone: 'Телефон', email: 'E-mail', package: 'Имя пакета', sha256: 'Хеш файла'}
}};
const REG_RU = {"Qoraqalpog'iston Respublikasi": 'Республика Каракалпакстан', 'Andijon viloyati': 'Андижанская обл.', 'Buxoro viloyati': 'Бухарская обл.',
  "Farg'ona viloyati": 'Ферганская обл.', 'Jizzax viloyati': 'Джизакская обл.', 'Xorazm viloyati': 'Хорезмская обл.', 'Namangan viloyati': 'Наманганская обл.',
  'Navoiy viloyati': 'Навоийская обл.', 'Qashqadaryo viloyati': 'Кашкадарьинская обл.', 'Samarqand viloyati': 'Самаркандская обл.',
  'Sirdaryo viloyati': 'Сырдарьинская обл.', 'Surxondaryo viloyati': 'Сурхандарьинская обл.', 'Toshkent viloyati': 'Ташкентская обл.', 'Toshkent shahri': 'г. Ташкент'};
const TILES = [["Qoraqalpog'iston Respublikasi", 0, 0, 'QQR', 'ККП'], ['Xorazm viloyati', 0, 1, 'XOR', 'ХОР'],
  ['Navoiy viloyati', 1, 0, 'NAV', 'НАВ'], ['Buxoro viloyati', 1, 1, 'BUX', 'БУХ'], ['Jizzax viloyati', 2, 0, 'JIZ', 'ДЖИ'],
  ['Samarqand viloyati', 2, 1, 'SAM', 'САМ'], ['Qashqadaryo viloyati', 2, 2, 'QASH', 'КАШ'], ['Sirdaryo viloyati', 3, 0, 'SIR', 'СЫР'],
  ['Surxondaryo viloyati', 3, 2, 'SUR', 'СУР'], ['Toshkent viloyati', 4, 0, 'TOSH.V', 'ТАШ.О'], ['Toshkent shahri', 4, 1, 'TOSH', 'ТАШ'],
  ['Namangan viloyati', 5, 0, 'NAM', 'НАМ'], ["Farg'ona viloyati", 5, 1, 'FAR', 'ФЕР'], ['Andijon viloyati', 6, 1, 'AND', 'АНД']];

const t = k => (I[LANG][k] !== undefined ? I[LANG][k] : k);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const reg = r => (LANG === 'ru' ? (REG_RU[r] || r) : r);
const money = n => (Number(n) || 0).toLocaleString('ru-RU').replace(/\u00a0/g, ' ') + ' ' + t('sum');
const kname = k => (I[LANG].k[k] || k);
const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
const daysAgo = s => { const a = new Date(s + 'T00:00:00'), b = new Date(today() + 'T00:00:00'); return Math.round((b - a) / 864e5); };
const fmtFamily = o => (o ? (LANG === 'ru' ? o.family_ru : o.family_uz) : '');

const ICON = {
  logo: '<svg viewBox="0 0 32 32"><path d="M16 2l12 5v8c0 8-5 13-12 15C9 28 4 23 4 15V7z" fill="#fff"/><circle cx="15" cy="15" r="5" fill="none" stroke="#0b2545" stroke-width="2.6"/><path d="M19 19l5 5" stroke="#0b2545" stroke-width="2.6" stroke-linecap="round"/></svg>',
  dash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>',
  neu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>',
  cases: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 4h16v16H4z"/><path d="M8 9h8M8 13h8M8 17h5"/></svg>',
  groups: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M2 20c0-3 3-5 6-5s6 2 6 5M14 20c0-2 1.5-4 4-4s4 1.5 4 4"/></svg>',
  graph: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="5" cy="12" r="2.5"/><circle cx="19" cy="5" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M7 11l10-5M7 13l10 5"/></svg>',
  watch: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  admin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg>',
  warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/></svg>',
  pdf: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 14h6M9 18h6"/></svg>',
  up: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 16V4M6 10l6-6 6 6M4 20h16"/></svg>'
};

async function api(path, opt = {}) {
  const r = await fetch(path, Object.assign({credentials: 'same-origin'}, opt));
  if (r.status === 401 && !path.endsWith('/login')) { ME = null; renderLogin(); throw new Error('401'); }
  const ct = r.headers.get('content-type') || '';
  const body = ct.includes('json') ? await r.json() : await r.text();
  if (!r.ok) throw new Error((body && body.error) || r.status);
  return body;
}
const postJSON = (p, b) => api(p, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(b || {})});
const setLang = l => { LANG = l; try { localStorage.setItem('apkiz_lang', l); } catch (e) {} document.documentElement.lang = l; route(); };

/* ---------------------------------------------------------- login */
function renderLogin() {
  root.innerHTML = `<div class="login"><div class="box">
    <div class="brand">${ICON.logo.replace('fill="#fff"', 'fill="#0b2545"').replace(/stroke="#0b2545"/g, 'stroke="#fff"')}<div>APK-Detect<small style="color:#5b6b80">${t('sub')}</small></div></div>
    <p class="muted small">${t('loginSub')}</p>
    <form id="lf"><input id="lu" placeholder="${t('user')}" autocomplete="username" required>
    <input id="lp" type="password" placeholder="${t('pass')}" autocomplete="current-password" required>
    <div class="err" id="le"></div><button class="btn">${t('login')}</button></form>
    <div class="lang" style="margin-top:14px;border-color:#c6d1de"><button data-l="uz" class="${LANG === 'uz' ? 'on' : ''}" style="color:#0b2545">O'zb</button><button data-l="ru" class="${LANG === 'ru' ? 'on' : ''}" style="color:#0b2545">Рус</button></div>
  </div></div>`;
  root.querySelectorAll('.lang button').forEach(b => b.addEventListener('click', () => { LANG = b.dataset.l; try { localStorage.setItem('apkiz_lang', LANG); } catch (e) {} renderLogin(); }));
  root.querySelector('.lang button.on').style.cssText = 'background:#0b2545;color:#fff';
  document.getElementById('lf').addEventListener('submit', async e => {
    e.preventDefault();
    try {
      await postJSON('/api/login', {username: document.getElementById('lu').value.trim(), password: document.getElementById('lp').value});
      ME = await api('/api/me'); route();
    } catch (err) { document.getElementById('le').textContent = /daqiqa/.test(err.message) ? err.message : t('badLogin'); }
  });
}

/* ---------------------------------------------------------- shell */
function shell(active, html) {
  const nav = [['dash', '#/'], ['neu', '#/new'], ['cases', '#/cases'], ['groups', '#/groups'], ['graph', '#/graph'], ['watch', '#/watch']];
  if (ME.role === 'admin') nav.push(['admin', '#/admin']);
  root.innerHTML = `<div class="app"><aside class="side">
    <div class="brand">${ICON.logo}<div>APK-Detect<small>${t('sub')}</small></div></div>
    <nav class="nav">${nav.map(([k, h]) => `<a href="${h}" class="${k === active ? 'on' : ''}">${ICON[k]}<span>${t(k)}</span></a>`).join('')}</nav>
    <div class="foot"><div class="lang"><button data-l="uz" class="${LANG === 'uz' ? 'on' : ''}">O'zb</button><button data-l="ru" class="${LANG === 'ru' ? 'on' : ''}">Рус</button></div>
    <div>${esc(ME.full_name || ME.username)} · <a href="#" id="out" style="color:#fff">${t('logout')}</a></div></div>
  </aside><main class="main">${html}</main></div>`;
  root.querySelectorAll('.side .lang button').forEach(b => b.addEventListener('click', () => setLang(b.dataset.l)));
  document.getElementById('out').addEventListener('click', async e => { e.preventDefault(); await postJSON('/api/logout'); ME = null; renderLogin(); });
}

const verdictTag = v => `<span class="tag ${esc(v)}">${esc(I[LANG].v[v] || v)}</span>`;

/* ---------------------------------------------------------- dashboard */
async function pageDash() {
  const s = await api('/api/stats');
  if (!s.cases) {
    shell('dash', `<div class="card empty">${ICON.cases}<h1>${t('emptyT')}</h1><p class="muted">${t('emptyP')}</p>
      <div class="flex" style="justify-content:center"><a class="btn" href="#/new">${t('neu')}</a>${ME.demo_available ? `<button class="btn red" id="demo">${t('demoLoad')}</button>` : ''}</div></div>`);
    const d = document.getElementById('demo');
    if (d) d.addEventListener('click', async () => { d.disabled = true; try { await postJSON('/api/demo/load'); route(); } catch (e) { alert(e.message); d.disabled = false; } });
    return;
  }
  const max = Math.max(1, ...s.per_day.map(x => x.n));
  const rmax = Math.max(1, ...Object.values(s.regions).map(r => r.loss));
  const tiles = TILES.map(([r, c, row, uz, ru]) => {
    const v = s.regions[r] || {cases: 0, loss: 0}; const a = v.loss / rmax;
    const bg = v.cases ? `rgba(200,29,37,${0.15 + a * 0.75})` : '#e9eef4'; const fg = a > 0.5 ? '#fff' : '#0f172a';
    return `<div class="tile" style="grid-column:${c + 1};grid-row:${row + 1};background:${bg};color:${fg}" title="${esc(reg(r))}: ${money(v.loss)}"><span>${esc(LANG === 'ru' ? ru : uz)}</span><b>${v.cases || ''}</b></div>`;
  }).join('');
  const camps = s.groups_top.length ? s.groups_top.map(campCard).join('') : `<p class="muted">${t('noGroups')}</p>`;
  shell('dash', `<div class="top"><h1>${t('dash')}</h1><a class="btn red" href="#/new">${ICON.neu} ${t('neu')}</a></div>
    <div class="grid g4" style="margin-bottom:18px">
      <div class="kpi"><span>${t('kCases')}</span><b>${s.cases}</b></div>
      <div class="kpi"><span>${t('kLoss')}</span><b>${money(s.loss)}</b></div>
      <div class="kpi red"><span>${t('kGroups')}</span><b>${s.groups} <small style="font-size:14px;color:#5b6b80">· ${s.active_groups} ${t('kActive')}</small></b></div>
      <div class="kpi"><span>${t('kDanger')}</span><b>${s.danger}</b></div></div>
    <div class="grid g32"><div class="card"><h2>${t('early')}</h2><p class="muted small" style="margin-top:-6px">${t('earlySub')}</p><div class="grid" style="gap:10px">${camps}</div></div>
      <div><div class="card"><h2>${t('regions')}</h2><div class="tiles">${tiles}</div></div>
      <div class="card"><h2>${t('daily')}</h2><div class="bars">${s.per_day.map(x => `<div class="${x.n ? '' : 'z'}" style="height:${x.n / max * 100}%" title="${x.d}: ${x.n}"></div>`).join('')}</div></div></div></div>
    <div class="card"><h2>${t('recent')}</h2>${caseTable(s.recent)}</div>`);
  bindCamps(); bindRows();
}

function campCard(g) {
  const tr = g.last7 > g.prev7 ? `<span class="trend up">▲ ${g.last7} ${t('gWeek')}</span>` : g.last7 ? `<span class="trend">${g.last7} ${t('gWeek')}</span>` : '';
  const key = g.shared.find(x => x.kind === 'tg_chat' || x.kind === 'tg_token' || x.kind === 'ip' || x.kind === 'domain');
  return `<div class="camp" data-g="${esc(g.id)}"><div class="row1"><b>${esc(g.id)}</b>${g.active ? `<span class="tag live">${t('gActive')}</span>` : ''}${g.watch.length ? `<span class="tag hid">${t('watch')}</span>` : ''}<span class="muted small">${esc(LANG === 'ru' ? g.family_ru : g.family_uz)}</span><span class="right">${tr}</span></div>
    <div class="row1"><b class="m">${money(g.loss)}</b><span class="muted">· ${g.count} ${t('gCases')} · ${g.regions.length} ${t('gRegions')}</span></div>
    <div class="small muted">${t('lures')}: ${esc(g.lures.join(', '))}${key ? ` · ${esc(kname(key.kind))}: <span class="mono">${esc(key.value.slice(0, 28))}</span>` : ''}</div></div>`;
}
const bindCamps = () => root.querySelectorAll('.camp').forEach(el => el.addEventListener('click', () => { location.hash = '#/group/' + el.dataset.g; }));

function caseTable(rows, withGroup) {
  return `<table class="stack"><thead><tr><th>${t('caseNo')}</th><th>${t('region')}</th><th>${t('date')}</th><th>${t('loss')}</th><th>${t('fname')}</th><th></th>${withGroup ? `<th>${t('groups')}</th>` : ''}</tr></thead><tbody>
    ${rows.map(c => `<tr class="click" data-c="${c.id}"><td><b>${esc(c.case_no)}</b></td><td>${esc(reg(c.region))}</td><td>${esc(c.incident_date)}</td><td>${money(c.loss)}</td><td class="mono">${esc(c.filename)}</td><td>${verdictTag(c.verdict)}</td>${withGroup ? `<td>${c.group ? `<span class="tag grp">${esc(c.group)}</span>` : ''}</td>` : ''}</tr>`).join('')}</tbody></table>`;
}
const bindRows = () => root.querySelectorAll('tr[data-c]').forEach(el => el.addEventListener('click', () => { location.hash = '#/case/' + el.dataset.c; }));

/* ---------------------------------------------------------- cases list */
async function pageCases() {
  const rows = await api('/api/cases');
  shell('cases', `<div class="top"><h1>${t('cases')}</h1><input id="q" placeholder="${t('search')}" style="max-width:280px"><a class="btn red" href="#/new">${ICON.neu} ${t('neu')}</a></div><div class="card" id="tb">${caseTable(rows, true)}</div>`);
  bindRows();
  document.getElementById('q').addEventListener('input', e => {
    const v = e.target.value.toLowerCase();
    const f = rows.filter(c => [c.case_no, c.region, reg(c.region), c.filename, c.package, c.group].join(' ').toLowerCase().includes(v));
    document.getElementById('tb').innerHTML = caseTable(f, true); bindRows();
  });
}

/* ---------------------------------------------------------- new case */
async function pageNew() {
  const demos = ME.demo_available ? await api('/api/demo/samples') : [];
  const n = Math.floor(1000 + Math.random() * 8999);
  shell('neu', `<div class="top"><h1>${t('neu')}</h1></div><form class="card" id="nf"><div class="form">
    <label>${t('caseNo')}<input name="case_no" required value="KJ-2026/${n}"></label>
    <label>${t('region')}<select name="region" required>${ME.regions.map(r => `<option value="${esc(r)}">${esc(reg(r))}</option>`).join('')}</select></label>
    <label>${t('date')}<input type="date" name="date" required value="${today()}"></label>
    <label>${t('loss')}<input name="loss" inputmode="numeric" placeholder="0"></label>
    <label>${t('channel')}<input name="channel" placeholder="Telegram"></label>
    <label>${t('note')}<input name="note"></label>
    <div class="full"><div class="drop" id="drop" tabindex="0">${ICON.up.replace('<svg', '<svg style="width:36px;height:36px;color:#13315c"')}<b>${t('drop')}</b><span class="muted small">${t('dropSub')}</span><div id="fn" class="mono" style="margin-top:8px"></div></div>
      <input type="file" id="fi" accept=".apk,application/vnd.android.package-archive,*/*" hidden></div>
    ${demos.length ? `<label class="full">${t('orDemo')}<select id="ds"><option value="">${t('none')}</option>${demos.map(d => `<option>${esc(d)}</option>`).join('')}</select></label>` : ''}
    <div class="full flex"><button class="btn red" id="go">${t('analyze')}</button><span class="err" id="ne"></span></div></div>
    <ul class="steps" id="steps"></ul></form>`);
  const fi = document.getElementById('fi'), drop = document.getElementById('drop'), fnEl = document.getElementById('fn');
  let file = null;
  const pick = f => { file = f; fnEl.textContent = f ? `${t('chosen')}: ${f.name} (${(f.size / 1024).toFixed(1)} KB)` : ''; };
  drop.addEventListener('click', () => fi.click());
  drop.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fi.click(); } });
  fi.addEventListener('change', () => pick(fi.files[0]));
  ['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
  ['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('over'); }));
  drop.addEventListener('drop', e => { if (e.dataTransfer.files[0]) pick(e.dataTransfer.files[0]); });
  const ds = document.getElementById('ds');
  if (ds) ds.addEventListener('change', async () => {
    if (!ds.value) return pick(null);
    const b = await (await fetch('/api/demo/sample/' + encodeURIComponent(ds.value))).blob();
    pick(new File([b], ds.value));
  });
  document.getElementById('nf').addEventListener('submit', async e => {
    e.preventDefault();
    const err = document.getElementById('ne'); err.textContent = '';
    if (!file) { err.textContent = t('drop'); return; }
    const fd = new FormData(e.target); fd.append('file', file, file.name);
    const go = document.getElementById('go'); go.disabled = true;
    const ul = document.getElementById('steps'); const st = I[LANG].st;
    ul.innerHTML = st.map(s => `<li>${esc(s)}</li>`).join('');
    const lis = [...ul.children];
    const anim = (async () => { for (let i = 0; i < lis.length; i++) { lis[i].className = 'run'; await new Promise(r => setTimeout(r, 380)); lis[i].className = 'done'; } })();
    try {
      const [res] = await Promise.all([api('/api/cases', {method: 'POST', body: fd}), anim]);
      location.hash = '#/case/' + res.id;
    } catch (ex) { err.textContent = t('err') + ': ' + ex.message; go.disabled = false; }
  });
}

/* ---------------------------------------------------------- case page */
async function pageCase(id) {
  const d = await api('/api/cases/' + id);
  const c = d.case, a = d.sample.analysis, g = d.group;
  const col = {danger: 'var(--red)', suspicious: 'var(--amb)', clean: 'var(--grn)'}[a.verdict];
  let alertHtml = '';
  if (d.linked.length) {
    const via = [...new Set(d.linked.flatMap(l => l.via.map(v => kname(v.kind))))].join(', ');
    alertHtml = `<div class="alert red">${ICON.warn}<div><h2>${t('linkedT').replace('{n}', d.linked.length)}</h2>
      <p>${t('linkedP').replace('{g}', g ? g.id : '').replace('{c}', g ? g.count : d.linked.length + 1).replace('{r}', g ? g.regions.length : '').replace('{l}', money(g ? g.loss : 0)).replace('{via}', esc(via))}</p>
      <div class="flex">${g ? `<a class="btn sm" href="#/group/${esc(g.id)}">${t('seeGroup')}</a><a class="btn sm" href="#/graph/${esc(g.id)}">${t('seeGraph')}</a>` : ''}</div></div></div>`;
  }
  if (a.verdict !== 'clean' && (a.packer || (a.encrypted_blobs || []).length)) alertHtml += `<div class="alert amb">${ICON.warn}<div><b>${t('limitT')}.</b> ${t('limitP')}</div></div>`;
  if (d.watch.length) alertHtml += `<div class="alert amb">${ICON.watch}<div><b>${t('watchHit')}</b> ${d.watch.map(w => `${esc(kname(w.kind))} <span class="mono">${esc(w.value)}</span> — ${esc(w.label)}`).join('; ')}</div></div>`;
  const perms = a.permissions.length ? `<table class="stack"><thead><tr><th>${t('perms')}</th><th>${t('behav')}</th></tr></thead><tbody>${a.permissions.map(p => `<tr><td class="mono"><span class="sev ${p.level === 'high' ? 'high' : ''}" style="${p.level === 'low' ? 'background:#cbd5e1' : ''}"></span>${esc(p.short)}</td><td>${esc(p[LANG] || '')}</td></tr>`).join('')}</tbody></table>` : `<p class="muted">${t('nothing')}</p>`;
  const iocs = a.iocs.filter(i => i.kind !== 'cert');
  const iocT = iocs.length ? `<table class="stack"><thead><tr><th>${t('kind')}</th><th>${t('val')}</th><th>${t('src')}</th><th></th></tr></thead><tbody>${iocs.map(i => `<tr><td><b>${esc(kname(i.kind))}</b></td><td class="mono">${esc(i.value)}</td><td class="small">${esc(i.src)} ${i.hidden ? `<span class="tag hid">${t('hidden')}</span>` : ''}</td><td style="white-space:nowrap"><button class="copy" data-copy="${esc(i.value)}">${t('copy')}</button> ${['tg_token', 'tg_chat', 'ip', 'domain', 'card', 'phone', 'email'].includes(i.kind) ? `<button class="copy" data-watch="${esc(i.kind)}|${esc(i.value)}">${t('addWatch')}</button>` : ''}</td></tr>`).join('')}</tbody></table>` : `<p class="muted">${t('nothing')}</p>`;
  const bl = (arr) => arr.length ? `<ul class="list">${arr.map(b => `<li><span class="sev ${b.sev || 'high'}"></span>${esc(b[LANG])}</li>`).join('')}</ul>` : `<p class="muted">${t('nothing')}</p>`;
  const cert = a.cert || {};
  const linkedT = d.linked.length ? `<table class="stack"><thead><tr><th>${t('caseNo')}</th><th>${t('region')}</th><th>${t('date')}</th><th>${t('loss')}</th><th>${t('via')}</th></tr></thead><tbody>${d.linked.map(l => `<tr class="click" data-c="${l.id}"><td><b>${esc(l.case_no)}</b></td><td>${esc(reg(l.region))}</td><td>${esc(l.date)}</td><td>${money(l.loss)}</td><td class="small">${esc([...new Set(l.via.map(v => kname(v.kind)))].join(', '))}</td></tr>`).join('')}</tbody></table>` : `<p class="muted">${t('nothing')}</p>`;
  shell('cases', `<div class="top"><div><h1>${esc(c.case_no)}</h1><div class="muted">${esc(reg(c.region))} · ${esc(c.incident_date)} · ${money(c.loss)}${c.channel ? ' · ' + esc(c.channel) : ''}</div></div>
      <div class="flex"><a class="btn" href="/api/report/case/${c.id}?lang=uz">${ICON.pdf} ${t('pdfUz')}</a><a class="btn ghost" href="/api/report/case/${c.id}?lang=ru">${ICON.pdf} ${t('pdfRu')}</a></div></div>
    ${alertHtml}
    <div class="card"><div class="verdict"><div class="ring" style="--p:${a.score};--c:${col}"><i>${a.score}</i></div>
      <div><div class="muted small">${t('score')}</div><h2 style="color:${col}">${esc(I[LANG].v[a.verdict])}</h2><div style="font-size:17px;font-weight:600">${esc(a.family[LANG])}</div>
      <div class="flex" style="margin-top:6px"><span class="mono">${esc(a.file.name)}</span>${a.demo_sample ? `<span class="tag demo">${t('demoBadge')}</span>` : ''}${g ? `<a class="tag grp" href="#/group/${esc(g.id)}">${esc(g.id)}</a>` : ''}</div></div></div></div>
    <div class="grid g2"><div class="card"><h2>${t('behav')}</h2>${bl(a.behaviors)}</div><div class="card"><h2>${t('disg')}</h2>${bl(a.disguise)}</div></div>
    <div class="card"><h2>${t('iocs')}</h2>${iocT}</div>
    <div class="card"><h2>${t('linked')}</h2>${linkedT}</div>
    <div class="card"><h2>${t('actions')}</h2><ol class="list">${a.actions.map(x => `<li>${esc(x[LANG])}</li>`).join('')}</ol></div>
    <div class="grid g2"><div class="card"><h2>${t('perms')}</h2>${perms}</div>
      <div class="card"><h2>${t('fileInfo')}</h2><table><tbody>
        <tr><th>${t('pkg')}</th><td class="mono">${esc(a.package)}</td></tr><tr><th>${t('label')}</th><td>${esc(a.label || '—')}</td></tr>
        <tr><th>${t('ver')}</th><td>${esc(a.version_name)} (${esc(a.version_code)}) · SDK ${esc(a.min_sdk)}–${esc(a.target_sdk)}</td></tr>
        <tr><th>${t('size')}</th><td>${a.file.size.toLocaleString('ru-RU')} B</td></tr>
        <tr><th>SHA-256</th><td class="mono">${esc(a.file.sha256)} <button class="copy" data-copy="${esc(a.file.sha256)}">${t('copy')}</button></td></tr>
        <tr><th>MD5</th><td class="mono">${esc(a.file.md5)}</td></tr>
        <tr><th>${t('cert')}</th><td><span class="mono">${esc(cert.subject || '—')}</span>${cert.self_signed ? ` <span class="tag suspicious">${t('self')}</span>` : ''}<div class="mono small muted">${esc(cert.sha256 || '')}</div><div class="small muted">${esc((cert.schemes || []).join(', '))} ${esc(cert.not_before || '')}</div></td></tr>
        <tr><th>${t('hiddenIcon')}</th><td>${a.components.launcher ? t('no') : `<b style="color:var(--red)">${t('yes')}</b>`}</td></tr>
        ${a.packer ? `<tr><th>${t('packer')}</th><td><b style="color:var(--red)">${esc(a.packer)}</b></td></tr>` : ''}
        ${(a.nested || []).map(n => `<tr><th>${t('nested')}</th><td class="small"><span class="mono">${esc(n.path)}</span>${n.type === 'apk' ? ` → <b>${esc(n.package)}</b> ${verdictTag(n.verdict)} ${n.score}/100<div class="muted">${esc(n.family[LANG])}</div>` : ' (DEX)'}</td></tr>`).join('')}
        ${(a.encrypted_blobs || []).map(b => `<tr><th>${t('nested')}</th><td class="small"><span class="mono">${esc(b.path)}</span> · ${Math.round(b.size / 1024)} KB · <b>${LANG === 'ru' ? 'зашифровано' : 'shifrlangan'}</b></td></tr>`).join('')}
        <tr><th>${t('receivers')}</th><td class="mono small">${a.components.receivers.map(r => esc(r.name.split('.').pop()) + ' ← ' + esc(r.actions.map(x => x.split('.').pop()).join(', '))).join('<br>') || '—'}</td></tr>
        <tr><th>${t('services')}</th><td class="mono small">${a.components.services.map(s => esc(s.name.split('.').pop()) + (s.permission ? ' [' + esc(s.permission.split('.').pop()) + ']' : '')).join('<br>') || '—'}</td></tr>
      </tbody></table></div></div>`);
  bindRows(); bindCopy();
}

function bindCopy() {
  root.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', e => {
    e.stopPropagation();
    const v = b.dataset.copy;
    const done = () => { b.textContent = t('copied'); };
    if (navigator.clipboard) navigator.clipboard.writeText(v).then(done, () => {}); else done();
  }));
  root.querySelectorAll('[data-watch]').forEach(b => b.addEventListener('click', async e => {
    e.stopPropagation();
    const [kind, ...rest] = b.dataset.watch.split('|');
    const label = prompt(t('wLabel'), '');
    if (label === null) return;
    await postJSON('/api/watchlist', {kind, value: rest.join('|'), label});
    b.textContent = '✓'; b.disabled = true;
  }));
}

/* ---------------------------------------------------------- groups */
async function pageGroups() {
  const gs = await api('/api/clusters');
  shell('groups', `<div class="top"><h1>${t('groups')}</h1></div><p class="muted">${t('earlySub')}</p>
    <div class="grid g2">${gs.length ? gs.map(campCard).join('') : `<p class="muted">${t('noGroups')}</p>`}</div>`);
  bindCamps();
}

async function pageGroup(id) {
  const [gs, cases] = await Promise.all([api('/api/clusters'), api('/api/cases')]);
  const g = gs.find(x => x.id === id);
  if (!g) { location.hash = '#/groups'; return; }
  const rows = cases.filter(c => g.case_ids.includes(c.id));
  shell('groups', `<div class="top"><div><div class="muted small">${t('gTitle')}</div><h1>${esc(g.id)} ${g.active ? `<span class="tag live">${t('gActive')}</span>` : ''}</h1><div class="muted">${esc(LANG === 'ru' ? g.family_ru : g.family_uz)}</div></div>
      <div class="flex"><a class="btn" href="/api/report/group/${esc(g.id)}?lang=uz">${ICON.pdf} ${t('gPdf')} (O'zb)</a><a class="btn ghost" href="/api/report/group/${esc(g.id)}?lang=ru">${ICON.pdf} (Рус)</a></div></div>
    ${g.watch.length ? `<div class="alert amb">${ICON.watch}<div><b>${t('watchHit')}</b> ${g.watch.map(w => esc(w.label)).join('; ')}</div></div>` : ''}
    <div class="grid g4" style="margin-bottom:18px"><div class="kpi red"><span>${t('kLoss')}</span><b>${money(g.loss)}</b></div><div class="kpi"><span>${t('kCases')}</span><b>${g.count}</b></div>
      <div class="kpi"><span>${t('regions')}</span><b>${g.regions.length}</b></div><div class="kpi"><span>${t('gFirst')} → ${t('gLast')}</span><b style="font-size:18px">${esc(g.first)} → ${esc(g.last)}</b></div></div>
    <div class="grid g32"><div class="card"><h2>${t('graph')}</h2><div id="net" class="sm"></div>${legend()}</div>
      <div class="card"><h2>${t('gShared')}</h2><table><tbody>${g.shared.filter(s => s.kind !== 'sha256').map(s => `<tr><td><b>${esc(kname(s.kind))}</b><div class="mono">${esc(s.value)}</div></td><td style="text-align:right">${s.cases}</td></tr>`).join('')}</tbody></table>
      <p class="small muted" style="margin-top:10px">${t('lures')}: ${esc(g.lures.join(', '))}<br>${t('regions')}: ${esc(g.regions.map(reg).join(', '))}</p></div></div>
    <div class="card"><h2>${t('gList')}</h2>${caseTable(rows)}</div>`);
  bindRows();
  drawGraph(await api('/api/graph?group=' + encodeURIComponent(g.id)));
}

/* ---------------------------------------------------------- graph */
function legend() {
  const L = I[LANG].legend;
  return `<div class="legend"><span><i style="background:#13315c"></i>${L.case}</span><span><i style="background:#c81d25"></i>${L.bad}</span><span><i style="background:#15803d"></i>${L.ok}</span><span><i style="background:#229ed9"></i>${L.tg}</span><span><i style="background:#ea7c0b"></i>${L.srv}</span><span><i style="background:#94a3b8"></i>${L.cert}</span></div>`;
}

function drawGraph(data) {
  const el = document.getElementById('net');
  if (!el || typeof vis === 'undefined') return;
  const style = n => {
    const base = {id: n.id, font: {face: 'Segoe UI, Roboto, sans-serif', size: 13, color: '#0f172a'}};
    if (n.type === 'case') return Object.assign(base, {label: n.label + '\n' + reg(n.region).replace(' viloyati', ''), shape: 'box', color: {background: '#13315c', border: '#0b2545'}, font: {color: '#fff', size: 13}, margin: 8, case_id: n.case_id});
    if (n.type === 'sample') return Object.assign(base, {label: n.label, shape: 'dot', size: 16, color: n.verdict === 'clean' ? '#15803d' : '#c81d25', case_id: n.case_id});
    const short = n.label.length > 22 ? n.label.slice(0, 20) + '…' : n.label;
    const m = {tg_token: ['diamond', '#229ed9', 'Bot '], tg_chat: ['star', '#229ed9', 'chat '], ip: ['triangle', '#ea7c0b', ''], domain: ['triangle', '#ea7c0b', ''], cert: ['square', '#94a3b8', 'cert '], card: ['hexagon', '#eab308', '']}[n.type] || ['dot', '#64748b', ''];
    return Object.assign(base, {label: m[2] + short, shape: m[0], color: m[1], size: n.shared ? 22 : 14, title: n.label});
  };
  const nodes = new vis.DataSet(data.nodes.map(style));
  const edges = new vis.DataSet(data.edges.map((e, i) => ({id: i, from: e.from, to: e.to, color: {color: '#9fb3cc'}, width: 1.5})));
  if (NET) NET.destroy();
  NET = new vis.Network(el, {nodes, edges}, {physics: {solver: 'forceAtlas2Based', forceAtlas2Based: {gravitationalConstant: -60, springLength: 90}, stabilization: {iterations: 220}},
    interaction: {hover: true, tooltipDelay: 120}, nodes: {borderWidth: 2}});
  NET.on('doubleClick', p => { const n = p.nodes[0] && nodes.get(p.nodes[0]); if (n && n.case_id) location.hash = '#/case/' + n.case_id; });
}

async function pageGraph(gid) {
  const gs = await api('/api/clusters');
  shell('graph', `<div class="top"><h1>${t('graph')}</h1><select id="gsel" style="max-width:320px"><option value="">${t('all')}</option>${gs.map(g => `<option value="${esc(g.id)}" ${g.id === gid ? 'selected' : ''}>${esc(g.id)} · ${g.count} ${t('gCases')} · ${money(g.loss)}</option>`).join('')}</select></div>
    <div id="net"></div>${legend()}<p class="small muted">${LANG === 'ru' ? 'Двойной щелчок по делу или файлу открывает его карточку.' : 'Ish yoki faylni ikki marta bossangiz, uning sahifasi ochiladi.'}</p>`);
  document.getElementById('gsel').addEventListener('change', e => { location.hash = '#/graph' + (e.target.value ? '/' + e.target.value : ''); });
  drawGraph(await api('/api/graph' + (gid ? '?group=' + encodeURIComponent(gid) : '')));
}

/* ---------------------------------------------------------- watchlist */
async function pageWatch() {
  const rows = await api('/api/watchlist');
  const kinds = ['tg_chat', 'tg_token', 'ip', 'domain', 'card', 'phone', 'email', 'cert', 'package', 'sha256'];
  shell('watch', `<div class="top"><h1>${t('watch')}</h1></div><p class="muted">${t('wInfo')}</p>
    <form class="card" id="wf"><div class="form"><label>${t('wKind')}<select name="kind">${kinds.map(k => `<option value="${k}">${esc(kname(k))}</option>`).join('')}</select></label>
      <label>${t('wVal')}<input name="value" required></label><label class="full">${t('wLabel')}<input name="label"></label><div><button class="btn">${t('wAdd')}</button></div></div></form>
    <div class="card"><table class="stack"><thead><tr><th>${t('wKind')}</th><th>${t('wVal')}</th><th>${t('wLabel')}</th><th>${t('wHits')}</th><th></th></tr></thead><tbody>
      ${rows.map(r => `<tr><td>${esc(kname(r.kind))}</td><td class="mono">${esc(r.value)}</td><td>${esc(r.label)}</td><td><b style="color:${r.hits ? 'var(--red)' : 'inherit'}">${r.hits}</b></td><td><button class="copy" data-del="${r.id}">${t('del')}</button></td></tr>`).join('')}</tbody></table></div>`);
  document.getElementById('wf').addEventListener('submit', async e => { e.preventDefault(); const f = new FormData(e.target); await postJSON('/api/watchlist', Object.fromEntries(f)); route(); });
  root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', async () => { await api('/api/watchlist/' + b.dataset.del, {method: 'DELETE'}); route(); }));
}

/* ---------------------------------------------------------- admin */
async function pageAdmin() {
  const [us, au] = await Promise.all([api('/api/users'), api('/api/audit')]);
  shell('admin', `<div class="top"><h1>${t('admin')}</h1></div>
    <div class="grid g2"><div class="card"><h2>${t('users')}</h2><table><tbody>${us.map(u => `<tr><td><b>${esc(u.username)}</b><div class="small muted">${esc(u.full_name)}</div></td><td>${u.role === 'admin' ? t('adm') : t('inv')}</td></tr>`).join('')}</tbody></table></div>
    <form class="card" id="uf"><h2>${t('addUser')}</h2><div class="form"><label>${t('user')}<input name="username" required pattern="[A-Za-z0-9_.-]{3,30}"></label><label>${t('pass')}<input name="password" type="password" minlength="8" required autocomplete="new-password"></label>
      <label>${t('fullName')}<input name="full_name"></label><label>${t('role')}<select name="role"><option value="investigator">${t('inv')}</option><option value="admin">${t('adm')}</option></select></label>
      <div class="flex"><button class="btn">${t('wAdd')}</button><span class="err" id="ue"></span></div></div></form></div>
    <div class="card"><h2>${t('audit')}</h2><table class="stack"><thead><tr><th>${t('time')}</th><th>${t('user')}</th><th>${t('act')}</th><th>${t('det')}</th><th>IP</th></tr></thead><tbody>
      ${au.map(a => `<tr><td class="small">${esc(a.ts)}</td><td>${esc(a.username)}</td><td><b>${esc(a.action)}</b></td><td class="small mono">${esc(a.detail)}</td><td class="small">${esc(a.ip)}</td></tr>`).join('')}</tbody></table></div>`);
  document.getElementById('uf').addEventListener('submit', async e => { e.preventDefault(); try { await postJSON('/api/users', Object.fromEntries(new FormData(e.target))); route(); } catch (ex) { document.getElementById('ue').textContent = ex.message; } });
}

/* ---------------------------------------------------------- router */
async function route() {
  document.documentElement.lang = LANG;
  if (!ME) { try { ME = await api('/api/me'); } catch (e) { return; } }
  const h = location.hash.replace(/^#\/?/, '').split('/');
  try {
    if (h[0] === 'new') await pageNew();
    else if (h[0] === 'cases') await pageCases();
    else if (h[0] === 'case' && h[1]) await pageCase(+h[1]);
    else if (h[0] === 'groups') await pageGroups();
    else if (h[0] === 'group' && h[1]) await pageGroup(h[1]);
    else if (h[0] === 'graph') await pageGraph(h[1] || '');
    else if (h[0] === 'watch') await pageWatch();
    else if (h[0] === 'admin' && ME.role === 'admin') await pageAdmin();
    else await pageDash();
    window.scrollTo(0, 0);
  } catch (e) { if (e.message !== '401') console.error(e); }
}
window.addEventListener('hashchange', route);
route();
})();

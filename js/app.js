/* Exerfly — каталог, поиск/фильтры, страница упражнения, смена языка.
   Маршруты: пустой хеш = каталог, #<id упражнения> = страница упражнения, #account — профиль,
   #programs, #program/…, #plan/…, #edit/…, #workout, #history — js/programs.js. */
(function () {
  const D = window.EXERFLY;
  const MODELS = window.EXERFLY_MODELS || { m: 'models/exercises.glb', f: 'models/exercises_f.glb' };
  /* model-viewer по умолчанию снижает разрешение отрисовки до 50%, если кадры «тяжёлые», — отсюда мыло.
     Держим полное разрешение экрана. */
  if (window.customElements) customElements.whenDefined('model-viewer').then(function () {
    var MV = customElements.get('model-viewer');
    /* на телефонах разрешаем небольшое снижение (до 85%), чтобы не подвисало; на компьютере — всегда полное */
    var phone = window.matchMedia && matchMedia('(pointer: coarse)').matches;
    if (MV) MV.minimumRenderScale = phone ? 0.85 : 1;
  });
  /* у model-viewer внутри есть своя белая рамка фокуса (после клика или двойного нажатия обводит всё 3D-окно) — убираем */
  function noFocusFrame(mv) {
    if (!window.customElements) return;
    customElements.whenDefined('model-viewer').then(function () {
      var ui = mv.shadowRoot && mv.shadowRoot.querySelector('.userInput');
      if (ui) ui.style.outline = 'none';
    });
  }
  const LANGS = ['sk', 'en', 'es', 'uk', 'ru'];
  const DEFAULT_LANG = 'sk';
  const app = document.getElementById('app');
  let PROG = null; /* программы тренировок — js/programs.js, подключаются перед роутером */
  const byId = Object.assign(Object.create(null), Object.fromEntries(D.EXERCISES.map(e => [e.id, e])));
  /* адрес страницы без #; битая ссылка (например, «#%») не должна ронять сайт */
  const hashId = () => { const h = location.hash.slice(1); try { return decodeURIComponent(h); } catch (e) { return h; } };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ---------- состояние ---------- */
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* хранилище недоступно */ } }
  };
  /* ?lang=en в ссылке: открыть этот язык, запомнить и убрать из адреса, чтобы ручное переключение не сбивалось */
  function linkLang() {
    const url = new URL(location.href), lang = url.searchParams.get('lang');
    if (!LANGS.includes(lang)) return null;
    store.set('exerfly-lang', lang);
    url.searchParams.delete('lang');
    history.replaceState(history.state, '', url.pathname + url.search + url.hash);
    return lang;
  }
  const S = {
    lang: linkLang() || (LANGS.includes(store.get('exerfly-lang')) ? store.get('exerfly-lang') : DEFAULT_LANG),
    q: '', group: null, speed: 1, who: store.get('exerfly-character') === 'f' ? 'f' : 'm', glow: false, /* подсветка мышц в 3D временно выключена */ muscles: new Set(), equipment: new Set(), levels: new Set(), only3d: false, panel: false, tbCollapsed: null, favOnly: false
  };
  /* что показывать в карточках: видео (петли движения) или только фото — настройка этого устройства, переключается в профиле */
  let cardsPhoto = store.get('exerfly-cards') === 'photo'; /* по умолчанию — видео */
  /* избранное: без входа — в браузере (как тема и язык), после входа — в аккаунте (js/account.js, Firebase) */
  const localFav = () => { try { return JSON.parse(store.get('exerfly-fav') || '[]').filter(id => byId[id]); } catch (e) { return []; } };
  const FAV = new Set(localFav());
  const saveFav = () => store.set('exerfly-fav', JSON.stringify([...FAV]));
  /* состояние аккаунта: api появляется, когда загрузился Firebase */
  const ACC = { api: null, ready: false, failed: false, user: null, data: null, mode: 'in', busy: false, err: '', sent: '' };
  const HEART = '<svg class="heart" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.3s-7.6-4.6-9.2-9.4C1.7 7.6 3.9 4.5 7.2 4.5c2 0 3.6 1.1 4.8 2.8 1.2-1.7 2.8-2.8 4.8-2.8 3.3 0 5.5 3.1 4.4 6.4-1.6 4.8-9.2 9.4-9.2 9.4Z"/></svg>';
  function toast(msg, ms) {
    let el = document.getElementById('toast');
    if (!el) { el = document.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.textContent = msg; el.classList.add('show');
    clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('show'), ms || 2200);
  }
  const L = () => D.LANG[S.lang];
  const T = () => L().ui;
  const exText = ex => L().ex[ex.id];
  const mName = k => L().muscles[k];

  /* ---------- форматирование ---------- */
  function plural(n, forms) {
    const key = new Intl.PluralRules(L().locale).select(n);
    return forms[key] || forms.other;
  }
  function fmtRest(r) {
    if (r == null) return '—';
    const t = T(), [a, b] = Array.isArray(r) ? r : [r, r];
    if (b < 120) return `${a === b ? a : a + '–' + b} ${t.sec}`;
    const m = x => String(+(x / 60).toFixed(1)).replace('.', L().locale === 'en' ? '.' : ',');
    return `${a === b ? m(a) : m(a) + '–' + m(b)} ${t.min}`;
  }
  function fmtReps(ex) {
    const t = T();
    if (ex.repsType === 'max') return { v: t.max, note: '' };
    if (ex.repsType === 'sec') return { v: `${ex.reps} ${t.sec}`, note: '' };
    if (ex.repsType === 'min') return { v: `${ex.reps} ${t.min}`, note: '' };
    if (ex.repsType === 'perSide') return { v: ex.reps, note: t.perSide };
    return { v: ex.reps, note: '' };
  }

  /* ---------- схема мышц ---------- */
  /* схема мышц: одна общая копия контуров (symbol), карточки ссылаются на неё через <use> и красят мышцы CSS-переменными;
     интерактивная схема на главной — со своими контурами, чтобы по каждой мышце можно было нажать */
  const BODY = D.BODY;
  const BM_VIEWS = ['front', 'back'];
  (function injectBodySymbol() {
    let s = '';
    for (const v of BM_VIEWS) for (const [k, d] of Object.entries(BODY[v]))
      s += k === '_body' ? `<path d="${d}" style="fill:var(--body)"/>` : `<path d="${d}" style="fill:var(--bm-${k},var(--bm-idle))"/>`;
    document.body.insertAdjacentHTML('afterbegin', `<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><symbol id="bm-sym" viewBox="0 0 ${BODY.w} ${BODY.h}">${s}</symbol></svg>`);
  })();
  function bodyMap(primary, secondary, opts = {}) {
    const pri = new Set(primary), sec = new Set(secondary || []);
    const labels = opts.labels === false ? '' :
      `<text x="${BODY.cx.front}" y="${BODY.h + 9}" text-anchor="middle">${esc(T().front)}</text><text x="${BODY.cx.back}" y="${BODY.h + 9}" text-anchor="middle">${esc(T().back)}</text>`;
    const vb = `0 0 ${BODY.w} ${BODY.h + (opts.labels === false ? 0 : 12)}`;
    if (!opts.interactive) {
      const vars = [...pri].map(k => `--bm-${k}:var(--heat)`).concat([...sec].filter(k => !pri.has(k)).map(k => `--bm-${k}:var(--heat-2)`)).join(';');
      return `<svg class="bm" viewBox="${vb}" style="${vars}" role="img" aria-label="${esc(primary.map(mName).join(', '))}"><use href="#bm-sym" width="${BODY.w}" height="${BODY.h}"/>${labels}</svg>`;
    }
    let s = '';
    for (const v of BM_VIEWS) for (const [k, d] of Object.entries(BODY[v])) {
      if (k === '_body') { s += `<path class="bm-body" d="${d}"/>`; continue; }
      s += `<path class="m ${pri.has(k) ? 'pri' : sec.has(k) ? 'sec' : ''}" data-m="${k}" role="button" tabindex="0" aria-pressed="${pri.has(k)}" aria-label="${esc(mName(k))}" d="${d}"></path>`;
    }
    return `<svg class="bm interactive" viewBox="${vb}" aria-label="${esc(T().fMusclesHint)}">${s}${labels}</svg>`;
  }

  const levelHTML = n => `<span class="level">${esc(L().levels[n])}<span class="bars" aria-hidden="true"><i class="${n >= 1 ? 'on' : ''}"></i><i class="${n >= 2 ? 'on' : ''}"></i><i class="${n >= 3 ? 'on' : ''}"></i></span></span>`;
  const chips = (keys, cls = '') => keys.map(k => `<span class="chip ${cls}">${esc(mName(k))}</span>`).join('');

  /* ---------- тема ---------- */
  const themeBtn = document.getElementById('theme');
  const currentTheme = () => document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  function applyTheme(theme, save) {
    document.documentElement.setAttribute('data-theme', theme);
    if (save) store.set('exerfly-theme', theme);
    themeBtn.setAttribute('aria-checked', String(theme === 'dark'));
    const fav = document.getElementById('favicon');
    if (fav) fav.href = `assets/logo/favicon-${theme}.svg?v=2`;
    /* полоса браузера на телефоне — в цвет темы сайта, а не системы */
    document.querySelectorAll('meta[name="theme-color"]').forEach(m => { m.content = theme === 'dark' ? '#0B0C0E' : '#F1F2F4'; });
  }
  /* значки переключателя: на светлую оживает только солнце, на тёмную — только луна и вокруг неё падают звёзды */
  // звёзды и блески — в отдельном слое: во время смены темы он рисуется поверх переключателя
  const themeFx = document.createElement('div');
  themeFx.id = 'theme-fx'; themeFx.setAttribute('aria-hidden', 'true');
  document.body.appendChild(themeFx);
  function animateThemeIcons(theme) {
    themeBtn.classList.remove('go-light', 'go-dark'); void themeBtn.offsetWidth; // чтобы анимация началась заново
    themeBtn.classList.add('go-' + theme);
    document.querySelectorAll('.theme-star').forEach(s => s.remove());
    if (theme !== 'dark') {
      // золотые блески вокруг солнца, пока оно раскручивается
      const b = themeBtn.querySelector('.i-sun').getBoundingClientRect();
      const sx = b.left + b.width / 2, sy = b.top + b.height / 2;
      [[-16, -12, 11, 120], [16, -11, 10, 260], [17, 11, 11, 400], [-15, 12, 9, 520], [1, -19, 9, 640], [0, 18, 8, 320]].forEach(([x, y, size, delay]) => {
        const s = document.createElement('span');
        s.className = 'theme-star spark sun'; s.setAttribute('aria-hidden', 'true');
        s.style.cssText = `left:${sx + x - size / 2}px;top:${sy + y - size / 2}px;width:${size}px;height:${size}px;animation-delay:${delay}ms`;
        s.addEventListener('animationend', () => s.remove());
        themeFx.appendChild(s);
      });
      return;
    }
    const r = themeBtn.querySelector('.i-moon').getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    // [смещение x, y от центра луны, размер, задержка мс, высота падения, снос вбок]
    [[-20, -8, 10, 180, 64, -8], [17, -13, 8, 260, 78, 6], [22, 8, 11, 340, 58, 12], [-13, 15, 7, 420, 72, -4],
     [3, -20, 7, 300, 92, 2], [-27, 7, 6, 500, 56, -10], [10, 19, 9, 560, 66, 5]].forEach(([x, y, size, delay, fall, drift]) => {
      const s = document.createElement('span');
      s.className = 'theme-star'; s.setAttribute('aria-hidden', 'true');
      s.style.cssText = `left:${cx + x - size / 2}px;top:${cy + y - size / 2}px;width:${size}px;height:${size}px;animation-delay:${delay}ms;--fall:${fall}px;--drift:${drift}px`;
      s.addEventListener('animationend', () => s.remove());
      themeFx.appendChild(s);
    });
    // мелкие блески вплотную к луне: мигают на месте, пока она сжимается и растёт
    [[-13, -10, 7, 0], [12, -8, 6, 140], [13, 9, 5, 280], [-12, 9, 6, 400], [1, -15, 5, 520], [-16, 0, 4, 640]].forEach(([x, y, size, delay]) => {
      const s = document.createElement('span');
      s.className = 'theme-star spark'; s.setAttribute('aria-hidden', 'true');
      s.style.cssText = `left:${cx + x - size / 2}px;top:${cy + y - size / 2}px;width:${size}px;height:${size}px;animation-delay:${delay}ms`;
      s.addEventListener('animationend', () => s.remove());
      themeFx.appendChild(s);
    });
  }
  /* смена темы: новая тема расходится кругом от переключателя (View Transitions; старый браузер — меняется сразу) */
  let themeAnim = null, themeCircle = null, themeWanted = null;
  const setTheme = (theme) => { applyTheme(theme, true); animateThemeIcons(theme); };
  // после анимации на странице должна стоять та тема, которую выбрали последним кликом
  const settleTheme = () => { if (currentTheme() !== themeWanted) setTheme(themeWanted); };
  themeBtn.addEventListener('click', () => {
    // клик во время анимации: тот же круг едет назад; вторую анимацию поверх не запускаем — на этом падал Chrome
    if (themeAnim) {
      themeWanted = themeWanted === 'dark' ? 'light' : 'dark';
      themeBtn.setAttribute('aria-checked', String(themeWanted === 'dark')); // подсветка переезжает сразу
      if (themeCircle) themeCircle.reverse();
      return;
    }
    const next = themeWanted = currentTheme() === 'dark' ? 'light' : 'dark';
    if (!document.startViewTransition) { setTheme(next); return; }
    const root = document.documentElement, r = themeBtn.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const end = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    root.classList.add('theme-anim');
    const vt = themeAnim = document.startViewTransition(() => setTheme(next));
    vt.ready.then(() => {
      if (themeWanted !== next) { vt.skipTransition(); return; } // передумали ещё до старта
      themeCircle = root.animate(
        { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${end}px at ${x}px ${y}px)`] },
        { duration: 650, easing: 'cubic-bezier(.65, 0, .35, 1)', fill: 'both', pseudoElement: '::view-transition-new(root)' }
      );
      themeCircle.finished.then(settleTheme);
    }).catch(() => {});
    vt.finished.finally(() => { themeAnim = themeCircle = null; root.classList.remove('theme-anim'); settleTheme(); });
  });
  // во время анимации снимок страницы перехватывает клики: ловим клик по месту переключателя, чтобы можно было сразу вернуться
  document.addEventListener('click', (e) => {
    if (!themeAnim || e.target !== document.documentElement) return;
    const r = themeBtn.getBoundingClientRect();
    if (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom) themeBtn.click();
  });
  // пока пользователь сам не выбрал тему, следуем за системой
  applyTheme(currentTheme(), false);

  /* ---------- шапка и выбор языка ---------- */
  const langBox = document.getElementById('lang');
  // глобус: контур, экватор, меридиан, две параллели и центральная ось
  // меридианы глобуса: дуги на шаре; дуги на задней стороне скрыты
  const MERIDIANS = [-30, 30, 90, 150, 210, 270];
  const meridian = (deg) => {
    const a = deg * Math.PI / 180, x = Math.sin(a);
    return { d: `M12 2.8A${(9.2 * Math.abs(x)).toFixed(2)} 9.2 0 0 ${x >= 0 ? 1 : 0} 12 21.2`, front: Math.cos(a) > 0 };
  };
  const globe = '<svg class="globe" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.2"/><path d="M2.8 12h18.4M4.6 6.9c4.6 2.4 10.2 2.4 14.8 0M4.6 17.1c4.6-2.4 10.2-2.4 14.8 0"/>'
    + MERIDIANS.map((deg) => { const m = meridian(deg); return `<path class="mer" d="${m.d}"${m.front ? '' : ' opacity="0"'}/>`; }).join('') + '</svg>';
  // наведение на кнопку языка крутит глобус на пол-оборота, уход курсора — на треть назад;
  // меридианы стоят через 60°, поэтому после остановки глобус выглядит как вначале
  let globeSpin = 0, globeTurn = 0;
  const turnGlobe = (btn, deg, ms) => {
    const lines = btn.querySelectorAll('.globe .mer');
    const from = globeTurn;
    // цель кратна 60°, даже если прошлое вращение прервали на середине
    const to = Math.round((from + deg) / 60) * 60;
    let start = 0;
    cancelAnimationFrame(globeSpin);
    const frame = (now) => {
      start = start || now;
      const p = Math.min((now - start) / ms, 1);
      globeTurn = from + (to - from) * (0.5 - Math.cos(Math.PI * p) / 2);
      lines.forEach((line, i) => {
        const m = meridian(MERIDIANS[i] + globeTurn);
        line.setAttribute('d', m.d);
        line.setAttribute('opacity', m.front ? '1' : '0');
      });
      if (p < 1) globeSpin = requestAnimationFrame(frame);
    };
    globeSpin = requestAnimationFrame(frame);
  };
  const spinGlobe = (e, deg, ms) => {
    const btn = e.target.closest('#lang-btn');
    if (btn && e.pointerType === 'mouse' && !btn.contains(e.relatedTarget)) turnGlobe(btn, deg, ms);
  };
  document.addEventListener('pointerover', (e) => spinGlobe(e, 180, 900));
  document.addEventListener('pointerout', (e) => spinGlobe(e, -120, 700));
  // чем нажали в последний раз: на телефоне наведения нет, поэтому глобус крутится по нажатию
  let lastPointer = 'mouse';
  document.addEventListener('pointerdown', (e) => { lastPointer = e.pointerType; }, true);
  const chev = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
  const check = '<svg class="check" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>';
  function renderHeader() {
    const t = T();
    document.documentElement.lang = S.lang;
    const nav = document.getElementById('nav');
    nav.setAttribute('aria-label', t.mainNav);
    nav.innerHTML = `<ul>
        <li><a href="#" data-nav="ex">${esc(t.navExercises)}</a></li>
        <li><a href="#programs" data-nav="programs">${esc(t.navPrograms)}</a></li>
        ${[t.navQuiz].map(x => `<li><span class="soon" aria-disabled="true">${esc(x)}<small>${esc(t.soon)}</small></span></li>`).join('')}
      </ul>`;
    /* «Профиль» — справа, перед темой и языком */
    let me = document.getElementById('nav-me');
    if (!me) { me = document.createElement('a'); me.id = 'nav-me'; me.className = 'nav-me'; me.href = '#account'; me.dataset.nav = 'account'; themeBtn.before(me); }
    me.classList.toggle('in', !!ACC.user);
    me.title = ACC.user ? (ACC.user.name || ACC.user.email) : t.navProfile;
    me.innerHTML = `${meIcon()}<span class="lbl">${esc(t.navProfile)}</span>`;
    /* телефон: те же разделы — нижней панелью с иконками */
    const tb = document.getElementById('tabbar');
    tb.setAttribute('aria-label', t.mainNav);
    const soonTab = (ico, x) => `<li><span class="tab soon" aria-disabled="true">${ico}<span class="tl">${esc(x)}</span><small>${esc(t.soon)}</small></span></li>`;
    tb.innerHTML = `<ul>
        <li><a class="tab" href="#" data-nav="ex">${TAB_EX}<span class="tl">${esc(t.navExercises)}</span></a></li>
        <li><a class="tab" href="#programs" data-nav="programs">${TAB_PROG}<span class="tl">${esc(t.navPrograms)}</span></a></li>
        ${soonTab(TAB_QUIZ, t.tabQuiz || t.navQuiz)}
        <li><a class="tab${ACC.user ? ' in' : ''}" href="#account" data-nav="account">${meIcon()}<span class="tl">${esc(t.navProfile)}</span></a></li>
      </ul>`;
    syncNav();
    document.getElementById('skip').textContent = t.skip;
    document.getElementById('logo-link').setAttribute('aria-label', t.homeLabel);
    const md = document.querySelector('meta[name="description"]'); if (md) md.content = t.metaDesc;
    themeBtn.setAttribute('aria-label', t.darkMode);
    themeBtn.title = t.darkMode;
    langBox.innerHTML = `
      <button type="button" class="lang-btn" id="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="${esc(t.language)}: ${esc(L().name)}">${globe}<span class="lb-code">${L().short}</span>${chev}</button>
      <ul class="lang-menu" id="lang-menu" role="listbox" aria-label="${esc(t.language)}" hidden>
        ${LANGS.map(k => `<li><button type="button" role="option" data-lang="${k}" aria-selected="${k === S.lang}"><span class="code">${D.NAMES[k].short}</span>${esc(D.NAMES[k].name)}${check}</button></li>`).join('')}
      </ul>`;
    document.getElementById('footer-note').textContent = 'Exerfly · ' + t.footer;
    requestAnimationFrame(syncHeaderHeight);
  }
  // высота шапки нужна липкой панели фильтров и боковой колонке
  const headerEl = document.getElementById('site-header');
  function syncHeaderHeight() { document.documentElement.style.setProperty('--header-h', headerEl.offsetHeight + 'px'); }
  if (window.ResizeObserver) new ResizeObserver(syncHeaderHeight).observe(headerEl); else window.addEventListener('resize', syncHeaderHeight);
  document.getElementById('skip').addEventListener('click', () => { app.focus(); app.scrollIntoView(); });
  /* полный текст языка грузится, только когда он нужен; первый — из index.html */
  let wantedLang = S.lang;
  const langLoads = {};
  function loadLang(k) {
    if (D.LANG[k]) return Promise.resolve();
    return langLoads[k] || (langLoads[k] = new Promise((ok, fail) => {
      const s = document.createElement('script');
      s.src = `js/lang/${k}.js?v=${D.LANG_V}`;
      s.onload = () => ok();
      s.onerror = () => { delete langLoads[k]; s.remove(); fail(); };
      document.head.appendChild(s);
    }));
  }
  function setMenu(open, focusFirst) {
    const btn = document.getElementById('lang-btn'), menu = document.getElementById('lang-menu');
    const wasOpen = !menu.hidden;
    menu.hidden = !open; btn.setAttribute('aria-expanded', String(open));
    if (wasOpen && !open) turnGlobe(btn, -120, 700); // меню закрыли любым способом, в том числе нажатием мимо
    else if (!wasOpen && open && lastPointer !== 'mouse') turnGlobe(btn, 180, 900);
    if (open && focusFirst) (menu.querySelector('[aria-selected="true"]') || menu.querySelector('button')).focus();
  }
  langBox.addEventListener('click', e => {
    if (e.target.closest('#lang-btn')) { setMenu(document.getElementById('lang-menu').hidden, e.detail === 0); return; }
    const b = e.target.closest('[data-lang]'); if (!b) return;
    const lang = b.dataset.lang;
    wantedLang = lang; setMenu(false); document.getElementById('lang-btn').focus();
    loadLang(lang).then(() => {
      if (wantedLang !== lang) return; // пока грузилось, выбрали другой язык
      S.lang = lang; store.set('exerfly-lang', lang);
      renderHeader(); if (isAccPage()) keepTyped(renderAccount); else route(true);
      document.getElementById('lang-btn').focus(); turnGlobe(document.getElementById('lang-btn'), -120, 700);
    }, () => toast(T().langFail));
  });
  langBox.addEventListener('keydown', e => {
    const items = [...langBox.querySelectorAll('[data-lang]')], i = items.indexOf(document.activeElement);
    if (e.key === 'Escape') { setMenu(false); document.getElementById('lang-btn').focus(); }
    else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (document.getElementById('lang-menu').hidden) { setMenu(true, true); return; }
      const n = items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]; n && n.focus();
    }
  });
  /* закрытие по нажатию мимо: pointerdown срабатывает и там, где click не доходит (3D-окно, пустое место на iPhone) */
  document.addEventListener('pointerdown', e => { if (!langBox.contains(e.target)) setMenu(false); }, true);
  document.addEventListener('click', e => { if (!langBox.contains(e.target)) setMenu(false); });
  window.addEventListener('blur', () => setMenu(false));

  /* ---------- фильтрация ---------- */
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ё/g, 'е').replace(/[’']/g, '');
  function haystack(ex) {
    const parts = LANGS.map(k => D.NAMES[k].ex[ex.id] || '');
    [...ex.muscles.primary, ...ex.muscles.secondary].forEach(k => LANGS.forEach(l => parts.push(D.NAMES[l].muscles[k])));
    parts.push(L().groups[ex.group]);
    ex.equipment.forEach(k => parts.push(L().equipment[k]));
    return norm(parts.join(' | '));
  }
  const activeCount = () => (S.favOnly ? 1 : 0) + (S.group ? 1 : 0) + S.muscles.size + S.equipment.size + S.levels.size + (S.only3d ? 1 : 0);
  const panelCount = () => S.equipment.size + S.levels.size + (S.only3d ? 1 : 0);
  function filtered() {
    const words = norm(S.q.trim()).split(/\s+/).filter(Boolean);
    let list = D.EXERCISES.filter(ex => {
      if (S.favOnly && !FAV.has(ex.id)) return false;
      if (S.group && ex.group !== S.group) return false;
      if (S.only3d && !ex.model) return false;
      if (S.levels.size && !S.levels.has(ex.level)) return false;
      if (S.equipment.size && !ex.equipment.some(k => S.equipment.has(k))) return false;
      if (S.muscles.size && ![...ex.muscles.primary, ...ex.muscles.secondary].some(k => S.muscles.has(k))) return false;
      if (words.length) { const h = haystack(ex); if (!words.every(w => h.includes(w))) return false; }
      return true;
    });
    if (S.muscles.size) {
      const score = ex => ex.muscles.primary.filter(k => S.muscles.has(k)).length * 2 + ex.muscles.secondary.filter(k => S.muscles.has(k)).length;
      list = list.slice().sort((a, b) => score(b) - score(a));
    }
    return list;
  }

  /* ---------- каталог ---------- */
  function renderCatalog() {
    const t = T();
    document.title = 'Exerfly';
    const [a, ...b] = t.heroTitle.split('. ');
    const with3d = D.EXERCISES.filter(e => e.model).length;
    app.innerHTML = `
      <section class="wrap hero" aria-labelledby="hero-title">
        <div>
          <p class="eyebrow">${esc(t.heroEyebrow)}</p>
          <h1 id="hero-title" tabindex="-1">${esc(a)}.${b.length ? `<br><em>${esc(b.join('. '))}</em>` : ''}</h1>
          <p class="lead">${esc(t.heroLead)}</p>
          <form class="search" role="search" id="search-form">
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
            <input id="q" type="search" autocomplete="off" placeholder="${esc(t.search)}" aria-label="${esc(t.search)}" value="${esc(S.q)}">
            <button type="button" class="clear" data-act="clear-q" aria-label="${esc(t.clearSearch)}" ${S.q ? '' : 'hidden'}>×</button>
          </form>
          <ul class="stats">
            <li><b>${D.EXERCISES.length}</b><span>${esc(plural(D.EXERCISES.length, t.count))}</span></li>
            <li><b>${D.GROUP_KEYS.length}</b><span>${esc(t.statGroups)}</span></li>
            <li><b>${with3d}</b><span>${esc(t.stat3d)}</span></li>
          </ul>
        </div>
        <section class="mapcard" aria-labelledby="map-title">
          <div class="mapcard-head"><h2 class="eyebrow" id="map-title">${esc(t.fMuscles)}</h2><span class="map-hover" id="map-hover" aria-hidden="true"></span><p class="hint">${esc(t.fMusclesHint)}</p></div>
          <div id="heromap"></div>
        </section>
      </section>
      <div id="tb-sentinel" aria-hidden="true"></div>
      <section class="toolbar" id="tbar" aria-label="${esc(t.filters)}"><div class="wrap">
        <div class="tb-row">
          <div class="mini-search" role="search">
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
            <input id="q2" type="search" autocomplete="off" placeholder="${esc(t.search)}" aria-label="${esc(t.search)}" value="${esc(S.q)}">
            <button type="button" class="clear" data-act="clear-q" aria-label="${esc(t.clearSearch)}" ${S.q ? '' : 'hidden'}>×</button>
          </div>
          <div class="tb-filter" id="tb-filter"></div>
          <div class="tb-scroll" id="tb-scroll">
            <button type="button" class="tb-arrow prev" data-dir="-1" tabindex="-1" aria-hidden="true" hidden><svg viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></svg></button>
            <div class="tabs" id="tb-tabs" role="group" aria-label="${esc(t.fGroup)}"></div>
            <button type="button" class="tb-arrow next" data-dir="1" tabindex="-1" aria-hidden="true" hidden><svg viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg></button>
          </div>
          <div class="tb-who" id="tb-who"></div>
        </div>
        <div id="toolbar" class="tb-extra"></div>
        <button type="button" class="tb-toggle" id="tb-toggle" aria-controls="tb-filter tb-scroll toolbar" aria-expanded="true" aria-label="${esc(t.collapse)}" title="${esc(t.collapse)}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 15 6-6 6 6"/></svg>
        </button>
      </div></section>
      <section class="wrap results" id="results"></section>
      <div id="sheet-root"></div>`;
    document.getElementById('search-form').addEventListener('submit', e => e.preventDefault());
    const q = document.getElementById('q');
    const q2 = document.getElementById('q2');
    const onType = src => { S.q = src.value; (src === q ? q2 : q).value = S.q; app.querySelectorAll('[data-act="clear-q"]').forEach(b => { b.hidden = !S.q; }); refresh(); };
    q.addEventListener('input', () => onType(q));
    q2.addEventListener('input', () => onType(q2));
    // стрелка: на телефоне сворачивает панель, на компьютере закрывает открытые фильтры
    document.getElementById('tb-toggle').addEventListener('click', () => {
      if (narrowMQ.matches) { S.tbCollapsed = !tbCollapsed(); syncStuck(); }
      else closePanel();
    });
    // стрелки прокрутки групп мышц
    const tabs = document.getElementById('tb-tabs');
    document.querySelectorAll('.tb-arrow').forEach(btn => btn.addEventListener('click', () => {
      tabs.scrollBy({ left: +btn.dataset.dir * tabs.clientWidth * 0.7, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    }));
    tabs.addEventListener('scroll', syncArrows, { passive: true });
    if (window.ResizeObserver) new ResizeObserver(syncArrows).observe(tabs);
    refresh();
    syncStuck();
  }

  /* панель фильтров «прилипла» к шапке → показываем мини-поиск и стрелку сворачивания.
     S.tbCollapsed: null — авто (на телефоне свёрнута, на компьютере раскрыта), иначе выбор пользователя */
  const narrowMQ = matchMedia('(max-width: 767px)');
  const tbCollapsed = () => S.tbCollapsed === null ? narrowMQ.matches : S.tbCollapsed;
  function syncStuck() {
    const bar = document.getElementById('tbar');
    if (!bar) return;
    const top = parseFloat(getComputedStyle(bar).top) || 0;
    // «прилипла» считаем по метке перед панелью: её положение не зависит от высоты панели,
    // поэтому смена содержимого панели не вызывает дрожания туда-обратно (+ небольшой запас)
    const sen = document.getElementById('tb-sentinel'), was = bar.classList.contains('stuck');
    const sy = sen ? sen.getBoundingClientRect().top : bar.getBoundingClientRect().top;
    const stuck = getComputedStyle(bar).position === 'sticky' && window.scrollY > 0 && (was ? sy < top + 8 : sy < top - 2);
    const narrow = narrowMQ.matches, collapsed = narrow && stuck && tbCollapsed() && !S.panel;   // открытые фильтры не прячем
    bar.classList.toggle('stuck', stuck);
    bar.classList.toggle('collapsed', collapsed);
    const btn = document.getElementById('tb-toggle'), t = T();
    bar.classList.toggle('panel-open', S.panel);
    // открытые фильтры в прилипшей панели: ограничиваем высоту экраном, чтобы листались сами фильтры, а не страница
    const pnl = document.getElementById('panel');
    if (pnl && !pnl.classList.contains('sheet')) {
      const vh = window.visualViewport ? window.visualViewport.height : window.innerHeight;
      pnl.style.maxHeight = stuck ? Math.max(160, vh - pnl.getBoundingClientRect().top - 12) + 'px' : '';
    }
    if (btn) {
      const label = narrow ? (collapsed ? t.expand : t.collapse) : t.collapseFilters;
      btn.setAttribute('aria-controls', narrow ? 'tb-filter tb-scroll toolbar' : 'panel');
      btn.setAttribute('aria-expanded', String(narrow ? !collapsed : S.panel));
      btn.setAttribute('aria-label', label); btn.title = label;
    }
    // если фокус был в мини-поиске, а панель отлипла — переносим его в большой поиск
    if (!stuck && document.activeElement && document.activeElement.id === 'q2') document.getElementById('q').focus({ preventScroll: true });
  }
  function syncArrows() {
    const tabs = document.getElementById('tb-tabs'), box = document.getElementById('tb-scroll');
    if (!tabs || !box) return;
    const max = tabs.scrollWidth - tabs.clientWidth;
    const canPrev = tabs.scrollLeft > 2, canNext = tabs.scrollLeft < max - 2;
    box.querySelector('.prev').hidden = !canPrev;
    box.querySelector('.next').hidden = !canNext;
    tabs.style.setProperty('--fl', canPrev ? '56px' : '0px');
    tabs.style.setProperty('--fr', canNext ? '56px' : '0px');
  }
  // показать выбранную/сфокусированную группу целиком, если она за краем
  function revealTab(el) {
    const tabs = document.getElementById('tb-tabs');
    if (!tabs || !el || !tabs.contains(el)) return;
    const pad = 48, l = el.offsetLeft - tabs.offsetLeft, r = l + el.offsetWidth;
    if (l < tabs.scrollLeft + pad) tabs.scrollLeft = Math.max(0, l - pad);
    else if (r > tabs.scrollLeft + tabs.clientWidth - pad) tabs.scrollLeft = r - tabs.clientWidth + pad;
  }
  document.addEventListener('focusin', e => { if (e.target.closest && e.target.closest('#tb-tabs')) revealTab(e.target); });

  function closePanel() {
    if (!S.panel) return;
    S.panel = false; refresh();
    const fb = app.querySelector('[data-act="panel"]'); if (fb) fb.focus({ preventScroll: true });
  }
  // клик вне панели фильтров (и не по кнопке «Фильтры») — закрыть её
  document.addEventListener('click', e => {
    if (!S.panel || location.hash.slice(1)) return;
    const inside = e.composedPath().some(el => el.id === 'panel' || el.id === 'tb-toggle' || (el.dataset && el.dataset.act === 'panel'));
    if (!inside) closePanel();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && S.panel && !location.hash.slice(1)) closePanel(); });

  let stuckRAF = 0;
  addEventListener('scroll', () => { if (!stuckRAF) stuckRAF = requestAnimationFrame(() => { stuckRAF = 0; syncStuck(); }); }, { passive: true });
  addEventListener('resize', syncStuck);
  if (window.visualViewport) visualViewport.addEventListener('resize', syncStuck);

  let sheetOpen = false;
  function renderSheet(open, fields, n) {
    const root = document.getElementById('sheet-root'); if (!root) return;
    const t = T(), body = root.querySelector('.sheet-body'), keep = body ? body.scrollTop : 0;
    document.documentElement.classList.toggle('sheet-open', open);
    if (!open) { root.innerHTML = ''; sheetOpen = false; return; }
    root.innerHTML = `<div class="sheet-backdrop" data-act="panel" aria-hidden="true"></div>
      <div class="panel sheet${sheetOpen ? '' : ' enter'}" id="panel" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
        <div class="sheet-head"><span class="sheet-grip" aria-hidden="true"></span><h2 id="sheet-title">${esc(t.filters)}</h2>
          <button type="button" class="sheet-x" data-act="panel" aria-label="${esc(t.collapseFilters)}">×</button></div>
        <div class="sheet-body">${fields}</div>
        <div class="sheet-foot">
          <button type="button" class="linkbtn" data-act="reset">${esc(t.reset)}</button>
          <button type="button" class="pill sheet-go" data-act="panel">${esc(t.showResults)} · ${n}</button>
        </div>
      </div>`;
    root.querySelector('.sheet-body').scrollTop = keep;
    if (!sheetOpen) root.querySelector('.sheet-x').focus({ preventScroll: true });
    sheetOpen = true;
  }
  narrowMQ.addEventListener && narrowMQ.addEventListener('change', () => { if (!location.hash.slice(1) && document.getElementById('tbar')) refresh(); });

  function refresh() {
    const t = T(), list = filtered(), n = activeCount() + (S.q.trim() ? 1 : 0);
    document.getElementById('heromap').innerHTML = bodyMap([...S.muscles], [], { interactive: true });

    const groupTabs = `<button type="button" class="pill" data-act="group" data-v="" aria-pressed="${!S.group}">${esc(t.all)} <span class="n">${D.EXERCISES.length}</span></button>
        <button type="button" class="pill fav-pill" data-act="favonly" aria-pressed="${S.favOnly}">${HEART}${esc(t.favorites)} <span class="n">${FAV.size}</span></button>
        ${D.GROUP_KEYS.map(g => `<button type="button" class="pill" data-act="group" data-v="${g}" aria-pressed="${S.group === g}">${esc(L().groups[g])} <span class="n">${D.EXERCISES.filter(e => e.group === g).length}</span></button>`).join('')}`;
    const pc = panelCount();
    const filterBtn = `<button type="button" class="pill filter-btn" data-act="panel" aria-expanded="${S.panel}" aria-controls="panel" aria-label="${esc(t.filters)}">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>
          <span class="fl">${esc(t.filters)}</span>${pc ? ` <span class="dotn">${pc}</span>` : ''}
        </button>`;
    const count = `<span class="count" role="status">${esc(t.found)}: ${list.length}</span>`;
    // строка с выбранными мышцами и сбросом — только когда что-то выбрано; иначе счётчик только для скринридера
    const row = n ? `<div class="toolrow">
        ${[...S.muscles].map(k => `<button type="button" class="pill muscle" data-act="muscle" data-v="${k}" aria-pressed="true">${esc(mName(k))} <span class="x" aria-hidden="true">×</span></button>`).join('')}
        <button type="button" class="linkbtn" data-act="reset">${esc(t.reset)}</button>
        ${count}
      </div>` : `<div class="sr-only">${count}</div>`;
    const fields = `        <fieldset><legend>${esc(t.fEquipment)}</legend><div class="opts">${D.EQUIPMENT_KEYS.map(k => `<button type="button" class="pill" data-act="equip" data-v="${k}" aria-pressed="${S.equipment.has(k)}">${esc(L().equipment[k])}</button>`).join('')}</div></fieldset>
        <fieldset><legend>${esc(t.fLevel)}</legend><div class="opts">${[1, 2, 3].map(k => `<button type="button" class="pill" data-act="level" data-v="${k}" aria-pressed="${S.levels.has(k)}">${levelHTML(k)}</button>`).join('')}</div>
          <label class="switch"><input type="checkbox" id="only3d" data-act="only3d" ${S.only3d ? 'checked' : ''}>${esc(t.only3d)}</label></fieldset>
        <fieldset><legend>${esc(t.fMuscles)}</legend><div class="opts">${D.MUSCLE_KEYS.map(k => `<button type="button" class="pill muscle" data-act="muscle" data-v="${k}" aria-pressed="${S.muscles.has(k)}">${esc(mName(k))}</button>`).join('')}</div></fieldset>`;
    // телефон: фильтры во всплывающем окне снизу; компьютер — панелью под строкой групп
    const sheet = S.panel && narrowMQ.matches;
    const panel = !S.panel || sheet ? '' : `<div class="panel" id="panel">${fields}</div>`;
    document.getElementById('tb-filter').innerHTML = filterBtn;
    document.getElementById('tb-who').innerHTML = whoSeg(list);
    const tabsEl = document.getElementById('tb-tabs'), keep = tabsEl.scrollLeft;
    tabsEl.innerHTML = groupTabs;
    tabsEl.scrollLeft = keep;
    document.getElementById('toolbar').innerHTML = row + panel;
    renderSheet(sheet, fields, list.length);
    syncArrows(); syncStuck();

    const res = document.getElementById('results');
    if (!list.length) {
      const favEmpty = S.favOnly && !FAV.size;
      res.innerHTML = favEmpty ? `<div class="empty fav-empty">${HEART}<h2>${esc(t.favEmptyTitle)}</h2><p>${esc(t.favEmptyHint)}</p><button type="button" class="pill" data-act="favonly">${esc(t.all)}</button></div>` : `<div class="empty"><h2>${esc(t.nothing)}</h2><p>${esc(t.nothingHint)}</p><button type="button" class="pill" data-act="reset">${esc(t.reset)}</button></div>`;
    } else if (n) {
      res.innerHTML = `<h2 class="sr-only">${esc(t.found)}: ${list.length}</h2><ul class="grid">${list.map(card).join('')}</ul>`;
    } else {
      res.innerHTML = D.GROUP_KEYS.map(g => {
        const items = list.filter(e => e.group === g);
        return `<section aria-labelledby="g-${g}"><div class="group-head"><h2 id="g-${g}">${esc(L().groups[g])}</h2><span class="n">${items.length}</span></div><ul class="grid">${items.map(card).join('')}</ul></section>`;
      }).join('');
    }
    bindCardAnims(res);
  }

  /* кадр упражнения в карточке (img/ex/<id>-m|f.webp) — пока только у упражнений из EXERFLY.THUMBS */
  const hasThumb = ex => !!(D.THUMBS && D.THUMBS.includes(ex.id));
  /* переключатель «Мужчина / Женщина»: в строке фильтров (#tb-who); на телефоне вместо слов — значки ♂ ♀ */
  function whoSeg(list) {
    if (!list.some(hasThumb)) return '';
    const t = T();
    const ico = {
      m: '<circle cx="10" cy="14" r="5.5"/><path d="M14 10l5.5-5.5M14 4.5h5.5V10"/>',
      f: '<circle cx="12" cy="9" r="5.5"/><path d="M12 14.5V21M8.5 18h7"/>'
    };
    return `<div class="seg who-cat" role="group" aria-label="${esc(t.character)}">${['m', 'f'].map(v =>
      `<button type="button" data-act="who" data-v="${v}" aria-pressed="${S.who === v}" aria-label="${esc(v === 'm' ? t.male : t.female)}" title="${esc(v === 'm' ? t.male : t.female)}"><svg viewBox="0 0 24 24" aria-hidden="true">${ico[v]}</svg><span>${esc(v === 'm' ? t.male : t.female)}</span></button>`).join('')}</div>`;
  }
  /* живой кадр: петля движения в карточке — играет везде (компьютер, планшет, телефон), пока карточка видна на экране.
     Вариант 1 (D.THUMB_VIDEOS): видео MP4 с запечённым фоном карточки — своё для тёмной и светлой темы, лёгкое, работает в Safari.
     Если видео не запустилось (например, режим энергосбережения iOS) — запасной вариант: анимированный .anim.webp.
     Вариант 2: анимированный .anim.webp. Без IntersectionObserver (старый браузер) — запасной вариант: по наведению. */
  /* компьютер и ноутбук (мышь, экран от 768 px) — анимации .anim.webp: у видео после долгого простоя подвисала прокрутка; телефон и планшет — MP4 */
  const deskAnim = () => matchMedia('(hover: hover) and (pointer: fine) and (min-width: 768px)').matches;
  let cardAnimIO = null;
  const playAnim = (img, on) => { const a = img.dataset.anim, st = a.replace('.anim.webp', '.poster.webp') + (D.THUMB_V ? '?v=' + D.THUMB_V : ''); const want = on ? a : st; if (img.getAttribute('src') !== want) img.src = want; };
  const vidOf = img => { const v = img.nextElementSibling; return v && v.classList.contains('card-vid') ? v : null; };
  const vidSrc = v => `img/ex/${v.dataset.v}-${S.who}-${currentTheme()}.mp4`;
  /* прогрев: видео карточек, до которых меньше экрана, скачиваются заранее и ждут в памяти (на любом числе карточек в ряду) */
  const vidReady = new Map(), vidNear = new Set();
  let vidWarmIO = null;
  /* компьютер и ноутбук: видео играют только при медленной прокрутке. Чуть быстрее — все замирают и не скачиваются,
     пока прокрутка не остановится совсем. «Быстрее» = больше 150 px за 150 мс (один щелчок колёсика — около 100 px).
     На телефоне и планшете не действует. */
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
  let fastScroll = false, fastTimer = 0, scrollLog = [];
  addEventListener('scroll', () => {
    if (!finePointer.matches) return;
    const now = performance.now(), y = window.scrollY;
    scrollLog.push([now, y]);
    while (now - scrollLog[0][0] > 150) scrollLog.shift();
    if (!fastScroll && Math.abs(y - scrollLog[0][1]) <= 150) return;
    if (!fastScroll) { fastScroll = true; vidQueue.clear(); document.querySelectorAll('.card-vid').forEach(v => { if (v._on) v.pause(); }); }
    clearTimeout(fastTimer);
    fastTimer = setTimeout(() => {
      fastScroll = false; scrollLog = [];
      vidNear.forEach(vidWarm);
      document.querySelectorAll('.card-vid').forEach(v => { if (v._on && !v._failed) vidEnqueue(v); });
    }, 200);
  }, { passive: true });
  /* компьютер: видео запускаются по одному, от центра экрана к краям, с шагом VID_STEP мс — одновременный старт всех карточек давал рывок */
  const VID_STEP = 80, vidQueue = new Set();
  let vidQueueTimer = 0;
  function vidEnqueue(v) {
    v._on = true;
    if (v.readyState >= 3 && v._path === vidSrc(v)) { vidPlay(v.previousElementSibling, v); return; } /* уже загружено — играет сразу, без очереди */
    vidQueue.add(v);
    if (!vidQueueTimer) vidQueueTimer = setTimeout(vidNext, 0);
  }
  function vidNext() {
    vidQueueTimer = 0;
    let best = null, bestD = Infinity;
    vidQueue.forEach(v => {
      if (!v._on || !v.isConnected) { vidQueue.delete(v); return; }
      const b = v.getBoundingClientRect(), d = Math.hypot(b.left + b.width / 2 - innerWidth / 2, b.top + b.height / 2 - innerHeight / 2);
      if (d < bestD) { bestD = d; best = v; }
    });
    if (!best) return;
    vidPlay(best.previousElementSibling, best);
    vidQueueTimer = setTimeout(vidNext, VID_STEP);
  }
  function vidWarm(v) {
    const path = vidSrc(v);
    if (fastScroll || vidReady.has(path) || !window.fetch) return;
    vidReady.set(path, '');
    fetch(path).then(r => r.ok ? r.blob() : Promise.reject()).then(b => vidReady.set(path, URL.createObjectURL(b))).catch(() => vidReady.delete(path));
  }
  function vidFail(img, v) { v._failed = true; v.closest('.card-fig').classList.remove('live'); v.removeAttribute('src'); v.load(); if (v._on) playAnim(img, true); }
  function vidDrop(v) { v.closest('.card-fig').classList.remove('live'); if (v.getAttribute('src')) { v.removeAttribute('src'); v.load(); } }
  /* компьютер: ушедшее с экрана видео только ставится на паузу (не выгружается); телефон: выгружается, чтобы не занимать память */
  function vidStop(v) { v._on = false; vidQueue.delete(v); v.pause(); if (!finePointer.matches) vidDrop(v); }
  /* компьютер: после отрисовки каталога все видео по одному заранее загружаются и ждут на первом кадре */
  let prepTimer = 0;
  function vidPrepareAll() {
    clearTimeout(prepTimer);
    if (!finePointer.matches) return;
    const list = [...document.querySelectorAll('.card-vid')];
    const step = () => {
      if (!fastScroll) {
        let v = list.shift();
        while (v && (!v.isConnected || v._failed || v.getAttribute('src'))) v = list.shift();
        if (!v) return;
        v.muted = true; v.preload = 'auto'; v._path = vidSrc(v); v.src = vidReady.get(v._path) || v._path;
      }
      prepTimer = setTimeout(step, VID_STEP);
    };
    prepTimer = setTimeout(step, VID_STEP);
  }
  /* компьютер: полоса под липкой шапкой и строкой фильтров не считается видимой частью экрана */
  function observeCards(imgs) {
    if (cardAnimIO) cardAnimIO.disconnect();
    const bar = document.querySelector('.toolbar');
    const top = finePointer.matches && bar ? Math.round((parseFloat(getComputedStyle(bar).top) || 0) + bar.offsetHeight) : 0;
    cardAnimIO = new IntersectionObserver(es => es.forEach(e => { const on = e.intersectionRatio >= 0.6; if (!on && !vidOf(e.target) && e.isIntersecting) return; /* анимация (без видео): запускается с 60%, останавливается только когда карточка ушла целиком — иначе у края экрана она прыгала */ setAnim(e.target, on); }), { rootMargin: `${-top}px 0px 0px 0px`, threshold: [0, 0.6] });
    imgs.forEach(img => cardAnimIO.observe(img));
  }
  let resizeTimer = 0;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => {
    const imgs = [...document.querySelectorAll('img.card-photo[data-anim]')];
    if (imgs.length && window.IntersectionObserver) observeCards(imgs);
  }, 200); });
  function vidPlay(img, v) {
    v._on = true; vidQueue.delete(v); v.muted = true; v.defaultMuted = true; v.playsInline = true;
    if (v._failed) { playAnim(img, true); return; }
    if (fastScroll) return;
    const path = vidSrc(v);
    if (v._path !== path || !v.getAttribute('src')) { v._path = path; v.src = vidReady.get(path) || path; }
    const p = v.play();
    if (p && p.catch) p.catch(err => { if (err && err.name === 'NotAllowedError') vidFail(img, v); });
  }
  const animStart = img => { const v = vidOf(img); !v ? playAnim(img, true) : finePointer.matches ? vidEnqueue(v) : vidPlay(img, v); };
  const animStop = img => { const v = vidOf(img); v ? vidStop(v) : playAnim(img, false); };
  const setAnim = (img, on) => on ? animStart(img) : animStop(img);
  function bindCardAnims(root) {
    if (cardAnimIO) { cardAnimIO.disconnect(); cardAnimIO = null; }
    if (vidWarmIO) { vidWarmIO.disconnect(); vidWarmIO = null; }
    vidNear.clear();
    const imgs = [...root.querySelectorAll('img.card-photo[data-anim]')];
    if (!imgs.length) return;
    imgs.forEach(img => { const v = vidOf(img); if (!v) return;
      v.addEventListener('playing', () => { if (v._on) v.closest('.card-fig').classList.add('live'); });
      v.addEventListener('error', () => { if (v.getAttribute('src')) vidFail(img, v); }); });
    if (window.IntersectionObserver) {
      observeCards(imgs);
      vidWarmIO = new IntersectionObserver(es => es.forEach(e => {
        const v = vidOf(e.target);
        if (e.isIntersecting) { vidNear.add(v); vidWarm(v); } else vidNear.delete(v);
      }), { rootMargin: '100% 0px' });
      if (finePointer.matches) vidPrepareAll(); else imgs.forEach(img => { if (vidOf(img)) vidWarmIO.observe(img); });
    } else {
      imgs.forEach(img => { const c = img.closest('li');
        c.addEventListener('pointerenter', () => setAnim(img, true)); c.addEventListener('pointerleave', () => setAnim(img, false));
        c.addEventListener('focusin', () => setAnim(img, true)); c.addEventListener('focusout', () => setAnim(img, false)); });
    }
  }
  /* смена темы: видео нужной темы подставляется у играющих карточек сразу */
  new MutationObserver(() => vidNear.forEach(vidWarm)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  new MutationObserver(() => document.querySelectorAll('.card-vid').forEach(v => { if (v._on && !v._failed) { v.closest('.card-fig').classList.remove('live'); const img = v.previousElementSibling; vidPlay(img, v); } }))
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  /* компьютер: смена темы — у видео на паузе фон старой темы, поэтому они выгружаются и готовятся заново */
  new MutationObserver(() => { if (!finePointer.matches) return; document.querySelectorAll('.card-vid').forEach(v => { if (!v._on) vidDrop(v); }); vidPrepareAll(); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  function card(ex) {
    const x = exText(ex);
    return `<li><a class="card" href="#${ex.id}">
      <div class="card-fig${hasThumb(ex) ? ' has-photo' : ''}">${ex.model ? '<span class="tag3d"><i aria-hidden="true"></i>3D</span>' : ''}${hasThumb(ex)
        ? `<img class="card-photo" src="img/ex/${ex.id}-${S.who}${!cardsPhoto && D.THUMB_ANIMS && D.THUMB_ANIMS.includes(ex.id) ? '.poster' : ''}.webp${D.THUMB_V ? `?v=${D.THUMB_V}` : ''}"${!cardsPhoto && D.THUMB_ANIMS && D.THUMB_ANIMS.includes(ex.id) ? ` data-anim="img/ex/${ex.id}-${S.who}.anim.webp"` : ''} alt="" loading="lazy" decoding="async" width="480" height="360">${!cardsPhoto && !deskAnim() && D.THUMB_VIDEOS && D.THUMB_VIDEOS.includes(ex.id) ? `<video class="card-vid" data-v="${ex.id}" muted loop playsinline preload="none" tabindex="-1" aria-hidden="true" disablepictureinpicture></video>` : ''}`
        : bodyMap(ex.muscles.primary, ex.muscles.secondary, { labels: false })}</div>
      <div class="card-body">
        <h3>${esc(x.name)}</h3>
        <p>${esc(x.short)}</p>
        ${hasThumb(ex)
          ? `<div class="chips-row"><div class="chips">${chips(ex.muscles.primary, 'hot')}</div><span class="card-mini" aria-hidden="true">${bodyMap(ex.muscles.primary, ex.muscles.secondary, { labels: false })}</span></div>`
          : `<div class="chips">${chips(ex.muscles.primary, 'hot')}</div>`}
        <div class="card-foot"><span>${esc(ex.equipment.map(k => L().equipment[k]).join(' · '))}</span>${levelHTML(ex.level)}</div>
      </div>
    </a>${favBtn(ex, 'fav-btn')}</li>`;
  }
  function favBtn(ex, cls) {
    const on = FAV.has(ex.id), t = T(), name = exText(ex).name;
    return `<button type="button" class="${cls}" data-act="fav" data-v="${ex.id}" aria-pressed="${on}" aria-label="${esc((on ? t.removeFav : t.addFav) + ': ' + name)}" title="${esc(on ? t.removeFav : t.addFav)}">${HEART}${cls === 'fav-big' ? `<span>${esc(on ? t.inFav : t.addFav)}</span>` : ''}</button>`;
  }
  /* сердечко: добавили в избранное — слегка «выпрыгивает» вперёд, убрали — сжимается и покачивается */
  function popHeart(btn) { if (btn) btn.classList.add(btn.getAttribute('aria-pressed') === 'true' ? 'pop' : 'unpop'); }
  /* сердечки, нажатые, пока Firebase ещё не ответил: если пользователь вошёл — отправляем их в аккаунт, а список браузера возвращаем как был */
  const earlyFav = new Map(); let favBefore = [];
  function toggleFav(id) {
    const on = !FAV.has(id);
    on ? FAV.add(id) : FAV.delete(id);
    if (ACC.user && ACC.api) ACC.api.setFav(id, on).catch(() => toast(T().acc.saveErr));
    else { if (!ACC.ready) { if (!earlyFav.size) favBefore = localFav(); earlyFav.set(id, on); } saveFav(); }
  }

  function toggle(set, v) { set.has(v) ? set.delete(v) : set.add(v); }
  function onCatalogAction(el) {
    const act = el.dataset.act;
    let v = el.dataset.v;
    if (act === 'group') S.group = v || null;
    else if (act === 'muscle') toggle(S.muscles, v);
    else if (act === 'equip') toggle(S.equipment, v);
    else if (act === 'level') toggle(S.levels, +v);
    else if (act === 'only3d') S.only3d = el.checked;
    else if (act === 'panel') S.panel = !S.panel;
    else if (act === 'fav') toggleFav(v);
    else if (act === 'favonly') S.favOnly = !S.favOnly;
    else if (act === 'who') {
      // как у темы: нажатие на любую из двух кнопок (значки на телефоне, слова на компьютере) переключает пол
      v = S.who === 'm' ? 'f' : 'm'; S.who = v; store.set('exerfly-character', v); window.dispatchEvent(new Event('exerfly-who')); }
    else if (act === 'clear-q') {
      S.q = ''; const inMini = !!el.closest('.mini-search');
      ['q', 'q2'].forEach(id => { const i = document.getElementById(id); if (i) i.value = ''; });
      app.querySelectorAll('[data-act="clear-q"]').forEach(b => { b.hidden = true; });
      document.getElementById(inMini ? 'q2' : 'q').focus({ preventScroll: inMini });
    }
    else if (act === 'reset') { S.q = ''; S.favOnly = false; S.group = null; S.muscles.clear(); S.equipment.clear(); S.levels.clear(); S.only3d = false; renderCatalog(); return; }
    else return;
    refresh();
    // вернуть фокус на ту же кнопку после перерисовки
    const same = app.querySelector(`[data-act="${act}"]${v !== undefined ? `[data-v="${v}"]` : ''}`);
    if (same && act !== 'clear-q') same.focus({ preventScroll: true });
    if (act === 'fav') popHeart(same);
    if (act === 'who' && same) same.classList.add('turn'); // значок выбранного пола чуть поворачивается
  }
  app.addEventListener('click', e => {
    if (location.hash.slice(1)) return;
    const m = e.target.closest('.bm.interactive [data-m]');
    if (m) { toggle(S.muscles, m.dataset.m); refresh(); return; }
    const el = e.target.closest('[data-act]');
    if (el && el.dataset.act !== 'only3d') onCatalogAction(el);
  });
  app.addEventListener('change', e => { if (e.target.dataset.act === 'only3d') onCatalogAction(e.target); });
  // подпись группы мышц над схемой при наведении (и при фокусе с клавиатуры)
  function mapHover(k) {
    const el = document.getElementById('map-hover'); if (!el) return;
    if (k) el.textContent = mName(k);
    el.classList.toggle('on', !!k);
    app.querySelectorAll('.bm.interactive .m.hov').forEach(x => x.classList.remove('hov'));
    if (k) app.querySelectorAll(`.bm.interactive [data-m="${k}"]`).forEach(x => x.classList.add('hov'));
  }
  app.addEventListener('pointerover', e => { const m = e.target.closest && e.target.closest('.bm.interactive [data-m]'); if (m && e.pointerType !== 'touch') mapHover(m.dataset.m); });
  app.addEventListener('pointerout', e => { const m = e.target.closest && e.target.closest('.bm.interactive [data-m]'); if (m && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(`[data-m="${m.dataset.m}"]`))) mapHover(null); });
  app.addEventListener('focusin', e => { const m = e.target.closest && e.target.closest('.bm.interactive [data-m]'); if (m) mapHover(m.dataset.m); });
  app.addEventListener('focusout', e => { if (e.target.closest && e.target.closest('.bm.interactive [data-m]')) mapHover(null); });
  // мышью/пальцем мышца не получает фокус — иначе браузер на миг рисует рамку фокуса (клавиатурой фокус остаётся)
  app.addEventListener('mousedown', e => { if (e.target.closest && e.target.closest('.bm.interactive [data-m]')) e.preventDefault(); });
  app.addEventListener('keydown', e => {
    const m = e.target.closest && e.target.closest('.bm.interactive [data-m]');
    if (m && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault(); const k = m.dataset.m; toggle(S.muscles, k); refresh();
      const again = app.querySelector(`.bm.interactive [data-m="${k}"]`); if (again) again.focus();
    }
  });

  /* камера: на телефоне чуть дальше, чтобы кнопки поверх 3D не закрывали модель */
  const phoneMQ = matchMedia('(max-width: 640px)');
  const CAM_PHONE = 1.55;
  const CAM_DESK = 1.25;                            // и на компьютере чуть дальше: плеер и кнопки не должны закрывать модель
  const camFactor = md => phoneMQ.matches ? (md.phone || CAM_PHONE) : (md.desk || CAM_DESK);
  const camOrbit = md => {
    const p = md.orbit.trim().split(/\s+/); p[2] = (parseFloat(p[2]) * camFactor(md)).toFixed(2) + 'm'; return p.join(' ');
  };
  const camMax = md => (Math.max(parseFloat(md.max), parseFloat(camOrbit(md).split(/\s+/)[2]) + 1)).toFixed(1) + 'm';
  phoneMQ.addEventListener && phoneMQ.addEventListener('change', () => {
    const mv = document.getElementById('mv'), ex = byId[hashId()];
    if (!mv || !ex || !ex.model) return;
    mv.maxCameraOrbit = `auto 88deg ${camMax(ex.model)}`; mv.cameraOrbit = camOrbit(ex.model);
  });

  // знак логотипа — для экрана загрузки
  const WING = document.querySelector('.logo-mark') ? document.querySelector('.logo-mark').innerHTML.replace(/class="hot"/g, '') : '';

  /* соседние упражнения: в пределах текущей выборки каталога, если упражнение в ней есть, иначе по всему списку */
  function neighbours(ex) {
    let list = filtered(); if (!list.includes(ex)) list = D.EXERCISES;
    const i = list.indexOf(ex), n = list.length;
    return n < 2 ? null : { prev: list[(i - 1 + n) % n], next: list[(i + 1) % n] };
  }
  function exNav(ex) {
    const nb = neighbours(ex), t = T(); if (!nb) return '';
    return `<nav class="ex-nav" aria-label="${esc(t.exNav)}">
      <a class="ex-nav-link prev" href="#${nb.prev.id}" rel="prev"><span class="dir"><span aria-hidden="true">←</span> ${esc(t.prevEx)}</span><span class="nm">${esc(exText(nb.prev).name)}</span></a>
      <a class="ex-nav-link next" href="#${nb.next.id}" rel="next"><span class="dir">${esc(t.nextEx)} <span aria-hidden="true">→</span></span><span class="nm">${esc(exText(nb.next).name)}</span></a>
    </nav>`;
  }
  function setupDetail(ex) {
    const t = T(), x = exText(ex);
    // избранное
    // избранное — общий обработчик ниже (кнопка .fav-big)
    // поделиться: системное меню на телефоне, иначе — копирование ссылки
    const shareBtn = document.getElementById('share');   // кнопка временно убрана
    if (shareBtn) shareBtn.addEventListener('click', async () => {
      const url = location.href, data = { title: x.name + ' · Exerfly', text: x.short, url };
      if (navigator.share && matchMedia('(pointer: coarse)').matches) { try { await navigator.share(data); } catch (e) { /* закрыли меню */ } return; }
      try { await navigator.clipboard.writeText(url); }
      catch (e) { const ta = document.createElement('textarea'); ta.value = url; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); } catch (e2) {} ta.remove(); }
      toast(t.linkCopied);
    });
  }

  /* большая кнопка «В избранное» на странице упражнения */
  app.addEventListener('click', e => {
    const b = e.target.closest('.fav-big'); if (!b || !byId[b.dataset.v]) return;
    toggleFav(b.dataset.v); b.outerHTML = favBtn(byId[b.dataset.v], 'fav-big');
    popHeart(app.querySelector('.fav-big'));
    const nb = app.querySelector('.fav-big'); if (nb) nb.focus({ preventScroll: true });
  });

  /* клавиши на странице упражнения: пробел — пауза, ← → — перемотка */
  document.addEventListener('keydown', e => {
    const mv = document.getElementById('mv'); if (!mv || e.altKey || e.ctrlKey || e.metaKey) return;
    const tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable) return;
    if (e.key === ' ' || e.code === 'Space') {
      if (tag === 'button' || tag === 'a') return;                 // пробел на кнопке — нажимает кнопку
      e.preventDefault(); document.getElementById('pp').click();
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      const d = mv.duration || 0; if (!d) return;
      e.preventDefault();
      const step = (e.shiftKey ? 1 : 0.25) * (e.key === 'ArrowLeft' ? -1 : 1);
      mv.currentTime = ((mv.currentTime + step) % d + d) % d;
    }
  });

  /* ---------- страница упражнения ---------- */
  function renderDetail(ex) {
    const t = T(), x = exText(ex), en = D.NAMES.en.ex[ex.id];
    document.title = x.name + ' · Exerfly';
    const md = ex.model, reps = fmtReps(ex);
    const stage = md ? `<div class="stage">
        <div class="loader" id="loader" role="progressbar" aria-label="${esc(t.loading3d)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
          <svg class="ld-mark" viewBox="0 0 128 128" aria-hidden="true">
            <defs><clipPath id="ld-clip"><rect id="ld-rect" x="0" y="0" width="0" height="128"/></clipPath></defs>
            <g class="ld-base">${WING}</g><g class="ld-fill" clip-path="url(#ld-clip)">${WING}</g>
          </svg>
          <div class="ld-txt"><span>${esc(t.loading3d)}</span><b id="ld-pct">0%</b></div>
        </div>
        <model-viewer id="mv" src="${MODELS[S.who]}" animation-name="${md.variants[0].anim}" autoplay camera-controls
          environment-image="neutral" exposure="1.05" shadow-intensity="1.1" shadow-softness="0.9" field-of-view="28deg"
          camera-target="${md.target}" camera-orbit="${camOrbit(md)}" min-camera-orbit="auto ${md.minPhi || 20}deg 1.5m" max-camera-orbit="auto 88deg ${camMax(md)}"
          interaction-prompt="none" disable-tap touch-action="pan-y" alt="${esc(x.name)}"></model-viewer>
        <span class="hint" aria-hidden="true">${esc(t.drag)} · ${esc(t.keysHint)}</span>
        <div class="stage-top">
          <div class="seg who" role="group" aria-label="${esc(t.character)}">
            ${['m', 'f'].map(v => `<button type="button" data-who="${v}" aria-pressed="${S.who === v}">${esc(v === 'm' ? t.male : t.female)}</button>`).join('')}
          </div>
          ${md.variants.length > 1 ? `<div class="seg variants" role="group" aria-label="${esc(t.variant)}">${md.variants.map((v, i) =>
            `<button type="button" data-anim="${v.anim}" aria-pressed="${i === 0}">${esc(t.variants[v.label] || v.label)}</button>`).join('')}</div>` : ''}
        </div>
        <div class="seg views" role="group" aria-label="${esc(t.view)}">
          ${['auto', 'front', 'side', 'back'].map(v => `<button type="button" data-view="${v}" aria-pressed="${v === 'auto'}">${esc(t.views[v])}</button>`).join('')}
        </div>
        <div class="player">
          <button type="button" class="pbtn" id="pp" aria-label="${esc(t.pause)}" title="${esc(t.pause)}">
            <svg class="i-pause" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>
            <svg class="i-play" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>
          </button>
          <span class="breath" id="breath" aria-hidden="true" title="${esc(t.breath)}"><i></i><span></span></span>
          <input type="range" id="scrub" min="0" max="1" step="0.001" value="0" aria-label="${esc(t.phase)}">
          <div class="speed" role="group" aria-label="${esc(t.speed)}">
            ${[1, 0.5, 0.25].map(v => `<button type="button" data-speed="${v}" aria-pressed="${v === S.speed}">${v === 1 ? '1×' : v === 0.5 ? '0.5×' : '0.25×'}</button>`).join('')}
          </div>
          <button type="button" class="glow-btn" id="glow" aria-pressed="false" disabled title="${esc(t.soon)}">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v2M12 19v2M5 12H3M21 12h-2M6.3 6.3 4.9 4.9M19.1 19.1l-1.4-1.4M6.3 17.7l-1.4 1.4M19.1 4.9l-1.4 1.4"/><circle cx="12" cy="12" r="4"/></svg>
            <span>${esc(t.glow)}</span>
          </button>
        </div>
      </div>`
      : `<div class="stage flat"><div class="inner">${bodyMap(ex.muscles.primary, ex.muscles.secondary)}<span class="note">${esc(t.no3d)}</span></div></div>`;

    app.innerHTML = `<article class="wrap" aria-labelledby="ex-title">
      <nav class="crumbs" aria-label="${esc(t.breadcrumbs)}"><a class="back" href="#"><span aria-hidden="true">←</span> ${esc(t.backToAll)}</a></nav>
      <header class="ex-head">
        <p class="eyebrow">${esc(L().groups[ex.group])}</p>
        <h1 id="ex-title" tabindex="-1">${esc(x.name)}</h1>
        ${S.lang !== 'en' && en ? `<p class="sub" lang="en">${esc(en)}</p>` : ''}
        <p class="lead">${esc(x.short)}</p>
        <div class="ex-actions">${favBtn(ex, 'fav-big')}
        </div>
      </header>
      ${stage}
      <div class="ex-body">
        <div>
          <section class="box"><h2>${esc(t.technique)}</h2>
            <ol class="steps">${x.steps.map(s => `<li><span>${esc(s)}</span></li>`).join('')}</ol></section>
          <section class="box"><h2>${esc(t.mistakes)}</h2>
            <ul class="mistakes">${x.mistakes.map(s => `<li><span>${esc(s)}</span></li>`).join('')}</ul></section>
        </div>
        <div class="aside">
          <section class="box" aria-labelledby="facts-title">
            <h2 class="sr-only" id="facts-title">${esc(t.sets)}, ${esc(t.reps)}, ${esc(t.rest)}</h2>
            <dl class="facts">
              <div><dt>${esc(t.sets)}</dt><dd><b>${esc(ex.sets)}</b></dd></div>
              <div><dt>${esc(t.reps)}</dt><dd><b>${esc(reps.v)}</b>${reps.note ? ` <small>${esc(reps.note)}</small>` : ''}</dd></div>
              <div><dt>${esc(t.rest)}</dt><dd><b>${esc(fmtRest(ex.rest))}</b></dd></div>
            </dl>
          </section>
          <section class="box"><h2>${esc(t.muscles)}</h2>
            <div class="mus">
              ${bodyMap(ex.muscles.primary, ex.muscles.secondary)}
              <div class="mlist">
                <div><div class="lbl"><span class="sw pri"></span>${esc(t.primary)}</div><div class="chips">${chips(ex.muscles.primary, 'hot')}</div></div>
                ${ex.muscles.secondary.length ? `<div><div class="lbl"><span class="sw sec"></span>${esc(t.secondary)}</div><div class="chips">${chips(ex.muscles.secondary)}</div></div>` : ''}
              </div>
            </div>
          </section>
          <section class="box"><h2>${esc(t.equipLevel)}</h2>
            <div class="metarow">${ex.equipment.map(k => `<span class="chip">${esc(L().equipment[k])}</span>`).join('')}<span class="chip">${levelHTML(ex.level)}</span></div>
          </section>
        </div>
      </div>
      ${exNav(ex)}
    </article>`;
    const mv = document.getElementById('mv');
    if (mv) { setupPlayer(mv, ex); noFocusFrame(mv); }
    setupDetail(ex);
  }

  /* ---------- плеер: пауза, скорость, фаза, подсветка мышц ---------- */
  // слой мышц в модели: материалы M_<мышца>, у каждого меняем прозрачность
  const GLOW = [1.0, 0.30, 0.16];                    // ближе к фирменному оранжевому
  const glowAlpha = (ex, key) => ex.muscles.primary.includes(key) ? 0.82 : ex.muscles.secondary.includes(key) ? 0.34 : 0;

  function setupPlayer(mv, ex) {
    const t = T(), pp = document.getElementById('pp'), scrub = document.getElementById('scrub'), glowBtn = document.getElementById('glow');
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let dragging = false;
    const setPaused = paused => {
      pp.classList.toggle('paused', paused);
      pp.setAttribute('aria-label', paused ? t.play : t.pause); pp.title = (paused ? t.play : t.pause) + ' (Space)';
    };
    pp.addEventListener('click', () => { if (mv.paused) mv.play(); else mv.pause(); setPaused(mv.paused); });
    // клик/тап по 3D-окну — пауза/продолжить; перетаскивание по-прежнему поворачивает модель
    let down = null;
    mv.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
    mv.addEventListener('pointerup', e => {
      if (!down) return; const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y), dt = performance.now() - down.t; down = null;
      if (moved < 6 && dt < 350) pp.click();
    });
    mv.addEventListener('pointercancel', () => { down = null; });
    scrub.addEventListener('input', () => {
      dragging = true; mv.pause(); setPaused(true);
      mv.currentTime = +scrub.value * (mv.duration || 0);
    });
    scrub.addEventListener('change', () => { dragging = false; });
    app.querySelectorAll('.speed button').forEach(b => b.addEventListener('click', () => {
      S.speed = +b.dataset.speed; mv.timeScale = S.speed;
      app.querySelectorAll('.speed button').forEach(o => o.setAttribute('aria-pressed', String(o === b)));
    }));
    app.querySelectorAll('.variants button').forEach(b => b.addEventListener('click', () => {
      mv.animationName = b.dataset.anim; mv.play(); setPaused(false);
      app.querySelectorAll('.variants button').forEach(o => o.setAttribute('aria-pressed', String(o === b)));
    }));
    // ракурс камеры одним нажатием: обзор (по умолчанию), спереди, сбоку, сзади
    const VIEW_THETA = { front: 0, side: 90, back: 180 };
    const md = ex.model;
    const viewBtns = app.querySelectorAll('.views button');
    const markView = v => viewBtns.forEach(o => { o.classList.remove('stale'); o.setAttribute('aria-pressed', String(o.dataset.view === v)); });
    viewBtns.forEach(b => b.addEventListener('click', () => {
      const v = b.dataset.view, def = camOrbit(md).split(/\s+/);
      mv.cameraTarget = md.target;
      if (v === 'auto') mv.cameraOrbit = def.join(' ');
      else {
        const r = mv.getCameraOrbit ? mv.getCameraOrbit().radius : parseFloat(def[2]);   // приближение сохраняем
        mv.cameraOrbit = `${VIEW_THETA[v]}deg ${def[1]} ${r.toFixed(2)}m`;
      }
      markView(v);
    }));
    // покрутили модель — выбранный ракурс не снимаем, а приглушаем; повторное нажатие вернёт камеру
    mv.addEventListener('camera-change', e => {
      if (!e.detail || e.detail.source !== 'user-interaction') return;
      viewBtns.forEach(o => { if (o.getAttribute('aria-pressed') === 'true') { o.classList.add('stale'); o.setAttribute('aria-pressed', 'false'); } });
    });
    // персонаж: мужчина / женщина, выбор запоминается для следующих упражнений
    app.querySelectorAll('.who button').forEach(b => b.addEventListener('click', () => {
      if (S.who === b.dataset.who) return;
      S.who = b.dataset.who; store.set('exerfly-character', S.who); window.dispatchEvent(new Event('exerfly-who'));
      app.querySelectorAll('.who button').forEach(o => o.setAttribute('aria-pressed', String(o === b)));
      overlay = []; body = null; ldDone = false; ld.hidden = false; ld.classList.remove('done'); showProgress(0); mv.src = MODELS[S.who]; setPaused(false);
    }));

    let overlay = [], body = null, bodyDim = -1;
    glowBtn.addEventListener('click', () => {
      S.glow = !S.glow; store.set('exerfly-glow', S.glow ? '1' : '0');
      glowBtn.setAttribute('aria-pressed', String(S.glow));
    });
    // экран загрузки: крылья логотипа заполняются по мере загрузки модели
    const ld = document.getElementById('loader'), ldRect = document.getElementById('ld-rect'), ldPct = document.getElementById('ld-pct');
    let ldTimer = 0, ldDone = false;                  // после загрузки модели прогресс окружения/текстур уже не показываем
    const showProgress = p => {
      const v = Math.max(0, Math.min(1, p)), pc = Math.round(v * 100);
      ldRect.setAttribute('width', (v * 128).toFixed(1)); ldPct.textContent = pc + '%'; ld.setAttribute('aria-valuenow', pc);
    };
    mv.addEventListener('progress', e => {
      const p = e.detail.totalProgress;
      if (ldDone) return;
      if (p < 1) { clearTimeout(ldTimer); ld.classList.remove('done'); ld.hidden = false; }
      showProgress(p);
    });
    mv.addEventListener('load', () => {
      ldDone = true; showProgress(1); clearTimeout(ldTimer);
      ldTimer = setTimeout(() => { ld.classList.add('done'); ldTimer = setTimeout(() => { ld.hidden = true; }, 400); }, 250);
      mv.timeScale = S.speed;
      const mats = mv.model ? mv.model.materials : [];
      overlay = mats.filter(m => m.name && m.name.startsWith('M_')).map(m => ({ m, key: m.name.slice(2), a: -1 }));
      body = mats.find(m => m.name === 'Athlete') || null; bodyDim = -1;

    });

    // подсказка дыхания: «вдох / выдох» по фазе движения (таблица EXERFLY.BREATH в data.js)
    const br = document.getElementById('breath'), brTxt = br.querySelector('span');
    const brCache = {};
    const brPhases = anim => brCache[anim] || (brCache[anim] = (D.BREATH && D.BREATH[anim] || '').split(' ').filter(Boolean)
      .map(s => s === 's' ? { at: 0, k: 's' } : { at: +s.slice(1), k: s[0] }));
    let brState = null;
    const showBreath = k => {
      if (k === brState) return; brState = k;
      br.hidden = !k; if (!k) return;
      br.dataset.k = k; brTxt.textContent = k === 'e' ? t.exhale : k === 'i' ? t.inhale : t.breatheSteady;
    };
    showBreath(null);

    (function tick(now) {
      if (!mv.isConnected) return;
      const d = mv.duration || 0;
      if (d && !dragging) scrub.value = ((mv.currentTime % d) / d).toFixed(3);
      if (d) {
        const ph = brPhases(mv.animationName), f = (mv.currentTime % d) / d;
        let k = null; for (const p of ph) if (p.at <= f + 1e-4) k = p.k;
        showBreath(k);
      }
      if (overlay.length) {
        const k = S.glow ? 1 : 0;                       // ровная подсветка, без мигания
        // в режиме подсветки тело приглушается, чтобы мышцы читались лучше
        const dim = S.glow ? 0.55 : 1;
        if (body && dim !== bodyDim) { body.pbrMetallicRoughness.setBaseColorFactor([dim, dim, dim * 1.04, 1]); bodyDim = dim; }
        for (const o of overlay) {
          const a = Math.round(glowAlpha(ex, o.key) * k * 100) / 100;
          if (a !== o.a) { o.m.pbrMetallicRoughness.setBaseColorFactor([GLOW[0], GLOW[1], GLOW[2], a]); o.a = a; }
        }
      }
      requestAnimationFrame(tick);
    })(performance.now());
  }


  /* ---------- личный кабинет ---------- */
  const fill = (s, o) => s.replace(/\{(\w+)\}/g, (m, k) => o[k] != null ? o[k] : m);
  const initial = () => { const u = ACC.user; const n = (u && (u.name || u.email)) || '?'; return n.trim().charAt(0).toUpperCase(); };
  const ME = '<svg class="me-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8.2" r="3.9"/><path d="M4.6 20.2c.9-3.9 3.9-6.1 7.4-6.1s6.5 2.2 7.4 6.1"/></svg>';
  const ME_ON = ME.replace('class="me-ico"', 'class="me-ico on"');
  // иконки нижней панели (телефон): гантель, список программ, подбор (ползунки)
  const TAB_EX = '<svg class="me-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 9.5v5M6.5 7v10M17.5 7v10M20.5 9.5v5M6.5 12h11"/></svg>';
  const TAB_PROG = '<svg class="me-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="4.5" y="3.8" width="15" height="16.6" rx="2.6"/><path d="M8.5 9h7M8.5 12.6h7M8.5 16.2h4"/></svg>';
  const TAB_QUIZ = '<svg class="me-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.1"/><circle cx="9" cy="17" r="2.1"/></svg>';
  const isAccPage = () => location.hash.slice(1) === 'account';
  function syncNav() {
    const cur = isAccPage() ? 'account' : PROG && PROG.handles(hashId()) ? 'programs' : 'ex';
    document.querySelectorAll('#nav [data-nav], #nav-me, #tabbar [data-nav]').forEach(a => { if (a.dataset.nav === cur) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  }
  const GOOGLE_G = '<svg class="g-logo" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>';
  const EYE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';
  function authErr(e) {
    const a = T().acc, c = (e && e.code) || '';
    if (c === 'auth/invalid-credential' || c === 'auth/wrong-password' || c === 'auth/user-not-found' || c === 'auth/invalid-login-credentials') return a.errInvalid;
    if (c === 'auth/email-already-in-use') return a.errExists;
    if (c === 'auth/weak-password' || c === 'auth/password-does-not-meet-requirements') return a.errWeak;
    if (c === 'auth/invalid-email' || c === 'auth/missing-email') return a.errEmail;
    if (c === 'auth/too-many-requests') return a.errMany;
    if (c === 'auth/network-request-failed') return a.errNet;
    if (c === 'auth/popup-blocked') return a.errPopup;
    if (c === 'auth/missing-password') return a.errFill;
    return a.errOther;
  }
  const cardsBox = (a, cls) => `<section class="box acc-card ${cls}"><h2>${esc(a.cardsTitle)}</h2>
      <div class="seg acc-tabs" role="group" aria-label="${esc(a.cardsTitle)}">${[['photo', a.cardsPhoto], ['video', a.cardsVideo]].map(([v, x]) =>
        `<button type="button" data-acc="cards" data-v="${v}" aria-pressed="${(v === 'photo') === cardsPhoto}">${esc(x)}</button>`).join('')}</div>
      <p class="acc-soon">${esc(a.cardsHint)}</p></section>`;
  /* дата рождения, рост и вес: в базе число или null, в поле — строка */
  const BODY_KEYS = ['birth', 'height', 'weight'];
  const bodyVal = k => { const v = ACC.data && ACC.data[k]; return v == null ? '' : String(v); };
  const bodyKey = () => BODY_KEYS.map(bodyVal).join('|') + (ACC.data && !ACC.data.error ? '+' : '-');
  function bodyBox(a) {
    const off = ACC.data && !ACC.data.error ? '' : ' disabled'; /* пока данные не пришли, не даём затереть их пустыми */
    const now = new Date(), today = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    const field = (k, attrs) => `<label class="fld"><span>${esc(a[k])}</span><input name="${k}" ${attrs} value="${esc(bodyVal(k))}"${off}></label>`;
    return `<section class="box acc-card">
            <h2>${esc(a.bodyTitle)}</h2>
            <form id="acc-body" class="acc-form">
              <div class="acc-three">${field('birth', `type="date" autocomplete="bday" min="1900-01-01" max="${today}"`)}${field('height', 'type="number" inputmode="numeric" min="50" max="250" step="1"')}${field('weight', 'type="number" inputmode="decimal" min="20" max="300" step="0.1"')}</div>
              <button type="submit" class="btn" disabled>${esc(a.save)}</button>
            </form>
            <p class="acc-soon">${esc(a.bodyHint)}</p>
          </section>`;
  }
  function renderAccount() {
    const t = T(), a = t.acc, u = ACC.user;
    document.title = t.navProfile + ' · Exerfly';
    let body;
    if (ACC.failed && !ACC.api) {
      body = `<header class="acc-head center"><h1 tabindex="-1">${esc(t.navProfile)}</h1></header>
        <div class="box acc-card center"><p class="acc-msg">${esc(a.failed)}</p><button type="button" class="btn" data-acc="reload">${esc(a.retry)}</button></div>`;
    } else if (!ACC.api || !ACC.ready) {   /* ждём ответ Firebase: вошла ли пользователь — иначе мелькает форма входа */
      body = `<header class="acc-head center"><h1 tabindex="-1">${esc(t.navProfile)}</h1></header>
        <div class="box acc-card center"><p class="acc-msg acc-wait">${esc(a.loading)}</p></div>`;
    } else if (!u) {
      const m = ACC.mode, reset = m === 'reset';
      const title = reset ? a.resetTitle : m === 'up' ? a.signUpTitle : a.signInTitle;
      body = `<header class="acc-head center"><p class="eyebrow">${esc(t.navProfile)}</p><h1 tabindex="-1">${esc(title)}</h1><p class="lead">${esc(reset ? a.resetLead : a.lead)}</p></header>
        <div class="box acc-card center">
          ${reset ? '' : `<div class="seg acc-tabs" role="group" aria-label="${esc(t.navProfile)}">
            <button type="button" data-acc="in" aria-pressed="${m === 'in'}">${esc(a.signInTitle)}</button>
            <button type="button" data-acc="up" aria-pressed="${m === 'up'}">${esc(a.signUpTitle)}</button>
          </div>
          <button type="button" class="btn g-btn" data-acc="google" ${ACC.busy ? 'disabled' : ''}>${GOOGLE_G}<span>${esc(a.google)}</span></button>
          <div class="acc-or" aria-hidden="true"><span>${esc(a.or)}</span></div>`}
          <form id="acc-form" class="acc-form" novalidate>
            ${m === 'up' ? `<label class="fld"><span>${esc(a.name)}</span><input name="name" type="text" autocomplete="name" maxlength="40" required></label>` : ''}
            <label class="fld"><span>${esc(a.email)}</span><input name="email" type="email" autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false" maxlength="120" required></label>
            ${reset ? '' : `<label class="fld"><span>${esc(a.password)}</span><span class="pw"><input name="password" type="password" autocomplete="${m === 'up' ? 'new-password' : 'current-password'}" minlength="6" maxlength="100" required ${m === 'up' ? 'aria-describedby="pw-hint"' : ''}><button type="button" class="pw-eye" data-acc="eye" aria-pressed="false" aria-label="${esc(a.show)}" title="${esc(a.show)}">${EYE}</button></span>
              ${m === 'up' ? `<small class="fld-hint" id="pw-hint">${esc(a.passHint)}</small>` : ''}</label>`}
            ${m === 'up' ? `<label class="fld"><span>${esc(a.repeatPass)}</span><span class="pw"><input name="password2" type="password" autocomplete="new-password" maxlength="100" required><button type="button" class="pw-eye" data-acc="eye" aria-pressed="false" aria-label="${esc(a.show)}" title="${esc(a.show)}">${EYE}</button></span></label>` : ''}
            <p class="acc-err" id="acc-err" role="alert">${esc(ACC.err)}</p>
            ${ACC.sent ? `<p class="acc-ok" role="status">${esc(fill(a.resetSent, { email: ACC.sent }))}</p>` : ''}
            <button type="submit" class="btn btn-primary" ${ACC.busy ? 'disabled' : ''}>${esc(ACC.busy ? a.busy : reset ? a.resetSend : m === 'up' ? a.signUp : a.signIn)}</button>
          </form>
          ${m === 'in' ? `<button type="button" class="linkbtn acc-link" data-acc="reset">${esc(a.forgot)}</button>` : ''}
          ${reset ? `<button type="button" class="linkbtn acc-link" data-acc="in"><span aria-hidden="true">←</span> ${esc(a.back)}</button>` : ''}
        </div>
        <p class="acc-note">${esc(a.guestNote)}</p>`;
    } else {
      const name = u.name || '';
      body = `<header class="acc-head acc-hello"><button type="button" class="ava-btn" data-acc="ava" aria-label="${esc(a.avaTitle)}" title="${esc(a.avaTitle)}">${avaSpan(myAvatar(), 'big', helloAttr())}<i aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 20l1-4.5L16 4.5 19.500 8 8.500 19Z"/></svg></i><b class="ava-veil" aria-hidden="true"><svg viewBox="0 0 24 24"><g transform="rotate(45 12 12)"><rect x="8.6" y="-.8" width="6.8" height="3.6" rx="1.2"/><path d="M8.6 5.400h6.8v13L12 24.400l-3.4-6ZM8.6 18.400h6.8"/><path class="f" d="M10.600 21.900h2.8L12 24.400Z"/></g></svg></b></button>
          <div><p class="eyebrow">${esc(a.profile)}</p><h1 tabindex="-1">${esc(name ? fill(a.hello, { name }) : a.helloNoName)}</h1></div></header>
        <div class="acc-grid">
          <section class="box acc-card">
            <h2>${esc(a.profile)}</h2>
            <form id="acc-name" class="acc-form">
              <label class="fld"><span>${esc(a.name)}</span><span class="row"><input name="name" type="text" autocomplete="name" maxlength="40" value="${esc(name)}"><button type="submit" class="btn" disabled>${esc(a.save)}</button></span></label>
            </form>
            <div class="fld acc-mail"><span>${esc(a.email)}</span><p class="acc-val" title="${esc(u.email)}">${esc(u.email)}</p>${u.google ? `<p class="acc-via">${GOOGLE_G}<span>${esc(u.password ? a.viaGoogle : a.googlePass)}</span></p>` : ''}</div>
            ${u.password ? `<button type="button" class="btn acc-pass" data-acc="pass">${esc(a.changePass)}</button>` : ''}
            <button type="button" class="btn acc-out" data-acc="out">${esc(a.signOut)}</button>
            <button type="button" class="linkbtn acc-del" data-acc="del">${esc(a.delAcc)}</button>
          </section>
          ${bodyBox(a)}
          <section class="box acc-card">
            <h2>${esc(t.favorites)}</h2>
            <p class="acc-stat"><b>${FAV.size}</b><span>${esc(a.favCount)}</span></p>
            <button type="button" class="btn" data-acc="fav">${HEART}<span>${esc(a.openFav)}</span></button>
            <a class="btn" href="#history">${esc(t.prog.history)}</a>
          </section>
          ${cardsBox(a, '')}
        </div>`;
    }
    app.innerHTML = `<div class="wrap acc">
      <nav class="crumbs" aria-label="${esc(t.breadcrumbs)}"><a class="back" href="#"><span aria-hidden="true">←</span> ${esc(t.backToAll)}</a></nav>
      ${body}${u && ACC.api && ACC.ready ? '' : cardsBox(a, 'center acc-prefs')}</div>`;
    const mail = app.querySelector('.acc-val');
    if (mail) { fitMail(mail); if (window.ResizeObserver) new ResizeObserver(() => fitMail(mail)).observe(mail); if (document.fonts) document.fonts.ready.then(() => fitMail(mail)); }
  }
  /* email всегда в одну строку: если не помещается, шрифт чуть меньше (не мельче 10 px, дальше многоточие) */
  function fitMail(el) {
    el.style.fontSize = '';
    if (el.scrollWidth <= el.clientWidth) return;
    const base = parseFloat(getComputedStyle(el).fontSize);
    el.style.fontSize = Math.max(10, Math.floor(base * el.clientWidth / el.scrollWidth * 10 - 1) / 10) + 'px';
  }
  /* сохранение в профиле: если сервер не ответил (нет сети или она очень медленная), говорим, что запись пока на устройстве, —
     Firebase отправит её сам, когда связь появится. apply — обновить страницу, undo — если сервер отказал */
  function savedToast(done, apply, undo) {
    const a = T().acc; let told = false;
    const later = setTimeout(() => { told = true; apply(); toast(T().acc.savedLater, 4500); }, navigator.onLine === false ? 300 : 5000);
    done.then(() => { clearTimeout(later); if (!told) { apply(); toast(a.saved); } }, () => { clearTimeout(later); if (undo) undo(); toast(T().acc.saveErr); });
  }
  /* поля формы сохраняем при перерисовке (смена языка, ошибка) */
  function keepForm(fn) {
    const f = document.getElementById('acc-form'), v = {};
    if (f) for (const el of f.elements) if (el.name) v[el.name] = el.value;
    const focus = document.activeElement && document.activeElement.name;
    fn();
    const g = document.getElementById('acc-form');
    if (g) for (const el of g.elements) if (el.name && v[el.name] != null) el.value = v[el.name];
    if (g && focus && g.elements[focus]) g.elements[focus].focus();
  }
  /* смена языка: всё набранное, но не сохранённое (вход, имя, параметры) остаётся в полях */
  function keepTyped(fn) {
    const typed = [];
    app.querySelectorAll('form[id]').forEach(f => { for (const el of f.elements) if (el.name && el.value !== el.defaultValue) typed.push([f.id, el.name, el.value]); });
    fn();
    typed.forEach(([id, name, value]) => {
      const f = document.getElementById(id), el = f && f.elements[name];
      if (el) { el.value = value; el.dispatchEvent(new Event('input', { bubbles: true })); } // input включает кнопку «Сохранить»
    });
  }
  const rerenderAcc = () => { if (isAccPage()) keepForm(renderAccount); };
  async function accRun(job) {
    ACC.busy = true; ACC.err = ''; rerenderAcc();
    try { await job(); }
    catch (e) { if (e && (e.code === 'auth/popup-closed-by-user' || e.code === 'auth/cancelled-popup-request')) ACC.err = ''; else { console.error(e); ACC.err = authErr(e); } }
    ACC.busy = false; rerenderAcc();
    if (ACC.err) { const el = document.getElementById('acc-err'); if (el) el.scrollIntoView({ block: 'nearest' }); }
  }
  app.addEventListener('click', e => {
    if (!isAccPage()) return;
    const b = e.target.closest('[data-acc]'); if (!b) return;
    const act = b.dataset.acc, a = T().acc;
    if (act === 'in' || act === 'up' || act === 'reset') { ACC.mode = act; ACC.err = ''; ACC.sent = ''; keepForm(renderAccount); const f = document.getElementById('acc-form'); if (f) f.elements[act === 'up' ? 'name' : 'email'].focus(); }
    else if (act === 'cards') {
      cardsPhoto = b.dataset.v === 'photo'; store.set('exerfly-cards', b.dataset.v); keepForm(renderAccount);
      const on = app.querySelector(`[data-acc="cards"][data-v="${b.dataset.v}"]`); if (on) on.focus({ preventScroll: true });
    }
    else if (act === 'google') accRun(() => ACC.api.signInGoogle(localFav()));
    else if (act === 'eye') {
      const i = b.previousElementSibling, show = i.type === 'password';
      i.type = show ? 'text' : 'password'; b.setAttribute('aria-pressed', String(show));
      b.setAttribute('aria-label', show ? a.hide : a.show); b.title = show ? a.hide : a.show;
    }
    else if (act === 'out') confirmSignOut();
    else if (act === 'pass') passDialog();
    else if (act === 'del') delDialog();
    else if (act === 'ava') avaDialog();
    else if (act === 'fav') { S.favOnly = true; location.hash = ''; }
    else if (act === 'reload') location.reload();
  });
  /* «Сохранить» активна, только когда имя в поле отличается от сохранённого */
  app.addEventListener('input', e => {
    const f = e.target.form;
    if (!isAccPage() || !f || f.id !== 'acc-name' || !ACC.user) return;
    f.querySelector('[type="submit"]').disabled = e.target.value.trim() === (ACC.user.name || '').trim();
  });
  app.addEventListener('input', e => {
    const f = e.target.form;
    if (!isAccPage() || !f || f.id !== 'acc-body') return;
    /* недописанная дата или число дают пустое value — считаем это изменением, браузер подскажет при сохранении */
    f.querySelector('[type="submit"]').disabled = !BODY_KEYS.some(k => f.elements[k].value !== bodyVal(k) || f.elements[k].validity.badInput);
  });
  app.addEventListener('submit', e => {
    if (!isAccPage()) return;
    e.preventDefault();
    const f = e.target, a = T().acc, val = n => (f.elements[n] ? f.elements[n].value.trim() : '');
    if (f.id === 'acc-name') {
      const name = val('name');
      const btn = f.querySelector('[type="submit"]'); btn.disabled = true;
      savedToast(ACC.api.setName(name), () => { if (ACC.user) ACC.user.name = name; renderHeader(); if (isAccPage()) keepTyped(renderAccount); }, () => { btn.disabled = false; });
      return;
    }
    if (f.id === 'acc-body') {
      const num = n => (val(n) === '' ? null : Number(val(n)));
      const body = { birth: val('birth') || null, height: num('height'), weight: num('weight') };
      f.querySelector('[type="submit"]').disabled = true;
      savedToast(ACC.api.setBody(body), () => { ACC.data = { ...ACC.data, ...body }; if (isAccPage()) keepTyped(renderAccount); }, () => { f.querySelector('[type="submit"]').disabled = false; });
      return;
    }
    const m = ACC.mode, email = val('email'), pass = f.elements.password ? f.elements.password.value : '', name = val('name');
    ACC.sent = '';
    if (!email || (m !== 'reset' && !pass) || (m === 'up' && !name)) { ACC.err = a.errFill; rerenderAcc(); return; }
    if (m === 'up' && pass !== f.elements.password2.value) { ACC.err = f.elements.password2.value ? a.errMatch : a.errFill; rerenderAcc(); return; }
    if (m === 'reset') accRun(async () => { await ACC.api.resetPassword(email, S.lang); ACC.sent = email; });
    else if (m === 'up') accRun(() => ACC.api.signUp(name, email, pass, localFav()));
    else accRun(() => ACC.api.signIn(email, pass, localFav()));
  });
  /* только что вошли: буква аватара «выскакивает», вокруг разлетаются блески.
     Страница может перерисоваться во время анимации — отрицательная задержка продолжает её с того же места */
  function helloAttr() {
    const passed = Date.now() - (ACC.hello || 0);
    return passed < 900 ? ` data-hello style="animation-delay:-${passed}ms"` : '';
  }
  function helloSparks() {
    const ava = app.querySelector('.ava.big'); if (!ava) return;
    window.scrollTo(0, 0); // после формы страница может быть прокручена — иначе аватар под шапкой
    const r = ava.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    for (let i = 0; i < 18; i++) {
      const angle = i / 18 * Math.PI * 2, far = i % 2 ? 58 : 82, size = i % 3 === 0 ? 17 : i % 3 === 1 ? 12 : 9;
      const s = document.createElement('span');
      s.className = 'hello-star'; s.setAttribute('aria-hidden', 'true');
      s.style.cssText = `left:${cx - size / 2}px;top:${cy - size / 2}px;width:${size}px;height:${size}px;background:${i % 2 ? '#ffc233' : 'var(--heat)'};animation-delay:${150 + (i % 4) * 60}ms;--dx:${Math.cos(angle) * far}px;--dy:${Math.sin(angle) * far}px`;
      s.addEventListener('animationend', () => s.remove());
      document.body.appendChild(s);
    }
  }
  /* выход из аккаунта — только после подтверждения; по умолчанию выбрана «Отмена», Esc и клик мимо тоже отменяют */
  function confirmSignOut() {
    if (document.querySelector('.ask')) return;
    const a = T().acc, d = document.createElement('dialog');
    d.className = 'ask';
    d.setAttribute('aria-labelledby', 'ask-title');
    d.innerHTML = `<div class="ask-box"><h2 id="ask-title">${esc(a.outAsk)}</h2>
      <div class="ask-btns"><button type="button" class="btn" value="no" autofocus>${esc(a.outNo)}</button><button type="button" class="btn ask-yes" value="yes">${esc(a.signOut)}</button></div></div>`;
    const gone = () => d.close();
    d.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (b) { d.close(); if (b.value === 'yes') ACC.api.signOut().then(() => toast(a.signedOut)); }
      else if (e.target === d) d.close();
    });
    d.addEventListener('close', () => { window.removeEventListener('hashchange', gone); d.remove(); });
    window.addEventListener('hashchange', gone);
    document.body.appendChild(d);
    d.showModal();
  }
  /* смена пароля (только для входа по email); мимо окна не закрывается, чтобы не потерять введённое */
  function passDialog() {
    if (document.querySelector('.ask')) return;
    const a = T().acc, d = document.createElement('dialog');
    d.className = 'ask';
    d.setAttribute('aria-labelledby', 'ask-title');
    const field = (name, label, ac, extra) => `<label class="fld"><span>${esc(label)}</span><span class="pw"><input name="${name}" type="password" autocomplete="${ac}" maxlength="100" ${extra || ''}><button type="button" class="pw-eye" aria-pressed="false" aria-label="${esc(a.show)}" title="${esc(a.show)}">${EYE}</button></span></label>`;
    d.innerHTML = `<form class="ask-box" novalidate><h2 id="ask-title">${esc(a.changePass)}</h2>
      <input type="email" autocomplete="username" value="${esc(ACC.user.email)}" hidden readonly>
      ${field('old', a.oldPass, 'current-password', 'autofocus')}
      ${field('new', a.newPass, 'new-password', `placeholder="${esc(a.passHint)}"`)}
      ${field('new2', a.repeatNew, 'new-password')}
      <p class="acc-err" role="alert"></p><p class="acc-ok" role="status" hidden></p>
      <button type="button" class="linkbtn acc-link" data-forgot>${esc(a.forgotOld)}</button>
      <div class="ask-btns"><button type="button" class="btn" data-no>${esc(a.outNo)}</button><button type="submit" class="btn ask-yes">${esc(a.save)}</button></div></form>`;
    const f = d.querySelector('form'), err = d.querySelector('.acc-err'), ok = d.querySelector('.acc-ok'), save = d.querySelector('[type="submit"]'), forgot = d.querySelector('[data-forgot]');
    const busy = on => { save.disabled = forgot.disabled = on; save.textContent = on ? a.busy : a.save; };
    const fail = e => { console.error(e); const c = e && e.code; err.textContent = c === 'auth/invalid-credential' || c === 'auth/wrong-password' || c === 'auth/invalid-login-credentials' ? a.errOld : authErr(e); busy(false); };
    f.addEventListener('submit', e => {
      e.preventDefault();
      const old = f.elements.old.value, next = f.elements.new.value, again = f.elements.new2.value;
      err.textContent = ''; ok.hidden = true;
      if (!old || !next || !again) { err.textContent = a.errFill; return; }
      if (next.length < 6) { err.textContent = a.errWeak; return; }
      if (next !== again) { err.textContent = a.errMatch; return; }
      busy(true);
      ACC.api.changePassword(old, next).then(() => { d.close(); toast(a.passChanged); }, fail);
    });
    const gone = () => d.close();
    d.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.hasAttribute('data-no')) d.close();
      else if (b === forgot) {
        const email = ACC.user.email; err.textContent = ''; busy(true);
        ACC.api.resetPassword(email, S.lang).then(() => { ok.textContent = fill(a.resetSent, { email }); ok.hidden = false; busy(false); }, fail);
      } else if (b.classList.contains('pw-eye')) {
        const i = b.previousElementSibling, show = i.type === 'password';
        i.type = show ? 'text' : 'password'; b.setAttribute('aria-pressed', String(show));
        b.setAttribute('aria-label', show ? a.hide : a.show); b.title = show ? a.hide : a.show;
      }
    });
    d.addEventListener('close', () => { window.removeEventListener('hashchange', gone); d.remove(); });
    window.addEventListener('hashchange', gone);
    document.body.appendChild(d);
    d.showModal();
  }
  /* удаление аккаунта навсегда: подтверждается паролем, а при входе через Google — окном Google */
  function delDialog() {
    if (document.querySelector('.ask')) return;
    const a = T().acc, u = ACC.user, d = document.createElement('dialog'); let busy = false;
    d.className = 'ask';
    d.setAttribute('aria-labelledby', 'ask-title');
    d.innerHTML = `<form class="ask-box" novalidate><h2 id="ask-title">${esc(a.delAsk)}</h2><p class="p-ask-txt">${esc(a.delText)}</p>
      ${u.password ? `<input type="email" autocomplete="username" value="${esc(u.email)}" hidden readonly>
      <label class="fld"><span>${esc(a.delPass)}</span><span class="pw"><input name="pass" type="password" autocomplete="current-password" maxlength="100"><button type="button" class="pw-eye" aria-pressed="false" aria-label="${esc(a.show)}" title="${esc(a.show)}">${EYE}</button></span></label>`
        : `<p class="p-ask-txt">${esc(a.delGoogle)}</p>`}
      <p class="acc-err" role="alert"></p>
      <div class="ask-btns"><button type="button" class="btn" data-no autofocus>${esc(a.outNo)}</button><button type="submit" class="btn ask-yes">${esc(a.delYes)}</button></div></form>`;
    const f = d.querySelector('form'), err = d.querySelector('.acc-err'), yes = d.querySelector('[type="submit"]'), no = d.querySelector('[data-no]');
    const setBusy = on => { busy = on; yes.disabled = no.disabled = on; yes.textContent = on ? a.busy : a.delYes; };
    f.addEventListener('submit', e => {
      e.preventDefault(); if (busy) return;
      const pass = u.password ? f.elements.pass.value : null; err.textContent = '';
      if (pass === '') { err.textContent = a.errFill; f.elements.pass.focus(); return; }
      if (navigator.onLine === false) { err.textContent = a.errNet; return; }
      setBusy(true);
      ACC.api.deleteAccount(pass).then(() => {
        if (PROG) PROG.forget(u.uid);
        d.close(); toast(a.delDone, 3500);
      }, e => {
        console.error(e); setBusy(false); const c = e && e.code;
        err.textContent = c === 'auth/popup-closed-by-user' || c === 'auth/cancelled-popup-request' ? '' : c === 'auth/user-mismatch' ? a.delOther : c === 'exerfly/delete' ? a.delErr
          : pass !== null && (c === 'auth/invalid-credential' || c === 'auth/wrong-password' || c === 'auth/invalid-login-credentials') ? a.errOld : authErr(e);
      });
    });
    const gone = () => { if (!busy) d.close(); };
    d.addEventListener('cancel', e => { if (busy) e.preventDefault(); }); // пока идёт удаление, окно не закрывается
    d.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b === no) d.close();
      else if (b.classList.contains('pw-eye')) {
        const i = b.previousElementSibling, show = i.type === 'password';
        i.type = show ? 'text' : 'password'; b.setAttribute('aria-pressed', String(show));
        b.setAttribute('aria-label', show ? a.hide : a.show); b.title = show ? a.hide : a.show;
      }
    });
    d.addEventListener('close', () => { window.removeEventListener('hashchange', gone); d.remove(); });
    window.addEventListener('hashchange', gone);
    document.body.appendChild(d);
    d.showModal();
  }
  /* изменения аккаунта (вход, выход, данные с другого устройства) */
  /* кружок пользователя (js/avatar.js): в меню он заменяет значок «Профиль», только если пользователь что-то выбрал */
  const AV = window.EXERFLY_AVATAR;
  const myAvatar = () => AV.clean(ACC.data && ACC.data.avatar);
  const avaKey = () => JSON.stringify((ACC.data && ACC.data.avatar) || null);
  const avaSpan = (a, cls, attr) => `<span class="ava ${cls}" style="background:${AV.COLORS[a.c]}"${attr || ''} aria-hidden="true">${AV.inner(a, esc(initial()))}</span>`;
  const meIcon = () => (ACC.user && ACC.data && ACC.data.avatar ? avaSpan(myAvatar(), 'me-ava') : ACC.user ? ME_ON : ME);
  function avaDialog() {
    if (document.querySelector('.ask')) return;
    const a = T().acc, d = document.createElement('dialog'), st = myAvatar(), SIZE = 256, PAD = 0, VIEW = SIZE + PAD * 2;
    let crop = null, drag = null;
    d.className = 'ask ava-dlg';
    d.setAttribute('aria-labelledby', 'ask-title');
    d.innerHTML = `<div class="ask-box"><h2 id="ask-title">${esc(a.avaTitle)}</h2>
      <div class="ava-stage"><span class="ava huge" aria-hidden="true"></span><canvas width="${VIEW}" height="${VIEW}" tabindex="0" aria-label="${esc(a.avaDrag)}" hidden></canvas></div>
      <label class="ava-zoom" hidden><span>${esc(a.avaZoom)}</span><input type="range" min="1" max="4" step="0.01" value="1"></label>
      <div class="ava-photo"><button type="button" class="btn" data-up>${esc(a.avaUpload)}</button><button type="button" class="linkbtn" data-rm>${esc(a.avaRemove)}</button><input type="file" accept="image/*" hidden></div>
      <p class="acc-err" role="alert"></p>
      <div class="ava-set" role="group" aria-label="${esc(a.avaColor)}">${Object.entries(AV.COLORS).map(([k, v]) => `<button type="button" class="ava-color" data-c="${k}" style="background:${v}" aria-label="${esc(a.avaColors[k])}" title="${esc(a.avaColors[k])}"></button>`).join('')}</div>
      <div class="ava-set" role="group" aria-label="${esc(a.avaIcon)}">${['', ...AV.PICKS].map(k => `<button type="button" class="ava-pick" data-i="${k}" aria-label="${esc(k ? a.avaNames[k] : a.avaLetter)}" title="${esc(k ? a.avaNames[k] : a.avaLetter)}">${k ? AV.icon(k) : esc(initial())}</button>`).join('')}<button type="button" class="ava-pick" data-rnd aria-label="${esc(a.avaRandom)}" title="${esc(a.avaRandom)}">${AV.DICE}</button></div>
      <div class="ask-btns"><button type="button" class="btn" data-no>${esc(a.outNo)}</button><button type="button" class="btn ask-yes" data-yes>${esc(a.save)}</button></div></div>`;
    const $ = q => d.querySelector(q), big = $('.ava.huge'), cv = $('canvas'), zoom = $('.ava-zoom input'), file = $('[type="file"]'), err = $('.acc-err');
    const show = () => {
      big.hidden = !!crop; cv.hidden = !crop; $('.ava-zoom').hidden = !crop;
      big.style.background = AV.COLORS[st.c]; big.innerHTML = AV.inner(st, esc(initial()));
      $('[data-rm]').hidden = !(crop || st.p);
      d.querySelectorAll('[data-c]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.c === st.c)));
      d.querySelectorAll('[data-i]').forEach(b => b.setAttribute('aria-pressed', String(!crop && !st.p && b.dataset.i === st.i)));
    };
    /* кадрирование: фото всегда закрывает весь круг, двигаем и приближаем; вокруг круга видно, что обрежется */
    const draw = () => {
      const { img } = crop, k = crop.base * crop.z, w = img.naturalWidth * k, h = img.naturalHeight * k;
      crop.x = Math.min(0, Math.max(SIZE - w, crop.x)); crop.y = Math.min(0, Math.max(SIZE - h, crop.y));
      const g = cv.getContext('2d'), m = VIEW / 2;
      g.fillStyle = '#0b0c0e'; g.fillRect(0, 0, VIEW, VIEW);
      paint(g, PAD, w, h);
      g.beginPath(); g.rect(0, 0, VIEW, VIEW); g.arc(m, m, SIZE / 2, 0, Math.PI * 2);
      g.fillStyle = 'rgba(0, 0, 0, .62)'; g.fill('evenodd');
      g.beginPath(); g.arc(m, m, SIZE / 2, 0, Math.PI * 2);
      g.strokeStyle = 'rgba(255, 255, 255, .85)'; g.lineWidth = 2; g.stroke();
    };
    /* фото на белой подложке (для прозрачных PNG); at — отступ квадрата кадра от края холста */
    const paint = (g, at, w, h) => {
      g.fillStyle = '#fff'; g.fillRect(at + crop.x, at + crop.y, w, h); g.imageSmoothingQuality = 'high';
      g.drawImage(crop.img, at + crop.x, at + crop.y, w, h);
    };
    /* в базу идёт только квадрат вокруг круга, без затемнения */
    const cut = q => {
      const out = document.createElement('canvas'), k = crop.base * crop.z;
      out.width = out.height = SIZE;
      paint(out.getContext('2d'), 0, crop.img.naturalWidth * k, crop.img.naturalHeight * k);
      return out.toDataURL('image/jpeg', q);
    };
    const setZoom = z => {
      z = Math.min(4, Math.max(1, z));
      const f = z / crop.z, m = SIZE / 2;
      crop.x = m - (m - crop.x) * f; crop.y = m - (m - crop.y) * f; crop.z = z; zoom.value = z; draw();
    };
    const open = f => {
      const url = URL.createObjectURL(f), img = new Image();
      const bad = () => { URL.revokeObjectURL(url); err.textContent = a.avaBadFile; };
      img.onload = () => {
        if (!img.naturalWidth || !img.naturalHeight) return bad();
        URL.revokeObjectURL(url);
        const base = SIZE / Math.min(img.naturalWidth, img.naturalHeight);
        crop = { img, base, z: 1, x: (SIZE - img.naturalWidth * base) / 2, y: (SIZE - img.naturalHeight * base) / 2 };
        zoom.value = 1; show(); draw();
      };
      img.onerror = bad; img.src = url;
    };
    file.addEventListener('change', () => { err.textContent = ''; if (file.files[0]) open(file.files[0]); file.value = ''; });
    zoom.addEventListener('input', () => { if (crop) setZoom(+zoom.value); });
    cv.addEventListener('wheel', e => { if (!crop) return; e.preventDefault(); setZoom(crop.z * (e.deltaY < 0 ? 1.08 : 1 / 1.08)); }, { passive: false });
    const move = (dx, dy) => { crop.x += dx; crop.y += dy; draw(); };
    cv.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); });
    cv.addEventListener('pointermove', e => { if (!drag || !crop) return; const k = VIEW / cv.clientWidth; move((e.clientX - drag[0]) * k, (e.clientY - drag[1]) * k); drag = [e.clientX, e.clientY]; });
    cv.addEventListener('pointerup', () => { drag = null; });
    cv.addEventListener('pointercancel', () => { drag = null; });
    cv.addEventListener('keydown', e => {
      const m = { ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8] }[e.key];
      if (m && crop) { e.preventDefault(); e.stopPropagation(); move(...m); }
    });
    const gone = () => d.close();
    d.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      err.textContent = '';
      if (b.hasAttribute('data-up')) file.click();
      else if (b.hasAttribute('data-rm')) { crop = null; st.p = ''; show(); }
      else if (b.dataset.c) { st.c = b.dataset.c; st.p = ''; crop = null; show(); }
      else if (b.dataset.i != null) { st.i = b.dataset.i; st.p = ''; crop = null; show(); }
      else if (b.hasAttribute('data-rnd')) { const other = (list, now) => { const rest = list.filter(k => k !== now); return rest[Math.floor(Math.random() * rest.length)]; }; st.i = other(AV.PICKS, st.i); st.c = other(Object.keys(AV.COLORS), st.c); st.p = ''; crop = null; show();
        /* кубик подпрыгивает и прокручивается */
        b.firstElementChild.animate([{ transform: 'none' }, { transform: 'translateY(-6px) rotate(180deg) scale(1.15)', offset: .5 }, { transform: 'rotate(360deg)' }], { duration: 450, easing: 'ease-in-out' }); }
      else if (b.hasAttribute('data-no')) d.close();
      else if (b.hasAttribute('data-yes')) {
        if (crop) { st.p = cut(0.85); if (st.p.length > 120000) st.p = cut(0.65); }
        const next = AV.clean(st);
        /* ответа сервера не ждём: без сети изменение уйдёт позже */
        savedToast(ACC.api.setAvatar(next), () => {});
        ACC.data = { ...ACC.data, avatar: next };
        d.close(); renderHeader(); if (isAccPage()) renderAccount();
        const again = app.querySelector('.ava-btn'); if (again) again.focus({ preventScroll: true });
      }
    });
    d.addEventListener('close', () => { window.removeEventListener('hashchange', gone); d.remove(); });
    window.addEventListener('hashchange', gone);
    show();
    document.body.appendChild(d);
    d.showModal();
  }
  function onAccount(user, data) {
    const was = ACC.user, before = [...FAV].sort().join(), first = !ACC.ready, bodyBefore = bodyKey(), avaBefore = avaKey();
    ACC.ready = true; ACC.user = user; ACC.data = data;
    if (user && data) { FAV.clear(); data.fav.forEach(id => byId[id] && FAV.add(id)); }
    if (user && earlyFav.size) {
      earlyFav.forEach((on, id) => { on ? FAV.add(id) : FAV.delete(id); ACC.api.setFav(id, on).catch(() => toast(T().acc.saveErr)); });
      store.set('exerfly-fav', JSON.stringify(favBefore));
    }
    earlyFav.clear();
    if (!user) { FAV.clear(); localFav().forEach(id => FAV.add(id)); if (was) ACC.mode = 'in'; }
    if (PROG) PROG.onAccount();
    const favChanged = before !== [...FAV].sort().join();
    const userChanged = !!was !== !!user || (was && user && (was.uid !== user.uid || was.name !== user.name));
    if (userChanged) {
      renderHeader();
      if (user && !was && isAccPage() && ACC.busy) { toast(T().acc.signedIn); ACC.hello = Date.now(); requestAnimationFrame(helloSparks); }
    }
    const avaChanged = avaBefore !== avaKey();
    if (avaChanged && !userChanged) renderHeader();
    if (isAccPage()) { if (first || userChanged || favChanged || avaChanged || bodyBefore !== bodyKey()) { ACC.err = ''; keepTyped(renderAccount); } }
    else if (favChanged) {
      if (onCatalog && document.getElementById('results')) refresh();
      else { const fb = app.querySelector('.fav-big'); if (fb && byId[fb.dataset.v]) fb.outerHTML = favBtn(byId[fb.dataset.v], 'fav-big'); }
    }
  }
  function connectAccount() {
    if (ACC.api || !window.EXERFLY_ACCOUNT) return;
    ACC.api = window.EXERFLY_ACCOUNT;
    ACC.api.onChange(onAccount);
    if (isAccPage()) renderAccount();
  }
  window.addEventListener('exerfly-account-ready', connectAccount);
  window.addEventListener('exerfly-account-failed', () => { ACC.failed = true; if (PROG) PROG.onAccount(); if (isAccPage()) renderAccount(); });
  connectAccount();

  /* ---------- роутер ---------- */
  let catalogScroll = 0, onCatalog = true, firstRoute = true;
  /* нижняя панель (телефон): на странице упражнения уезжает при прокрутке вниз, возвращается при прокрутке вверх */
  const tabbarEl = document.getElementById('tabbar');
  let tbLastY = window.scrollY;
  /* при нажатии на вкладку её значок коротко двигается (гантель «поднимается») */
  tabbarEl.addEventListener('click', e => {
    const a = e.target.closest('a.tab'); if (!a) return;
    a.classList.remove('go'); void a.offsetWidth; a.classList.add('go');
  });
  window.addEventListener('scroll', () => {
    const y = window.scrollY, dy = y - tbLastY;
    /* в самом низу панель всегда видна, иначе под футером остаётся пустое место под неё */
    const atEnd = y + window.innerHeight >= document.documentElement.scrollHeight - 8;
    if (!atEnd && Math.abs(dy) < 6) return;
    tbLastY = y;
    const away = !atEnd && !!app.querySelector('.stage') && dy > 0 && y > 60;
    tabbarEl.classList.toggle('away', away);
  }, { passive: true });
  function route(keepScroll) {
    tabbarEl.classList.remove('away'); tbLastY = window.scrollY;
    const id = hashId();
    PROG.leave();
    /* ушли из каталога с открытыми фильтрами (кнопка «Назад» на телефоне) — закрываем их, иначе новая страница не прокручивается */
    if (id && (id === 'account' || PROG.handles(id) || byId[id])) { S.panel = false; sheetOpen = false; document.documentElement.classList.remove('sheet-open'); }
    /* неизвестный адрес — показываем каталог и убираем его из строки, иначе кнопки каталога не работают */
    else if (id) history.replaceState(history.state, '', location.pathname + location.search);
    if (id === 'account') {
      if (keepScroll !== true) { ACC.mode = 'in'; ACC.err = ''; ACC.sent = ''; }
      if (onCatalog) catalogScroll = window.scrollY;
      onCatalog = false; renderAccount();
      if (keepScroll !== true) window.scrollTo(0, 0);
    } else if (PROG.handles(id)) {
      if (onCatalog) catalogScroll = window.scrollY;
      onCatalog = false; PROG.render();
      if (keepScroll !== true) window.scrollTo(0, 0);
    } else if (id && byId[id]) {
      if (onCatalog) catalogScroll = window.scrollY;
      onCatalog = false; renderDetail(byId[id]);
      if (keepScroll !== true) window.scrollTo(0, 0);
    } else {
      const y = keepScroll === true ? window.scrollY : catalogScroll;
      onCatalog = true; renderCatalog(); window.scrollTo(0, y);
    }
    syncNav();
    // после перехода переносим фокус на заголовок, чтобы экранный диктор прочитал новую страницу
    if (!firstRoute && keepScroll !== true) { const h = app.querySelector('h1'); if (h) h.focus({ preventScroll: true }); }
    firstRoute = false;
  }
  window.addEventListener('hashchange', () => route());
  // логотип: сброс всех фильтров и поиска + главная страница сверху
  document.getElementById('logo-link').addEventListener('click', e => {
    e.preventDefault();
    const mark = e.currentTarget.querySelector('.logo-mark');
    mark.classList.remove('flap'); void mark.getBoundingClientRect(); mark.classList.add('flap');   // повторный клик — взмах заново
    Object.assign(S, { q: '', group: null, only3d: false, panel: false, tbCollapsed: null, favOnly: false });
    S.muscles.clear(); S.equipment.clear(); S.levels.clear();
    catalogScroll = 0;
    if (location.hash.slice(1)) location.hash = '';               // hashchange → route() → каталог
    else { renderCatalog(); window.scrollTo(0, 0); }
  });
  PROG = window.EXERFLY_PROGRAMS({ D, S, ACC, app, byId, esc, T, L, exText, bodyMap, levelHTML, plural, fmtRest, store, toast, MODELS, camMax, norm, fill, noFocusFrame });
  renderHeader();
  route();

  /* ---------- прогрев 3D ----------
     Невидимый model-viewer заранее загружает модель, собирает шейдеры и загружает текстуры в видеокарту,
     пока человек смотрит каталог. Потом страница упражнения берёт всё готовое — без подвисания при открытии. */
  let warmEl = null;
  function warm3d() {
    if (!window.customElements || !customElements.get('model-viewer')) return;
    if (!warmEl) {
      warmEl = document.createElement('model-viewer');
      warmEl.setAttribute('loading', 'eager'); warmEl.setAttribute('reveal', 'auto');
      warmEl.setAttribute('aria-hidden', 'true'); warmEl.tabIndex = -1;
      warmEl.style.cssText = 'position:fixed;right:0;bottom:0;width:2px;height:2px;opacity:0;pointer-events:none;z-index:-1';
      document.body.appendChild(warmEl);
    }
    if (warmEl.getAttribute('src') !== MODELS[S.who]) warmEl.setAttribute('src', MODELS[S.who]);
  }
  const idle = window.requestIdleCallback || (f => setTimeout(f, 1200));
  if (window.customElements) customElements.whenDefined('model-viewer').then(() => idle(warm3d, { timeout: 3000 }));
  window.addEventListener('exerfly-who', warm3d);
})();

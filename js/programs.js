/* Exerfly — программы тренировок: готовые, недельные планы, свои, режим «в зале» и история.
   Подключается ДО js/app.js; app.js передаёт сюда свои помощники и вызывает render() на адресах:
   #programs, #program/<id>, #plan/<id>, #edit/<new | u-id | copy-id>, #workout, #history.
   Тексты — ui.prog в js/lang. Свои программы: users/{uid}/presets, история: users/{uid}/log, план: поле plan в users/{uid}.
   Без входа история и план лежат в браузере; незавершённая тренировка — всегда в браузере (не теряется при перезагрузке). */

/* готовые тренировки: [упражнение, подходы, повторы (секунды у планки, null — до отказа), отдых в секундах] */
EXERFLY.WORKOUTS = [
  { id: 'start-a', level: 1, items: [['leg-press', 3, 12, 90], ['lat-pulldown', 3, 12, 90], ['pushup', 3, 10, 60], ['kettlebell-deadlift', 3, 12, 60], ['lateral-raise', 2, 15, 60], ['plank', 3, 30, 45]] },
  { id: 'start-b', level: 1, items: [['lunge', 3, 10, 60], ['dumbbell-row', 3, 12, 60], ['dumbbell-fly', 3, 12, 60], ['back-extension', 3, 12, 60], ['face-pull', 3, 15, 60], ['crunch', 3, 15, 45]] },
  { id: 'home', level: 1, items: [['squat', 3, 20, 60], ['pushup', 3, 10, 60], ['lunge', 3, 12, 60], ['plank', 3, 30, 45], ['crunch', 3, 15, 45], ['bicycle-crunch', 3, 15, 45]] },
  { id: 'core', level: 1, items: [['plank', 3, 40, 45], ['crunch', 3, 20, 45], ['bicycle-crunch', 3, 20, 45]] },
  { id: 'full-bar', level: 2, items: [['back-squat', 3, 8, 150], ['bench-press', 3, 8, 150], ['barbell-row', 3, 10, 120], ['romanian-deadlift', 3, 10, 90], ['overhead-press', 3, 8, 120], ['plank', 3, 45, 45]] },
  { id: 'legs', level: 2, items: [['back-squat', 4, 8, 150], ['romanian-deadlift', 3, 10, 90], ['leg-press', 3, 12, 90], ['lunge', 3, 10, 60], ['calf-raise', 4, 15, 45]] },
  { id: 'glutes', level: 2, items: [['hip-thrust', 4, 10, 90], ['bulgarian-split-squat', 3, 10, 90], ['romanian-deadlift', 3, 10, 90], ['kettlebell-deadlift', 3, 15, 60], ['back-extension', 3, 15, 60]] },
  { id: 'upper', level: 2, items: [['bench-press', 4, 8, 150], ['barbell-row', 4, 8, 120], ['overhead-press', 3, 8, 120], ['lat-pulldown', 3, 10, 90], ['hammer-curl', 3, 12, 60], ['triceps-pushdown', 3, 12, 60]] },
  { id: 'push', level: 2, items: [['bench-press', 4, 8, 150], ['incline-dumbbell-press', 3, 10, 90], ['overhead-press', 3, 8, 120], ['lateral-raise', 3, 15, 60], ['triceps-pushdown', 3, 12, 60]] },
  { id: 'pull', level: 2, items: [['pullup', 3, null, 120], ['barbell-row', 3, 10, 120], ['lat-pulldown', 3, 12, 90], ['face-pull', 3, 15, 60], ['barbell-curl', 3, 10, 60], ['hammer-curl', 3, 12, 60]] },
  { id: 'arms', level: 2, items: [['barbell-curl', 3, 10, 60], ['skull-crusher', 3, 10, 60], ['hammer-curl', 3, 12, 60], ['triceps-pushdown', 3, 12, 60], ['dumbbell-curl', 2, 12, 60]] }
].map(w => ({ ...w, items: w.items.map(([ex, sets, reps, rest]) => ({ ex, sets, reps, rest })) }));

/* недельные планы: тренировки идут по кругу, week — сколько раз в неделю */
EXERFLY.PLANS = [
  { id: 'plan-full', level: 1, week: 3, days: ['start-a', 'start-b'] },
  { id: 'plan-home', level: 1, week: 3, days: ['home', 'core'] },
  { id: 'plan-ppl', level: 2, week: 3, days: ['push', 'pull', 'legs'] },
  { id: 'plan-ul', level: 2, week: 4, days: ['upper', 'legs', 'upper', 'glutes'] }
];

window.EXERFLY_PROGRAMS = function (C) {
  const { D, S, ACC, app, byId, esc, T, L, exText, bodyMap, levelHTML, plural, fmtRest, store, toast, MODELS, camMax, norm, fill, noFocusFrame } = C;
  const P = () => T().prog;
  const dict = list => Object.assign(Object.create(null), Object.fromEntries(list.map(x => [x.id, x])));
  const ready = dict(D.WORKOUTS), plans = dict(D.PLANS);
  const json = (k, def) => { try { const v = JSON.parse(store.get(k) || 'null'); return v == null ? def : v; } catch (e) { return def; } };
  const put = (k, v) => store.set(k, JSON.stringify(v));
  const route = () => { const h = location.hash.slice(1); try { return decodeURIComponent(h); } catch (e) { return h; } };
  const handles = id => /^(programs|workout|history)$|^(program|plan|edit)\//.test(id);
  const go = h => { if (route() === h) render(); else location.hash = h; };
  const num = v => { const n = parseFloat(String(v).replace(',', '.')); return isFinite(n) && n >= 0 ? n : null; };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const fmtNum = n => new Intl.NumberFormat(L().locale, { maximumFractionDigits: 2, useGrouping: false }).format(n);

  /* ---------- данные ---------- */
  /* presets и log приходят из аккаунта; ready — первый ответ уже был */
  const DATA = { uid: null, presets: [], log: [], ready: false, error: false, fresh: false };
  let connected = false;
  const uid = () => (ACC.user ? ACC.user.uid : null);
  const cleanItems = items => (Array.isArray(items) ? items : []).filter(i => i && byId[i.ex]).map(i => ({
    ex: i.ex, sets: clamp(Math.round(+i.sets) || 3, 1, 10), reps: i.reps == null ? null : clamp(Math.round(+i.reps) || 1, 1, 300), rest: clamp(Math.round(+i.rest) || 0, 0, 600)
  }));
  const localLog = () => { const l = json('exerfly-log', []); return Array.isArray(l) ? l : []; };
  /* история: из аккаунта + то, что ещё не ушло в него с этого устройства; без входа — только записи без аккаунта */
  function history() {
    const u = uid(), mine = localLog().filter(e => (e.uid || null) === u);
    const seen = new Set(), all = [...(u ? DATA.log : []), ...mine].filter(e => e && e.id && Array.isArray(e.items) && !seen.has(e.id) && seen.add(e.id));
    return all.sort((a, b) => b.finishedAt - a.finishedAt);
  }
  const lastSets = ex => { for (const e of history()) { const i = e.items.find(x => x.ex === ex && x.sets && x.sets.length); if (i) return i.sets; } return []; };
  const curPlan = () => {
    const p = uid() ? ACC.data && ACC.data.plan : json('exerfly-plan', null);
    return p && plans[p.id] ? { id: p.id, next: (+p.next || 0) % plans[p.id].days.length } : null;
  };
  function setPlan(p) {
    if (uid() && ACC.api) { if (ACC.data) ACC.data.plan = p; ACC.api.setPlan(p).catch(() => toast(T().acc.saveErr)); }
    else put('exerfly-plan', p);
  }
  function getProg(id) {
    if (ready[id]) return { ...ready[id], name: P().names[id][0], desc: P().names[id][1] };
    if (id.startsWith('u-')) { const p = DATA.presets.find(x => 'u-' + x.id === id); if (p) return { id, own: true, name: p.name, desc: String(p.desc || '').slice(0, 140), items: cleanItems(p.items) }; }
    return null;
  }
  const logName = e => (P().names[e.ref] ? P().names[e.ref][0] : e.name || '');
  /* записи браузера → в аккаунт: свои, не ушедшие без интернета, — всегда; сделанные без входа — только если история аккаунта пустая */
  function pushLocal() {
    const u = uid(); if (!u || !DATA.ready || DATA.error) return;
    const all = localLog(), send = all.filter(e => e.uid === u || (!e.uid && DATA.fresh && !DATA.log.length));
    if (!send.length) return;
    const ids = new Set(send.map(e => e.id));
    Promise.all(send.map(e => ACC.api.addLog({ ...e, uid: u })))
      .then(() => put('exerfly-log', localLog().filter(e => !ids.has(e.id)))).catch(() => {});
  }
  function connect() {
    if (connected || !ACC.api || !ACC.api.onTraining) return;
    connected = true;
    ACC.api.onTraining(d => {
      const before = JSON.stringify([DATA.uid, DATA.ready, DATA.error, DATA.presets, DATA.log]);
      Object.assign(DATA, d);
      pushLocal();
      if (before !== JSON.stringify([DATA.uid, DATA.ready, DATA.error, DATA.presets, DATA.log])) refresh();
    });
  }
  /* пришли данные или сменился аккаунт: перерисовываем, но не трогаем открытую тренировку и начатую правку */
  function refresh() {
    const id = route();
    if (!handles(id) || (id === 'workout' && (WO || summary)) || (id.startsWith('edit/') && draft && draft.key === id && uid())) return;
    render(true);
  }
  let planSeen = '';
  function onAccount() {
    if (ACC.ready) store.set('exerfly-uid', uid() || '');
    if (handles(route())) connect();
    const k = [uid(), ACC.ready, JSON.stringify(curPlan())].join();
    if (k !== planSeen) { planSeen = k; refresh(); }
  }

  /* ---------- общие кусочки ---------- */
  const thumb = id => `<img class="p-thumb" src="img/ex/${id}-${S.who}.webp" alt="" width="480" height="360" loading="lazy">`;
  const unit = ex => (ex.repsType === 'sec' ? T().sec : ex.repsType === 'min' ? T().min : '');
  const fmtTarget = i => { const ex = byId[i.ex]; return `${i.sets} × ${i.reps == null ? T().max : i.reps + (unit(ex) ? ' ' + unit(ex) : '')}${ex.repsType === 'perSide' ? ' ' + T().perSide : ''}`; };
  const minutes = items => {
    const s = items.reduce((a, i) => {
      const ex = byId[i.ex], r = i.reps == null ? 10 : i.reps;
      const work = ex.repsType === 'min' ? r * 60 : ex.repsType === 'sec' ? r : r * 4 * (ex.repsType === 'perSide' ? 2 : 1);
      return a + i.sets * (work + i.rest) + 60;
    }, 0);
    return Math.max(5, Math.round(s / 300) * 5);
  };
  const muscles = items => {
    const pri = new Set(), sec = new Set();
    items.forEach(i => { byId[i.ex].muscles.primary.forEach(m => pri.add(m)); byId[i.ex].muscles.secondary.forEach(m => sec.add(m)); });
    return [[...pri], [...sec]];
  };
  const meta = items => `${items.length} ${plural(items.length, T().count)} · ${fill(P().approx, { n: minutes(items) })}`;
  const crumbs = (href, text) => `<nav class="crumbs" aria-label="${esc(T().breadcrumbs)}"><a class="back" href="${href}"><span aria-hidden="true">←</span> ${esc(text)}</a></nav>`;
  const page = html => { app.innerHTML = `<div class="wrap prog">${html}</div>`; };
  const title = s => { document.title = s + ' · Exerfly'; };
  /* окно с вопросом: buttons — [значение, текст, класс]; закрытие мимо или Esc — null */
  function ask(head, text, buttons) {
    return new Promise(done => {
      const d = document.createElement('dialog'); let val = null;
      d.className = 'ask'; d.setAttribute('aria-labelledby', 'p-ask');
      d.innerHTML = `<div class="ask-box"><h2 id="p-ask">${esc(head)}</h2>${text ? `<p class="p-ask-txt">${esc(text)}</p>` : ''}
        <div class="ask-btns p-ask-btns">${buttons.map(([v, x, cls], i) => `<button type="button" class="btn ${cls || ''}" value="${v}"${i ? '' : ' autofocus'}>${esc(x)}</button>`).join('')}</div></div>`;
      const gone = () => d.close();
      d.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { val = b.value; d.close(); } else if (e.target === d) d.close(); });
      d.addEventListener('close', () => { removeEventListener('hashchange', gone); d.remove(); done(val); });
      addEventListener('hashchange', gone);
      document.body.appendChild(d); d.showModal();
    });
  }

  /* ---------- список программ ---------- */
  function card(p) {
    const [a, b] = muscles(p.items);
    return `<li><a class="p-card" href="#program/${esc(p.id)}">
      <div class="p-card-txt"><h3>${esc(p.name)}</h3>${p.desc ? `<p>${esc(p.desc)}</p>` : ''}
        <div class="p-card-foot"><span class="p-cnt">${p.items.length} ${esc(plural(p.items.length, T().count))}</span><span>${esc(fill(P().approx, { n: minutes(p.items) }))}</span>${p.level ? levelHTML(p.level) : ''}</div></div>
      <div class="p-map">${bodyMap(a, b, { labels: false })}</div><i class="p-ring" aria-hidden="true"></i></a></li>`;
  }
  function planCard(p) {
    const n = P().names[p.id], cur = curPlan(), on = cur && cur.id === p.id;
    return `<li><a class="p-card plan${on ? ' on' : ''}" href="#plan/${p.id}">
      <div class="p-card-txt">${on ? `<span class="chip hot p-tag">${esc(P().planOn)}</span>` : ''}<h3>${esc(n[0])}</h3><p>${esc(n[1])}</p>
        <ol class="p-days">${p.days.map((d, i) => `<li${on && cur.next === i ? ' class="next"' : ''}>${esc(P().names[d][0])}</li>`).join('')}</ol>
        <div class="p-card-foot"><span>${esc(P().week[p.week])}</span>${levelHTML(p.level)}</div></div><i class="p-ring" aria-hidden="true"></i></a></li>`;
  }
  function banner() {
    const t = P(), cur = curPlan();
    if (WO) return `<section class="p-banner"><div><p class="eyebrow">${esc(t.activeTitle)}</p><h2>${esc(logName(WO))}</h2><p>${esc(fill(t.left, count(WO)))}</p></div>
      <a class="btn p-go" href="#workout">${esc(t.resume)}</a></section>`;
    if (!cur) return '';
    const day = plans[cur.id].days[cur.next];
    return `<section class="p-banner"><div><p class="eyebrow">${esc(t.next)}</p><h2>${esc(t.names[day][0])}</h2><p>${esc(t.names[cur.id][0])} · ${esc(fill(t.day, { n: cur.next + 1 }))}</p></div>
      <button type="button" class="btn p-go" data-p="start" data-v="${day}" data-plan="${cur.id}" data-day="${cur.next}">${esc(t.start)}</button></section>`;
  }
  function mineHTML() {
    const t = P();
    if (!ACC.ready && !ACC.failed) return `<p class="acc-msg acc-wait">${esc(T().acc.loading)}</p>`;
    if (!uid()) return `<div class="p-empty"><p>${esc(ACC.failed && !ACC.api ? T().acc.failed : t.mineGuest)}</p>${ACC.api ? `<a class="btn" href="#account">${esc(T().acc.signIn)}</a>` : ''}</div>`;
    if (DATA.error) return `<div class="p-empty"><p>${esc(T().acc.failed)}</p></div>`;
    if (!DATA.ready || DATA.uid !== uid()) return `<p class="acc-msg acc-wait">${esc(T().acc.loading)}</p>`;
    const own = DATA.presets.map(p => getProg('u-' + p.id)).filter(p => p.items.length);
    return own.length ? `<ul class="p-grid">${own.map(card).join('')}</ul>` : `<div class="p-empty"><p>${esc(t.mineEmpty)}</p></div>`;
  }
  function renderList() {
    const t = P(); title(t.title);
    page(`<header class="acc-head p-head"><h1 tabindex="-1">${esc(t.title)}</h1><p class="lead">${esc(t.lead)}</p><a class="btn p-hist" href="#history">${esc(t.history)}</a></header>
      ${banner()}
      <section class="p-sec" aria-labelledby="p-mine"><div class="group-head p-sec-head"><h2 id="p-mine">${esc(t.mine)}</h2>${uid() ? `<a class="btn" href="#edit/new">+ ${esc(t.create)}</a>` : ''}</div>${mineHTML()}</section>
      <section class="p-sec" aria-labelledby="p-ready"><div class="group-head"><h2 id="p-ready">${esc(t.ready)}</h2><span class="n">${D.WORKOUTS.length}</span></div><ul class="p-grid">${D.WORKOUTS.map(w => card(getProg(w.id))).join('')}</ul></section>
      <section class="p-sec" aria-labelledby="p-plans"><div class="group-head"><h2 id="p-plans">${esc(t.plans)}</h2><span class="n">${D.PLANS.length}</span></div><ul class="p-grid">${D.PLANS.map(planCard).join('')}</ul></section>`);
  }
  function missing(waiting) {
    title(P().title);
    page(crumbs('#programs', P().all) + (waiting ? `<p class="acc-msg acc-wait p-wait">${esc(T().acc.loading)}</p>` : `<div class="empty p-wait"><h2 tabindex="-1">${esc(P().notFound)}</h2></div>`));
  }
  /* своя программа могла ещё не загрузиться — тогда ждём, а не пишем «не найдена» */
  const waitingFor = id => id.includes('u-') && !ACC.failed && (!ACC.ready || (uid() && !DATA.error && (!DATA.ready || DATA.uid !== uid())));

  function renderProgram(id) {
    const p = getProg(id), t = P(); if (!p) return missing(waitingFor(id));
    title(p.name); const [a, b] = muscles(p.items);
    page(`${crumbs('#programs', t.all)}
      <header class="ex-head"><h1 tabindex="-1">${esc(p.name)}</h1>${p.desc ? `<p class="lead">${esc(p.desc)}</p>` : ''}
        <div class="p-meta"><span>${esc(meta(p.items))}</span>${p.level ? levelHTML(p.level) : ''}</div>
        <div class="p-actions"><button type="button" class="btn p-go" data-p="start" data-v="${esc(id)}">${esc(t.start)}</button>
          ${p.own ? `<a class="btn" href="#edit/${esc(id)}">${esc(t.edit)}</a><button type="button" class="btn" data-p="del" data-v="${esc(id)}">${esc(t.del)}</button>` : `<a class="btn" href="#edit/copy-${esc(id)}">${esc(t.copy)}</a>`}</div></header>
      <div class="p-two"><ol class="p-items">${p.items.map(i => `<li><a class="p-item" href="#${i.ex}">${thumb(i.ex)}<span class="p-item-txt"><b>${esc(exText(byId[i.ex]).name)}</b><span>${esc(fmtTarget(i))}</span><small>${esc(T().rest)}: ${esc(fmtRest(i.rest))}</small></span></a></li>`).join('')}</ol>
        <aside class="box p-side"><h2>${esc(T().muscles)}</h2>${bodyMap(a, b)}</aside></div>`);
  }
  function renderPlan(id) {
    const p = plans[id], t = P(); if (!p) return missing();
    const n = t.names[id], cur = curPlan(), on = cur && cur.id === id; title(n[0]);
    page(`${crumbs('#programs', t.all)}
      <header class="ex-head"><h1 tabindex="-1">${esc(n[0])}</h1><p class="lead">${esc(n[1])}</p><div class="p-meta"><span>${esc(t.week[p.week])}</span>${levelHTML(p.level)}</div>
        <div class="p-actions">${on ? `<button type="button" class="btn" data-p="plan-off">${esc(t.planOff)}</button>` : `<button type="button" class="btn p-go" data-p="plan-on" data-v="${id}">${esc(t.planPick)}</button>`}</div>
        <p class="p-note">${esc(t.planHint)}</p></header>
      <ol class="p-plan">${p.days.map((d, i) => { const w = getProg(d), nx = on && cur.next === i; return `<li class="box${nx ? ' next' : ''}"><p class="eyebrow">${esc(fill(t.day, { n: i + 1 }))}${nx ? ' · ' + esc(t.next) : ''}</p>
        <h2><a href="#program/${d}">${esc(w.name)}</a></h2><ul>${w.items.map(x => `<li><span>${esc(exText(byId[x.ex]).name)}</span><span>${esc(fmtTarget(x))}</span></li>`).join('')}</ul>
        <button type="button" class="btn${nx ? ' p-go' : ''}" data-p="start" data-v="${d}" ${on ? `data-plan="${id}" data-day="${i}"` : ''}>${esc(t.start)}</button></li>`; }).join('')}</ol>`);
  }

  /* ---------- редактор своей программы ---------- */
  let draft = null;
  const newItem = id => { const ex = byId[id], hi = s => +(String(s).match(/\d+/g) || [0]).pop(); return { ex: id, sets: hi(ex.sets) || 3, reps: ex.repsType === 'max' ? null : hi(ex.reps) || 10, rest: Array.isArray(ex.rest) ? ex.rest[0] : ex.rest || 0 }; };
  const repsLabel = ex => (ex.repsType === 'sec' ? P().secs : ex.repsType === 'min' ? P().mins : T().reps);
  function renderEdit(key) {
    const t = P(), what = key.slice(5);
    if (!uid()) {
      title(t.create);
      if (!ACC.ready && !ACC.failed) return missing(true);
      page(crumbs('#programs', t.all) + `<div class="empty p-wait"><h2 tabindex="-1">${esc(t.create)}</h2><p>${esc(ACC.failed && !ACC.api ? T().acc.failed : t.mineGuest)}</p>${ACC.api ? `<a class="btn" href="#account">${esc(T().acc.signIn)}</a>` : ''}</div>`); return;
    }
    if (!draft || draft.key !== key) {
      if (what === 'new') draft = { key, id: null, name: '', desc: '', items: [] };
      else {
        const copy = what.startsWith('copy-'), p = getProg(copy ? what.slice(5) : what);
        if (!p) return missing(waitingFor(what));
        draft = { key, id: copy ? null : what.slice(2), name: copy ? fill(t.copyName, { name: p.name }).slice(0, 60) : p.name, desc: p.desc || '', items: p.items.map(i => ({ ...i })) };
      }
    }
    title(draft.id ? t.edit : t.create);
    page(`${crumbs(draft.id ? '#program/u-' + draft.id : '#programs', draft.id ? draft.name : t.all)}
      <header class="ex-head"><h1 tabindex="-1">${esc(draft.id ? t.edit : t.create)}</h1></header>
      <form id="p-form" class="p-form" novalidate>
        <label class="fld"><span>${esc(t.name)}</span><input name="pname" maxlength="60" autocomplete="off" placeholder="${esc(t.namePh)}" value="${esc(draft.name)}"></label>
        <label class="fld"><span>${esc(t.descLabel)}</span><textarea name="pdesc" rows="2" maxlength="140" placeholder="${esc(t.descPh)}">${esc(draft.desc)}</textarea></label>
        <ol class="p-edit" id="p-edit"></ol>
        <button type="button" class="btn p-add" data-p="add">+ ${esc(t.add)}</button>
        <p class="acc-err" id="p-err" role="alert"></p>
        <div class="p-save"><span id="p-sum"></span><button type="button" class="btn" data-p="cancel">${esc(T().acc.outNo)}</button><button type="submit" class="btn p-go">${esc(T().acc.save)}</button></div>
      </form>`);
    editItems();
  }
  function editItems() {
    const t = P(), box = document.getElementById('p-edit'); if (!box) return;
    const last = draft.items.length - 1;
    const f = (i, k, label, v, min, max, step, ph) => `<label><span>${esc(label)}</span><input type="number" inputmode="numeric" data-i="${i}" data-k="${k}" min="${min}" max="${max}" step="${step}" value="${v == null ? '' : v}" ${ph ? `placeholder="${esc(ph)}"` : ''}></label>`;
    box.innerHTML = draft.items.map((it, i) => { const ex = byId[it.ex], nm = exText(ex).name; return `<li class="box">
      <div class="p-e-head"><button type="button" class="p-drag" data-i="${i}" aria-label="${esc(t.drag)}: ${esc(nm)}" title="${esc(t.drag)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M5 12h14M5 17h14"/></svg></button>${thumb(it.ex)}<b>${esc(nm)}</b><span class="p-e-btns">
        <button type="button" class="p-mv" data-p="up" data-i="${i}" ${i ? '' : 'disabled'} aria-label="${esc(t.up)}: ${esc(nm)}" title="${esc(t.up)}">↑</button>
        <button type="button" class="p-mv" data-p="down" data-i="${i}" ${i < last ? '' : 'disabled'} aria-label="${esc(t.down)}: ${esc(nm)}" title="${esc(t.down)}">↓</button>
        <button type="button" data-p="rm" data-i="${i}" aria-label="${esc(t.remove)}: ${esc(nm)}" title="${esc(t.remove)}">×</button></span></div>
      <div class="p-e-nums">${f(i, 'sets', T().sets, it.sets, 1, 10, 1)}${f(i, 'reps', repsLabel(ex), it.reps, 1, 300, 1, ex.repsType === 'max' ? T().max : '')}${f(i, 'rest', t.restSec, it.rest, 0, 600, 5)}</div></li>`; }).join('');
    editSum();
  }
  const editSum = () => { const el = document.getElementById('p-sum'); if (el) el.textContent = draft.items.length ? meta(cleanItems(draft.items)) : ''; };
  /* перетаскивание упражнений за три полоски: мышью, пальцем или стрелками с клавиатуры */
  let drag = null;
  function moveItem(from, to) {
    if (to === from || to < 0 || to >= draft.items.length) return;
    draft.items.splice(to, 0, draft.items.splice(from, 1)[0]); editItems();
    const h = app.querySelector(`.p-drag[data-i="${to}"]`); if (h) h.focus({ preventScroll: true });
  }
  function dragMove() {
    const { li, lis, from } = drag, last = lis[lis.length - 1];
    const dy = Math.max(lis[0].offsetTop - li.offsetTop, Math.min(last.offsetTop + last.offsetHeight - li.offsetTop - li.offsetHeight, drag.y + scrollY - drag.start));
    const step = li.offsetHeight + (parseFloat(getComputedStyle(li.parentNode).rowGap) || 0);
    const top = li.offsetTop + dy, bottom = top + li.offsetHeight;
    const to = lis.filter((x, j) => { const c = x.offsetTop + x.offsetHeight / 2; return j < from ? c <= top : j > from && c < bottom; }).length;
    drag.to = to; li.style.transform = `translateY(${dy}px)`;
    lis.forEach((x, j) => { if (x !== li) x.style.transform = j > from && j <= to ? `translateY(${-step}px)` : j < from && j >= to ? `translateY(${step}px)` : ''; });
  }
  function dragScroll() {
    if (!drag) return;
    if (!drag.li.isConnected) return dragEnd(false);
    const edge = 110, v = drag.y < edge ? drag.y - edge : drag.y > innerHeight - edge ? drag.y - (innerHeight - edge) : 0;
    const list = drag.li.parentNode.getBoundingClientRect();
    if (drag.moved && (v < 0 ? list.top < edge : v > 0 && list.bottom > innerHeight - edge)) { const was = scrollY; window.scrollBy({ top: Math.round(v / 6), behavior: 'instant' }); if (scrollY !== was) dragMove(); }
    drag.raf = requestAnimationFrame(dragScroll);
  }
  function dragEnd(save) {
    if (!drag) return;
    const { li, lis, from, to, raf } = drag; drag = null; cancelAnimationFrame(raf);
    lis.forEach(x => { x.style.transform = ''; }); li.classList.remove('p-dragging'); li.parentNode && li.parentNode.classList.remove('p-sorting');
    if (save && li.isConnected && draft) moveItem(from, to);
  }
  app.addEventListener('pointerdown', e => {
    const h = e.target.closest('.p-drag'); if (!h || drag || e.button) return;
    e.preventDefault();
    const li = h.closest('li'), lis = [...li.parentNode.children], from = lis.indexOf(li);
    drag = { li, lis, from, to: from, id: e.pointerId, y: e.clientY, start: e.clientY + scrollY, moved: false };
    li.classList.add('p-dragging'); li.parentNode.classList.add('p-sorting');
    drag.raf = requestAnimationFrame(dragScroll);
  });
  addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; drag.y = e.clientY; if (Math.abs(e.clientY + scrollY - drag.start) > 3) drag.moved = true; dragMove(); });
  addEventListener('pointerup', e => { if (drag && e.pointerId === drag.id) dragEnd(true); });
  addEventListener('pointercancel', e => { if (drag && e.pointerId === drag.id) dragEnd(false); });
  app.addEventListener('keydown', e => {
    const h = e.target.closest('.p-drag'); if (!h || !draft || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return;
    e.preventDefault(); e.stopPropagation(); moveItem(+h.dataset.i, +h.dataset.i + (e.key === 'ArrowUp' ? -1 : 1));
  });
  addEventListener('keydown', e => { if (drag && e.key === 'Escape') dragEnd(false); });
  /* выбор упражнений: поиск + группы, нажатие добавляет или убирает */
  function picker() {
    const t = P(), d = document.createElement('dialog'); let g = '', q = '';
    d.className = 'p-pick'; d.setAttribute('aria-labelledby', 'pick-h');
    d.innerHTML = `<div class="p-pick-head"><h2 id="pick-h">${esc(t.add)}</h2><button type="button" class="sheet-x" data-x aria-label="${esc(t.done)}">×</button></div>
      <input class="p-pick-q" type="search" placeholder="${esc(T().search)}" aria-label="${esc(T().search)}">
      <div class="tabs p-pick-g">${['', ...D.GROUP_KEYS].map(k => `<button type="button" class="pill" data-g="${k}" aria-pressed="${!k}">${esc(k ? L().groups[k] : T().all)}</button>`).join('')}</div>
      <ul class="p-pick-list"></ul><div class="p-pick-foot"><button type="button" class="btn p-go" data-x>${esc(t.done)}</button></div>`;
    const list = d.querySelector('.p-pick-list');
    const draw = () => {
      const words = norm(q.trim()).split(/\s+/).filter(Boolean);
      const found = D.EXERCISES.filter(ex => (!g || ex.group === g) && words.every(w => norm([exText(ex).name, D.NAMES.en.ex[ex.id], L().groups[ex.group], ...ex.muscles.primary.map(m => L().muscles[m])].join(' ')).includes(w)));
      list.innerHTML = found.map(ex => { const on = draft.items.some(i => i.ex === ex.id); return `<li><button type="button" data-ex="${ex.id}" aria-pressed="${on}">${thumb(ex.id)}<span><b>${esc(exText(ex).name)}</b><small>${esc(L().groups[ex.group])}</small></span><i aria-hidden="true">${on ? '✓' : '+'}</i></button></li>`; }).join('') || `<li class="p-pick-no">${esc(T().nothing)}</li>`;
    };
    draw();
    d.querySelector('.p-pick-q').addEventListener('input', e => { q = e.target.value; draw(); });
    const gone = () => d.close();
    d.addEventListener('click', e => {
      if (e.target === d || e.target.closest('[data-x]')) return d.close();
      const gb = e.target.closest('[data-g]'), eb = e.target.closest('[data-ex]');
      if (gb) { g = gb.dataset.g; d.querySelectorAll('[data-g]').forEach(b => b.setAttribute('aria-pressed', String(b === gb))); draw(); list.scrollTop = 0; }
      else if (eb) {
        const id = eb.dataset.ex, at = draft.items.findIndex(i => i.ex === id), on = at < 0;
        if (on && draft.items.length >= 20) { toast(t.limit); return; }
        if (on) draft.items.push(newItem(id)); else draft.items.splice(at, 1);
        eb.setAttribute('aria-pressed', String(on)); eb.querySelector('i').textContent = on ? '✓' : '+';
      }
    });
    d.addEventListener('close', () => { removeEventListener('hashchange', gone); d.remove(); if (draft) editItems(); });
    addEventListener('hashchange', gone);
    document.body.appendChild(d); d.showModal();
  }
  function saveDraft() {
    const t = P(), err = m => { const el = document.getElementById('p-err'); el.textContent = m; if (m) el.scrollIntoView({ block: 'nearest' }); };
    const name = draft.name.trim(), desc = draft.desc.replace(/\s+/g, ' ').trim(), items = cleanItems(draft.items);
    if (!name) { err(t.errName); app.querySelector('[name="pname"]').focus(); return; }
    if (!items.length) { err(t.errItems); return; }
    /* без сети Firebase запишет сам, когда появится связь, — поэтому ответа сервера не ждём */
    const { id, done } = ACC.api.savePreset(draft.id, { name, desc, items });
    done.catch(() => toast(T().acc.saveErr));
    const at = DATA.presets.findIndex(p => p.id === id), rec = { id, name, desc, items };
    if (at < 0) DATA.presets.unshift(rec); else DATA.presets[at] = rec;
    draft = null; toast(T().acc.saved); location.replace('#program/u-' + id);
  }

  /* ---------- тренировка в зале ---------- */
  const NO_WEIGHT = new Set(['hanging-leg-raise']);
  const hasWeight = ex => !NO_WEIGHT.has(ex.id) && ex.equipment.some(k => !['bodyweight', 'treadmill', 'bike', 'bench', 'rack'].includes(k));
  const kgLabel = ex => (ex.equipment.includes('dumbbells') && !ex.equipment.includes('barbell') ? P().kgDb : ex.equipment.some(k => k === 'bar' || k === 'dips') ? P().kgPlus : P().kg);
  let WO = (() => { const w = json('exerfly-workout', null); return w && Array.isArray(w.items) && w.items.length && w.items.every(i => byId[i.ex] && Array.isArray(i.sets)) ? w : null; })();
  let summary = null, tickT = 0, lock = null, audio = null;
  const keep = () => put('exerfly-workout', WO);
  const count = w => { let a = 0, b = 0; w.items.forEach(i => i.sets.forEach(s => { b++; if (s.done) a++; })); return { a, b }; };
  const fmtSet = (s, ex) => `${s.w != null ? fmtNum(s.w) + ' ' + P().kg + ' × ' : ''}${s.r == null ? '—' : s.r}${unit(ex) ? ' ' + unit(ex) : ''}`;
  const clock = ms => { const s = Math.max(0, Math.floor(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, p = n => String(n).padStart(2, '0'); return (h ? h + ':' + p(m) : m) + ':' + p(s % 60); };

  async function start(id, plan) {
    const t = P(), p = getProg(id); if (!p) return;
    if (WO && count(WO).a) {
      const v = await ask(t.activeAsk, `${logName(WO)}. ${fill(t.left, count(WO))}`, [['go', t.resume, 'p-go'], ['new', t.startNew]]);
      if (v === 'go') { go('workout'); return; } if (v !== 'new') return;
    }
    WO = {
      id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), ref: id, name: p.name, plan: plan || null, uid: uid() || (ACC.ready ? null : store.get('exerfly-uid') || null),
      startedAt: Date.now(), lastAt: 0, cur: 0, restEnd: 0,
      items: p.items.map(i => {
        const prev = lastSets(i.ex);
        return { ex: i.ex, reps: i.reps, rest: i.rest, prev, sets: Array.from({ length: i.sets }, (_, n) => {
          const o = prev[n] || prev[prev.length - 1]; return { w: o && o.w != null ? fmtNum(o.w) : '', r: i.reps != null ? String(i.reps) : o ? String(o.r) : '', done: false };
        }) };
      })
    };
    summary = null; keep(); unlockAudio(); go('workout');
  }
  /* звук окончания отдыха: разрешение браузера получаем при нажатии пользователя */
  function unlockAudio() { try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { audio = null; } }
  function beep() {
    if (navigator.vibrate) navigator.vibrate([200, 100, 200]);
    if (!audio) return;
    [0, .22, .44].forEach((at, i) => { const o = audio.createOscillator(), g = audio.createGain(), s = audio.currentTime + at; o.frequency.value = i === 2 ? 1175 : 880; g.gain.setValueAtTime(.0001, s); g.gain.exponentialRampToValueAtTime(.35, s + .02); g.gain.exponentialRampToValueAtTime(.0001, s + .18); o.connect(g).connect(audio.destination); o.start(s); o.stop(s + .2); });
  }
  /* экран не гаснет, пока открыта тренировка; браузер сам снимает запрет при сворачивании — просим заново */
  async function wake() {
    if (!navigator.wakeLock || lock || document.hidden || !onWorkout()) return;
    try { const l = await navigator.wakeLock.request('screen'); if (!onWorkout()) { l.release(); return; } lock = l; l.addEventListener('release', () => { if (lock === l) lock = null; }); } catch (e) { /* режим экономии заряда */ }
  }
  const onWorkout = () => route() === 'workout' && !!WO;
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { wake(); if (onWorkout()) tick(); } });
  function leave() {
    document.documentElement.classList.remove('wo-on');
    clearInterval(tickT); tickT = 0;
    if (lock) { lock.release().catch(() => {}); lock = null; }
  }

  function renderWorkout() {
    const t = P();
    if (summary) return renderSummary();
    if (!WO) { title(t.title); page(crumbs('#programs', t.all) + `<div class="empty p-wait"><h2 tabindex="-1">${esc(t.noActive)}</h2><a class="btn" href="#programs">${esc(t.all)}</a></div>`); return; }
    document.documentElement.classList.add('wo-on');
    title(logName(WO));
    const md = byId[WO.items[WO.cur].ex].model;
    app.innerHTML = `<div class="wrap wo">
      <header class="wo-top"><a class="wo-min" href="#programs" aria-label="${esc(t.minimize)}" title="${esc(t.minimize)}">←</a>
        <div><h1 tabindex="-1">${esc(logName(WO))}</h1><span class="wo-clock" id="wo-clock"></span></div>
        <button type="button" class="btn" data-p="finish">${esc(t.finish)}</button></header>
      <div class="wo-strip" id="wo-strip"></div>
      <div class="wo-main"><div class="wo-stage" id="wo-stage"><img id="wo-poster" alt="">
          <model-viewer id="wo-mv" src="${MODELS[S.who]}" animation-name="${md ? md.variants[0].anim : ''}" autoplay camera-controls environment-image="neutral" exposure="1.05" shadow-intensity="1.1" shadow-softness="0.9" field-of-view="28deg" interaction-prompt="none" disable-tap touch-action="pan-y" alt=""></model-viewer></div>
        <div class="wo-ex" id="wo-ex"></div></div>
      <div class="wo-bar" id="wo-bar"></div></div>`;
    const mv = document.getElementById('wo-mv'), stage = document.getElementById('wo-stage');
    noFocusFrame(mv);
    mv.addEventListener('load', () => stage.classList.add('ready'));
    /* нажатие на 3D — пауза, как на странице упражнения */
    let down = null;
    mv.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
    mv.addEventListener('pointerup', e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 6) { if (mv.paused) mv.play(); else mv.pause(); } down = null; });
    drawEx(); clearInterval(tickT); tickT = setInterval(tick, 250); tick(); wake();
  }
  /* здесь поверх 3D нет плеера и кнопок, поэтому камера ближе, чем на странице упражнения */
  const orbit = md => { const p = md.orbit.trim().split(/\s+/); p[2] = (parseFloat(p[2]) * 1.15).toFixed(2) + 'm'; return p.join(' '); };
  function drawEx() {
    const t = P(), it = WO.items[WO.cur], ex = byId[it.ex], x = exText(ex), md = ex.model, mv = document.getElementById('wo-mv');
    document.getElementById('wo-poster').src = `img/ex/${ex.id}-${S.who}.webp`;
    document.getElementById('wo-stage').classList.toggle('flat', !md);
    if (md) {
      mv.setAttribute('max-camera-orbit', `auto 88deg ${camMax(md)}`); mv.setAttribute('min-camera-orbit', `auto ${md.minPhi || 20}deg 1.5m`);
      mv.setAttribute('camera-target', md.target); mv.setAttribute('camera-orbit', orbit(md)); mv.setAttribute('animation-name', md.variants[0].anim); mv.setAttribute('alt', x.name);
      if (mv.jumpCameraToGoal) mv.jumpCameraToGoal(); if (mv.play && mv.loaded) mv.play();
    }
    document.getElementById('wo-ex').innerHTML = `<p class="eyebrow">${WO.cur + 1} / ${WO.items.length}</p><h2>${esc(x.name)}</h2>
      <p class="wo-goal">${esc(fmtTarget({ ...it, sets: it.sets.length }))} · ${esc(T().rest)} ${esc(fmtRest(it.rest))}</p>
      <div id="wo-sets"></div>
      <div class="wo-setbtns"><button type="button" class="linkbtn" data-p="set-add">+ ${esc(t.set)}</button><button type="button" class="linkbtn" data-p="set-rm">− ${esc(t.set)}</button></div>
      <details class="wo-tech"><summary>${esc(T().technique)}</summary><ol>${x.steps.map(s => `<li>${esc(s)}</li>`).join('')}</ol><h3>${esc(T().mistakes)}</h3><ul>${x.mistakes.map(s => `<li>${esc(s)}</li>`).join('')}</ul></details>`;
    drawSets(); drawStrip(); drawBar();
  }
  function drawSets() {
    const t = P(), it = WO.items[WO.cur], ex = byId[it.ex], kg = hasWeight(ex), next = it.sets.findIndex(s => !s.done);
    document.getElementById('wo-sets').innerHTML = `<div class="wo-sets${kg ? '' : ' nokg'}">
      <div class="wo-row head" aria-hidden="true"><span>№</span><span>${esc(t.prev)}</span>${kg ? `<span>${esc(kgLabel(ex))}</span>` : ''}<span>${esc(repsLabel(ex))}</span><span></span></div>
      ${it.sets.map((s, n) => { const p = (it.prev || [])[n], lab = `${t.set} ${n + 1}`; return `<div class="wo-row${s.done ? ' done' : ''}${n === next ? ' now' : ''}"><b>${n + 1}</b><span class="wo-prev">${p ? esc(fmtSet(p, ex)) : '—'}</span>
        ${kg ? `<input inputmode="decimal" autocomplete="off" maxlength="6" data-n="${n}" data-k="w" value="${esc(s.w)}" placeholder="0" aria-label="${esc(lab)}: ${esc(kgLabel(ex))}">` : ''}
        <input inputmode="numeric" autocomplete="off" maxlength="4" data-n="${n}" data-k="r" value="${esc(s.r)}" placeholder="${it.reps == null ? '?' : it.reps}" aria-label="${esc(lab)}: ${esc(repsLabel(ex))}">
        <button type="button" class="wo-ok" data-p="tick" data-n="${n}" aria-pressed="${s.done}" aria-label="${esc(lab)}: ${esc(t.mark)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.6 4.6L19 7.5"/></svg></button></div>`; }).join('')}</div>`;
  }
  function drawStrip() {
    const box = document.getElementById('wo-strip'), left = box.scrollLeft;
    box.innerHTML = WO.items.map((it, i) => { const done = it.sets.filter(s => s.done).length, all = done === it.sets.length; return `<button type="button" data-p="jump" data-i="${i}" class="${all ? 'done' : ''}" ${i === WO.cur ? 'aria-current="true"' : ''} aria-label="${esc(exText(byId[it.ex]).name)}, ${done}/${it.sets.length}">${thumb(it.ex)}<span>${all ? '✓' : done + '/' + it.sets.length}</span></button>`; }).join('');
    box.scrollLeft = left;
    const c = box.querySelector('[aria-current]');
    if (c && (c.offsetLeft - box.offsetLeft < box.scrollLeft || c.offsetLeft - box.offsetLeft + c.offsetWidth > box.scrollLeft + box.clientWidth)) box.scrollLeft = c.offsetLeft - box.offsetLeft - 40;
  }
  function drawBar() {
    const t = P(), bar = document.getElementById('wo-bar'); if (!bar) return;
    const it = WO.items[WO.cur], done = it.sets.every(s => s.done), c = count(WO), last = WO.cur === WO.items.length - 1;
    bar.classList.toggle('rest', !!WO.restEnd);
    if (WO.restEnd) bar.innerHTML = `<div class="wo-rest"><span>${esc(T().rest)}</span><b id="wo-rest" role="timer"></b></div><button type="button" class="btn" data-p="rest" data-v="-15">−15</button><button type="button" class="btn" data-p="rest" data-v="15">+15</button><button type="button" class="btn p-go" data-p="rest" data-v="skip">${esc(t.skip)}</button>`;
    else bar.innerHTML = `<button type="button" class="btn" data-p="jump" data-i="${WO.cur - 1}" ${WO.cur ? '' : 'disabled'}><span aria-hidden="true">←</span> ${esc(t.prevEx)}</button>
      ${c.a === c.b || last ? `<button type="button" class="btn${c.a === c.b ? ' p-go' : ''}" data-p="finish">${esc(t.finish)}</button>` : `<button type="button" class="btn${done ? ' p-go' : ''}" data-p="jump" data-i="${WO.cur + 1}">${esc(t.nextEx)} <span aria-hidden="true">→</span></button>`}`;
    tick();
  }
  function tick() {
    if (!onWorkout()) return;
    const c = document.getElementById('wo-clock'); if (c) c.textContent = clock(Date.now() - WO.startedAt);
    if (!WO.restEnd) return;
    const left = WO.restEnd - Date.now(), el = document.getElementById('wo-rest');
    if (left > 0) { if (el) el.textContent = clock(left + 999); return; }
    const late = left < -5000; WO.restEnd = 0; keep(); drawBar();
    if (!late) { beep(); toast(P().restDone); }
  }
  function toggleSet(n) {
    const it = WO.items[WO.cur], s = it.sets[n], ex = byId[it.ex]; unlockAudio();
    if (s.done) { s.done = false; WO.restEnd = 0; }
    else {
      const r = num(s.r);
      if (!r) { const i = app.querySelector(`.wo-row input[data-n="${n}"][data-k="r"]`); toast(P().errReps); i.focus(); return; }
      s.done = true; s.ok = s.r; WO.lastAt = Date.now();
      /* вес этого подхода подставляем в следующие, где он ещё не указан */
      if (hasWeight(ex)) it.sets.slice(n + 1).forEach(o => { if (!o.done && !o.w) o.w = s.w; });
      const c = count(WO); WO.restEnd = it.rest && c.a < c.b ? Date.now() + it.rest * 1000 : 0;
    }
    keep(); drawSets(); drawStrip(); drawBar();
    const b = app.querySelector(`.wo-ok[data-n="${n}"]`); if (b) b.focus({ preventScroll: true });
  }
  async function finish() {
    const t = P(), c = count(WO);
    if (!c.a) {
      if (await ask(t.discardAsk, t.noSets, [['no', t.goOn], ['yes', t.discard, 'ask-yes']]) === 'yes') { WO = null; keep(); go('programs'); }
      return;
    }
    if (c.a < c.b) {
      const v = await ask(t.finishAsk, fill(t.left, c), [['no', t.goOn], ['yes', t.finish, 'p-go'], ['del', t.discard, 'p-quiet']]);
      if (v === 'del') { WO = null; keep(); go('programs'); return; }
      if (v !== 'yes') return;
    }
    /* конец — время последнего отмеченного подхода: если забыли нажать «Завершить», длительность не раздувается */
    const e = {
      id: WO.id, ref: WO.ref, name: WO.name, plan: WO.plan, uid: uid() || (ACC.ready ? null : WO.uid), startedAt: WO.startedAt, finishedAt: WO.lastAt || Date.now(), total: c.b,
      items: WO.items.map(i => ({ ex: i.ex, sets: i.sets.filter(s => s.done).map(s => ({ w: hasWeight(byId[i.ex]) ? num(s.w) || null : null, r: num(s.r) || num(s.ok) })) })).filter(i => i.sets.length)
    };
    /* сначала в браузер, в аккаунт — следом: запись не потеряется, даже если сеть пропала */
    put('exerfly-log', [e, ...localLog()].slice(0, 100));
    if (uid() && ACC.api) { DATA.log = [e, ...DATA.log.filter(x => x.id !== e.id)]; ACC.api.addLog(e).then(() => put('exerfly-log', localLog().filter(x => x.id !== e.id))).catch(() => {}); }
    const cur = curPlan();
    if (e.plan && cur && cur.id === e.plan.id) setPlan({ id: cur.id, next: (e.plan.day + 1) % plans[cur.id].days.length });
    WO = null; keep(); summary = e; leave(); renderSummary(); window.scrollTo(0, 0);
  }
  const setsOf = e => e.items.reduce((a, i) => a + i.sets.length, 0);
  const mins = e => Math.max(1, Math.round((e.finishedAt - e.startedAt) / 60000));
  function renderSummary() {
    const t = P(), e = summary, cur = curPlan(); title(t.summary);
    page(`<div class="p-sum"><p class="eyebrow">${esc(logName(e))}</p><h1 tabindex="-1">${esc(t.summary)}</h1>
      <dl class="p-stats"><div><dt>${esc(t.time)}</dt><dd>${mins(e)} <small>${esc(T().min)}</small></dd></div><div><dt>${esc(T().sets)}</dt><dd>${setsOf(e)}<small> / ${e.total}</small></dd></div><div><dt>${esc(T().navExercises)}</dt><dd>${e.items.length}</dd></div></dl>
      ${e.plan && cur ? `<p class="p-note">${esc(t.next)}: <b>${esc(t.names[plans[cur.id].days[cur.next]][0])}</b></p>` : ''}
      ${e.uid ? '' : `<div class="p-empty"><p>${esc(t.guestSaved)}</p><a class="btn" href="#account">${esc(T().acc.signIn)}</a></div>`}
      <div class="p-actions"><a class="btn p-go" href="#programs">${esc(t.all)}</a><a class="btn" href="#history">${esc(t.history)}</a></div></div>`);
    const h = app.querySelector('h1'); if (h) h.focus({ preventScroll: true });
  }

  /* ---------- история ---------- */
  function renderHistory() {
    const t = P(), u = uid(); title(t.history);
    const wait = (!ACC.ready && !ACC.failed) || (u && !DATA.error && (!DATA.ready || DATA.uid !== u)), list = wait ? [] : history();
    const open = new Set([...app.querySelectorAll('.h-item[open]')].map(d => d.dataset.id));
    const df = new Intl.DateTimeFormat(L().locale, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric' });
    page(`${crumbs('#programs', t.all)}<header class="ex-head"><h1 tabindex="-1">${esc(t.history)}</h1>${!u && ACC.ready ? `<p class="p-note">${esc(t.histGuest)}</p>` : ''}</header>
      ${wait ? `<p class="acc-msg acc-wait">${esc(T().acc.loading)}</p>` : !list.length ? `<div class="empty"><h2>${esc(t.histEmpty)}</h2><p>${esc(t.histEmptyHint)}</p><a class="btn" href="#programs">${esc(t.all)}</a></div>`
        : `<div class="h-list">${list.map(e => `<details class="box h-item" data-id="${esc(e.id)}"${open.has(e.id) ? ' open' : ''}><summary><span class="h-date">${esc(df.format(e.finishedAt))}</span><b>${esc(logName(e))}</b><span class="h-meta">${mins(e)} ${esc(T().min)} · ${esc(T().sets)}: ${setsOf(e)}</span></summary>
          <ul>${e.items.filter(i => byId[i.ex]).map(i => `<li><a href="#${esc(i.ex)}">${esc(exText(byId[i.ex]).name)}</a><span>${i.sets.map(s => `<i>${esc(fmtSet(s, byId[i.ex]))}</i>`).join('')}</span></li>`).join('')}</ul>
          <button type="button" class="linkbtn" data-p="log-del" data-v="${esc(e.id)}">${esc(t.del)}</button></details>`).join('')}</div>`}`);
  }

  /* ---------- нажатия ---------- */
  app.addEventListener('click', async e => {
    const b = e.target.closest('[data-p]'); if (!b || !handles(route())) return;
    const act = b.dataset.p, v = b.dataset.v, i = +b.dataset.i, t = P();
    if (act === 'start') start(v, b.dataset.plan ? { id: b.dataset.plan, day: +b.dataset.day } : null);
    else if (act === 'plan-on') { setPlan({ id: v, next: 0 }); render(true); toast(t.planOn + ': ' + t.names[v][0]); }
    else if (act === 'plan-off') { setPlan(null); render(true); }
    else if (act === 'del') {
      const p = getProg(v); if (!p) return;
      if (await ask(fill(t.delAsk, { name: p.name }), '', [['no', T().acc.outNo], ['yes', t.del, 'ask-yes']]) !== 'yes') return;
      ACC.api.deletePreset(v.slice(2)).catch(() => toast(T().acc.saveErr)); DATA.presets = DATA.presets.filter(x => 'u-' + x.id !== v); location.replace('#programs');
    }
    else if (act === 'log-del') {
      if (await ask(t.logDelAsk, '', [['no', T().acc.outNo], ['yes', t.del, 'ask-yes']]) !== 'yes') return;
      put('exerfly-log', localLog().filter(x => x.id !== v)); DATA.log = DATA.log.filter(x => x.id !== v);
      if (uid() && ACC.api) ACC.api.deleteLog(v).catch(() => toast(T().acc.saveErr)); render(true);
    }
    else if (act === 'add') picker();
    else if (act === 'cancel') { const id = draft && draft.id; draft = null; location.replace(id ? '#program/u-' + id : '#programs'); }
    else if (act === 'up' || act === 'down') { const j = i + (act === 'up' ? -1 : 1), a = draft.items; [a[i], a[j]] = [a[j], a[i]]; editItems(); const f = app.querySelector(`[data-p="${act}"][data-i="${j}"]`); if (f) f.focus({ preventScroll: true }); }
    else if (act === 'rm') { draft.items.splice(i, 1); editItems(); }
    else if (!WO) return;
    else if (act === 'tick') toggleSet(+b.dataset.n);
    else if (act === 'jump') { if (!WO.items[i]) return; WO.cur = i; keep(); drawEx(); window.scrollTo({ top: 0, behavior: 'smooth' }); }
    else if (act === 'finish') finish();
    else if (act === 'set-add') { const a = WO.items[WO.cur].sets, l = a[a.length - 1]; if (a.length < 15) a.push({ w: l.w, r: l.r, done: false }); keep(); drawSets(); drawStrip(); drawBar(); }
    else if (act === 'set-rm') { const a = WO.items[WO.cur].sets; if (a.length > 1 && !a[a.length - 1].done) a.pop(); keep(); drawSets(); drawStrip(); drawBar(); }
    else if (act === 'rest') { WO.restEnd = v === 'skip' ? 0 : Math.max(Date.now() + 1000, WO.restEnd + v * 1000); keep(); if (WO.restEnd) tick(); else drawBar(); }
  });
  app.addEventListener('input', e => {
    const el = e.target, r = route();
    if (r.startsWith('edit/') && draft) {
      if (el.name === 'pname') draft.name = el.value;
      else if (el.name === 'pdesc') draft.desc = el.value;
      else if (el.dataset.k) { const it = draft.items[+el.dataset.i], n = num(el.value); if (it) { it[el.dataset.k] = el.dataset.k === 'reps' && el.value === '' && byId[it.ex].repsType === 'max' ? null : n == null ? 1 : n; editSum(); } }
    } else if (r === 'workout' && WO && el.dataset.k) { WO.items[WO.cur].sets[+el.dataset.n][el.dataset.k] = el.value; keep(); }
  });
  /* вышли из поля — показываем число, которое реально сохранится (границы 1–10 подходов и т. д.) */
  app.addEventListener('change', e => {
    const el = e.target;
    /* в отмеченном подходе стёрли повторы — возвращаем прежнее число, иначе в историю попал бы пустой подход */
    if (route() === 'workout' && WO && el.dataset.k === 'r') { const s = WO.items[WO.cur].sets[+el.dataset.n]; if (s && s.done && s.ok) { if (num(s.r)) s.ok = s.r; else { s.r = s.ok; el.value = s.r; } keep(); } return; }
    if (!route().startsWith('edit/') || !draft || !el.dataset.k) return;
    const i = +el.dataset.i, c = cleanItems([draft.items[i]])[0]; draft.items[i] = c; const v = c[el.dataset.k]; el.value = v == null ? '' : v; editSum();
  });
  /* свет рамок у карточек идёт за курсором, как в календаре Windows; при прокрутке пересчитываем по последнему положению */
  let glow = null, glowRAF = 0;
  /* рамка активной карточки: внешний край ровный, внутренний отступает на 1 px вдали от курсора и до 4 px рядом с ним */
  const RING = { min: 1, max: 4, reach: 95 };
  function ring(w, h, r, mx, my) {
    const pts = [], at = (x, y, nx, ny) => {
      const d = Math.hypot(x - mx, y - my) / RING.reach, t = RING.min + (RING.max - RING.min) * Math.exp(-d * d);
      pts.push((x + nx * t).toFixed(2) + ' ' + (y + ny * t).toFixed(2));
    };
    const line = (x1, y1, x2, y2, nx, ny) => { const n = Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 8); for (let i = 0; i < n; i++) at(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n, nx, ny); };
    const arc = (cx, cy, from) => { for (let i = 0; i < 10; i++) { const a = from + Math.PI / 2 * i / 10, c = Math.cos(a), s = Math.sin(a); at(cx + r * c, cy + r * s, -c, -s); } };
    line(r, 0, w - r, 0, 0, 1); arc(w - r, r, -Math.PI / 2); line(w, r, w, h - r, -1, 0); arc(w - r, h - r, 0);
    line(w - r, h, r, h, 0, -1); arc(r, h - r, Math.PI / 2); line(0, h - r, 0, r, 1, 0); arc(r, r, Math.PI);
    return `path(evenodd, "M0 0H${w}V${h}H0Z M${pts.join('L')}Z")`;
  }
  const glowDraw = () => {
    glowRAF = 0;
    const cards = app.querySelectorAll('.p-card'); if (!cards.length || !glow) return;
    const rects = [...cards].map(c => c.getBoundingClientRect());
    cards.forEach((c, i) => { c.style.setProperty('--mx', glow.x - rects[i].left + 'px'); c.style.setProperty('--my', glow.y - rects[i].top + 'px'); });
    cards.forEach((c, i) => {
      const hot = c.matches(':hover'), b = rects[i]; c.classList.toggle('p-hot', hot);
      if (hot) c.style.setProperty('--ring', ring(b.width, b.height, parseFloat(getComputedStyle(c).borderTopLeftRadius) || 0, glow.x - b.left, glow.y - b.top));
    });
    app.classList.add('p-lit');
  };
  const glowAsk = () => { if (glow && !glowRAF) glowRAF = requestAnimationFrame(glowDraw); };
  document.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') { glow = { x: e.clientX, y: e.clientY }; glowAsk(); } }, { passive: true });
  addEventListener('scroll', glowAsk, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => { glow = null; app.classList.remove('p-lit'); });
  app.addEventListener('focusin', e => { if (e.target.closest('.wo-row') && e.target.select) e.target.select(); });
  app.addEventListener('submit', e => { if (e.target.id === 'p-form') { e.preventDefault(); saveDraft(); } });

  function render() {
    connect(); leave();
    const id = route();
    if (id !== 'workout') summary = null;
    if (id === 'programs') renderList();
    else if (id === 'history') renderHistory();
    else if (id === 'workout') renderWorkout();
    else if (id.startsWith('program/')) renderProgram(id.slice(8));
    else if (id.startsWith('plan/')) renderPlan(id.slice(5));
    else renderEdit(id);
  }
  /* аккаунт удалён: убираем с устройства его историю и начатую тренировку */
  function forget(u) {
    put('exerfly-log', localLog().filter(e => e.uid !== u));
    if (WO && WO.uid === u) { WO = null; keep(); }
    summary = null; draft = null; Object.assign(DATA, { uid: null, presets: [], log: [], ready: false, error: false, fresh: false });
  }
  return { handles, render, leave, onAccount, forget };
};

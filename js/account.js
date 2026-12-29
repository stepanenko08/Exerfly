/* Exerfly — личный кабинет: вход (email + пароль, Google) и данные пользователя в Firebase.
   Этот файл только связывает сайт с Firebase; всё, что видно на экране, рисует js/app.js.
   Данные в базе: users/{uid} = { name, email, fav: [id упражнений], birth, height, weight, avatar: { c, i, p }, plan: { id, next }, createdAt, updatedAt }.
   Рядом: users/{uid}/presets — свои программы { name, desc, items }, users/{uid}/log — завершённые тренировки (js/programs.js). Правила базы — firestore.rules. */
const V = '13.5.1';
const CDN = `https://www.gstatic.com/firebasejs/${V}/`;

const firebaseConfig = {
  apiKey: 'AIzaSyCdTMx-Uet9CVD0fxD5T8BmacQzOtfwopI',
  authDomain: 'exerfly-66afc.firebaseapp.com',
  projectId: 'exerfly-66afc',
  storageBucket: 'exerfly-66afc.firebasestorage.app',
  messagingSenderId: '347950747443',
  appId: '1:347950747443:web:5b3401facc77336fdc3846'
};

let A, U, F;
try {
  [A, U, F] = await Promise.all([
    import(CDN + 'firebase-app.js'),
    import(CDN + 'firebase-auth.js'),
    import(CDN + 'firebase-firestore.js')
  ]);
} catch (e) {
  /* нет интернета или Firebase недоступен — сайт работает как без входа */
  console.error('Exerfly: Firebase не загрузился', e);
  window.EXERFLY_ACCOUNT_FAILED = true;
  window.dispatchEvent(new Event('exerfly-account-failed'));
  throw e;
}

const app = A.initializeApp(firebaseConfig);
const auth = U.getAuth(app);
let db;
try {
  /* копия данных в браузере: избранное открывается сразу и видно без интернета, изменения уйдут, когда сеть появится */
  db = F.initializeFirestore(app, { localCache: F.persistentLocalCache({ tabManager: F.persistentMultipleTabManager() }) });
} catch (e) {
  db = F.getFirestore(app);
}

const userRef = uid => F.doc(db, 'users', uid);
const colRef = (uid, name) => F.collection(db, 'users', uid, name);
/* программы и история читаются из базы, только когда открыт раздел «Программы» */
let authSeen = false, trainCb = null, trainUnsub = [], train = null;
function watchTraining() {
  trainUnsub.forEach(f => f()); trainUnsub = [];
  if (!trainCb) return;
  const uid = current ? current.uid : null, got = {};
  train = { uid, presets: [], log: [], ready: false, error: false, fresh: false };
  trainCb({ ...train });
  if (!uid) return;
  const watch = (key, q) => trainUnsub.push(F.onSnapshot(q, snap => {
    train[key] = snap.docs.map(d => ({ ...d.data(), id: d.id })); got[key] = true;
    if (key === 'log') train.fresh = !snap.metadata.fromCache;
    train.ready = !!(got.presets && got.log); trainCb({ ...train });
  }, err => { console.error('Exerfly: ошибка чтения', key, err); train.error = true; trainCb({ ...train }); }));
  watch('presets', F.query(colRef(uid, 'presets'), F.orderBy('createdAt', 'desc')));
  watch('log', F.query(colRef(uid, 'log'), F.orderBy('finishedAt', 'desc'), F.limit(100)));
}
const listeners = new Set();
let current = null, unsubDoc = null, data = null;
/* пока Firebase не сообщил, вошла ли пользователь (и не пришли её данные), сайту ничего не отдаём — иначе на долю секунды мелькает форма входа */
let authReady = false, readyTimer = null;

function emit() { if (!authReady) return; for (const cb of listeners) { try { cb(current ? { ...current } : null, data); } catch (e) { console.error(e); } } }

U.onAuthStateChanged(auth, user => {
  if (unsubDoc) { unsubDoc(); unsubDoc = null; }
  clearTimeout(readyTimer);
  current = user ? { uid: user.uid, email: user.email || '', name: user.displayName || '', google: user.providerData.some(p => p.providerId === 'google.com'), password: user.providerData.some(p => p.providerId === 'password') } : null;
  data = null; authSeen = true;
  watchTraining();
  if (!user) { authReady = true; emit(); return; }
  /* запасной выход: если данные аккаунта не пришли за 3 с (нет сети) — показываем аккаунт без них */
  if (!authReady) readyTimer = setTimeout(() => { authReady = true; emit(); }, 3000);
  /* данные аккаунта приходят сразу и потом при каждом изменении — в том числе с другого устройства */
  watchDoc(user.uid);
  emit();
});
function watchDoc(uid) {
  unsubDoc = F.onSnapshot(userRef(uid), snap => {
    data = snap.exists() ? snap.data() : {};
    if (!Array.isArray(data.fav)) data.fav = [];
    data.exists = snap.exists();
    if (data.name && current) current.name = data.name;
    authReady = true; clearTimeout(readyTimer);
    emit();
  }, err => { console.error('Exerfly: ошибка чтения данных аккаунта', err); data = { fav: [], exists: false, error: err.code }; authReady = true; clearTimeout(readyTimer); emit(); });
}

/* первый документ пользователя: имя, email и (если в аккаунте ещё нет избранного) сердечки из браузера */
async function ensureDoc(user, name, localFav, isNew) {
  const ref = userRef(user.uid);
  const snap = await F.getDoc(ref).catch(() => null);
  /* данные не прочитались (пропала сеть): ничего не пишем, иначе избранное и имя в аккаунте затрутся */
  if (!snap && !isNew) return;
  if (snap && snap.exists()) {
    const d = snap.data();
    const patch = {};
    if (!d.name && (name || user.displayName)) patch.name = name || user.displayName;
    if ((!Array.isArray(d.fav) || !d.fav.length) && localFav && localFav.length) patch.fav = localFav;
    if (Object.keys(patch).length) { patch.updatedAt = F.serverTimestamp(); await F.setDoc(ref, patch, { merge: true }); }
    return;
  }
  await F.setDoc(ref, {
    name: name || user.displayName || '', email: user.email || '', fav: localFav || [],
    createdAt: F.serverTimestamp(), updatedAt: F.serverTimestamp()
  }, { merge: true });
}

window.EXERFLY_ACCOUNT = {
  get user() { return current ? { ...current } : null; },
  get data() { return data; },
  onChange(cb) { listeners.add(cb); if (authReady) cb(current ? { ...current } : null, data); return () => listeners.delete(cb); },

  async signUp(name, email, password, localFav) {
    const cred = await U.createUserWithEmailAndPassword(auth, email, password);
    if (name) await U.updateProfile(cred.user, { displayName: name }).catch(() => {});
    if (current) current.name = name;
    await ensureDoc(cred.user, name, localFav, true);
  },
  async signIn(email, password, localFav) {
    const cred = await U.signInWithEmailAndPassword(auth, email, password);
    await ensureDoc(cred.user, '', localFav);
  },
  async signInGoogle(localFav) {
    const provider = new U.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: 'select_account' });
    const cred = await U.signInWithPopup(auth, provider);
    await ensureDoc(cred.user, '', localFav);
  },
  resetPassword(email, lang) { auth.languageCode = lang || 'sk'; return U.sendPasswordResetEmail(auth, email); },
  signOut() { return U.signOut(auth); },
  /* смена пароля: Firebase разрешает её только после свежей проверки текущего пароля */
  async changePassword(oldPass, newPass) {
    const user = auth.currentUser;
    await U.reauthenticateWithCredential(user, U.EmailAuthProvider.credential(user.email, oldPass));
    await U.updatePassword(user, newPass);
  },

  /* удаление аккаунта навсегда. Firebase требует свежего подтверждения: пароль или окно Google (pass === null).
     Сначала стираем данные, потом сам вход: после него доступа к данным уже нет */
  async deleteAccount(pass) {
    const user = auth.currentUser, uid = user.uid;
    if (pass !== null) await U.reauthenticateWithCredential(user, U.EmailAuthProvider.credential(user.email, pass));
    else { const g = new U.GoogleAuthProvider(); g.setCustomParameters({ login_hint: user.email }); await U.reauthenticateWithPopup(user, g); }
    /* перестаём следить за базой: иначе сайт увидит пустую историю и отправит туда тренировки из браузера */
    if (unsubDoc) { unsubDoc(); unsubDoc = null; }
    trainUnsub.forEach(f => f()); trainUnsub = [];
    /* без сети Firebase ждёт бесконечно — через 20 с считаем, что связи нет */
    const net = p => { let t; return Promise.race([p, new Promise((_, no) => { t = setTimeout(() => no(Object.assign(new Error('timeout'), { code: 'exerfly/timeout' })), 20000); })]).finally(() => clearTimeout(t)); };
    const clear = async name => {
      for (;;) {
        const snap = await net(F.getDocsFromServer(F.query(colRef(uid, name), F.limit(300))));
        if (snap.empty) return;
        const batch = F.writeBatch(db); snap.docs.forEach(d => batch.delete(d.ref)); await net(batch.commit());
      }
    };
    try {
      await clear('presets'); await clear('log');
      await net(F.deleteDoc(userRef(uid)));
      await net(U.deleteUser(user));
    } catch (e) { if (auth.currentUser) { watchDoc(uid); watchTraining(); } throw Object.assign(new Error('delete failed'), { code: 'exerfly/delete', cause: e }); }
  },

  async setName(name) {
    if (!auth.currentUser) return;
    /* сначала база: без сети запись сразу ложится в копию на устройстве; профиль входа обновляем следом, его ответа не ждём */
    const saved = F.setDoc(userRef(auth.currentUser.uid), { name, updatedAt: F.serverTimestamp() }, { merge: true });
    U.updateProfile(auth.currentUser, { displayName: name }).catch(() => {});
    await saved;
  },
  /* дата рождения ('ГГГГ-ММ-ДД'), рост (см), вес (кг); пустое поле — null */
  async setBody(body) {
    if (!auth.currentUser) return;
    await F.setDoc(userRef(auth.currentUser.uid), { ...body, updatedAt: F.serverTimestamp() }, { merge: true });
  },
  /* кружок пользователя: цвет, значок или маленькое фото (js/avatar.js) */
  setAvatar(avatar) {
    if (!auth.currentUser) return Promise.resolve();
    return F.setDoc(userRef(auth.currentUser.uid), { avatar, updatedAt: F.serverTimestamp() }, { merge: true });
  },
  /* программы: createdAt — обычное число, чтобы новая программа сразу вставала на место и без сети */
  onTraining(cb) { trainCb = cb; if (authSeen) watchTraining(); },
  savePreset(id, p) {
    const uid = auth.currentUser.uid, ref = id ? F.doc(db, 'users', uid, 'presets', id) : F.doc(colRef(uid, 'presets'));
    return { id: ref.id, done: F.setDoc(ref, { ...p, ...(id ? {} : { createdAt: Date.now() }), updatedAt: Date.now() }, { merge: true }) };
  },
  deletePreset(id) { return F.deleteDoc(F.doc(db, 'users', auth.currentUser.uid, 'presets', id)); },
  addLog(e) { return F.setDoc(F.doc(db, 'users', auth.currentUser.uid, 'log', e.id), e); },
  deleteLog(id) { return F.deleteDoc(F.doc(db, 'users', auth.currentUser.uid, 'log', id)); },
  setPlan(plan) { return F.setDoc(userRef(auth.currentUser.uid), { plan, updatedAt: F.serverTimestamp() }, { merge: true }); },
  /* избранное: добавляем/убираем по одному упражнению, чтобы два устройства не перезаписывали друг друга */
  setFav(id, on) {
    if (!auth.currentUser) return Promise.resolve();
    return F.setDoc(userRef(auth.currentUser.uid), { fav: on ? F.arrayUnion(id) : F.arrayRemove(id), updatedAt: F.serverTimestamp() }, { merge: true });
  }
};
window.dispatchEvent(new Event('exerfly-account-ready'));

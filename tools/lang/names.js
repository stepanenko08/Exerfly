/* Собирает js/lang/names.js — названия языков, мышц и упражнений на всех языках (нужны поиску и меню).
   Запускать из корня проекта после правки названий или добавления упражнения: node tools/lang/names.js */
const fs = require('fs'), vm = require('vm');
const langs = ['sk', 'en', 'es', 'uk', 'ru'];
const ctx = { EXERFLY: { LANG: {} } };
vm.createContext(ctx);
for (const k of langs) vm.runInContext(fs.readFileSync(`js/lang/${k}.js`, 'utf8'), ctx);
const out = {};
for (const k of langs) {
  const d = ctx.EXERFLY.LANG[k];
  out[k] = { name: d.name, short: d.short, muscles: d.muscles, ex: Object.fromEntries(Object.entries(d.ex).map(([id, x]) => [id, x.name])) };
}
fs.writeFileSync('js/lang/names.js', '/* Создан tools/lang/names.js — руками не править. */\nEXERFLY.NAMES = ' + JSON.stringify(out) + ';\n');
for (const k of langs) console.log(k, Object.keys(out[k].ex).length, Object.keys(out[k].muscles).length);

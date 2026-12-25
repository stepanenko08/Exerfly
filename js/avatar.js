/* Exerfly — кружок пользователя в профиле и в меню: цвет, значок вместо буквы или своё фото.
   Хранится в users/{uid}.avatar = { c: цвет, i: значок, p: фото (data URL 256×256) }. */
window.EXERFLY_AVATAR = (() => {
  const COLORS = { heat: '#ff5a36', gold: '#f2a400', green: '#2faa5e', teal: '#0fa3a3', blue: '#3b82f6', violet: '#8b5cf6', pink: '#e8488b', graphite: '#5b6472' };
  /* значки нарисованы для сайта: линии на сетке 24×24, .f — заливка */
  const ICONS = {
    dumbbell: '<g transform="rotate(-40 12 12)"><path d="M8 12h8"/><rect class="f" x="4.600" y="6.500" width="3.400" height="11" rx="1.400"/><rect class="f" x="16" y="6.500" width="3.400" height="11" rx="1.400"/><rect class="f" x="1.800" y="9" width="1.600" height="6" rx=".8"/><rect class="f" x="20.600" y="9" width="1.600" height="6" rx=".8"/></g>',
    kettlebell: '<path d="M8.8 9.6C7.6 4.8 9.3 3 12 3s4.4 1.8 3.2 6.6"/><path class="f" d="M12 8.2c3.9 0 6.6 2.8 6.6 6.3 0 2.5-1.200 4.6-2.800 6H8.200c-1.600-1.400-2.800-3.500-2.800-6 0-3.500 2.700-6.300 6.600-6.300Z"/>',
    barbell: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3"/>',
    bolt: '<path class="f" d="M13.500 2.500 5 13.500h6L10 21.500l9-12h-6.200Z"/>',
    flame: '<path class="f" d="M12.500 2.500c.6 3.6 6 6.2 6 11.700a6.5 6.800 0 0 1-13 0c0-2.600 1.200-4.400 2.700-5.800.1 1.800.9 2.900 2.100 3.300-.8-3.4.2-6.800 2.200-9.200Z"/>',
    wings: '<path class="f" d="M3 8.500C9 4 15 3.200 21.500 3.500 17 5.500 11 7.200 3 8.500ZM4.500 14C9 10.200 13.5 9 19 8.800 15.500 11 11 13 4.500 14ZM7 19.500c2.800-2.900 5.8-4.4 9.5-4.800-2.4 2.3-5.300 4-9.500 4.800Z"/>',
    pulse: '<path d="M12 20.500C6 16.500 3 13 3 9a4.8 4.8 0 0 1 9-2.300A4.8 4.8 0 0 1 21 9c0 4-3 7.500-9 11.500Z"/><path d="M5 12h4l1.5-3 3 6 1.5-3h4"/>',
    mountain: '<path d="M2.500 19.500 9.500 7l4 7 2.500-3.500 5.500 9Z"/><path d="M9.500 7V3l4 1.500-4 1.500"/>',
    trophy: '<path class="f" d="M7 3.500h10V9a5 5 0 0 1-10 0Z"/><path d="M7 5H3.500c0 3.500 1.500 5 4 5M17 5h3.500c0 3.500-1.5 5-4 5M12 14v4M8 20.500h8"/>',
    crown: '<path class="f" d="M4.500 16.500 3 7l5.200 3.800L12 4.500l3.800 6.300L21 7l-1.500 9.500Z"/><path d="M5 20h14"/>',
    biceps: '<path style="stroke-width:1.4" d="M7.68 3.63C4.71 7.14 2.55 13.08 2.01 18.75C6.06 21.99 12.27 22.26 16.32 19.83C18.48 18.75 20.64 18.75 21.99 19.29M7.68 3.63C9.57 2.55 12 3.63 11.46 5.52C10.92 6.87 9.3 6.87 8.22 6.6C7.14 9.84 7.14 13.08 7.68 16.05M7.68 16.05C9.3 12 14.97 10.65 17.67 15.24"/>',
  };
  /* эти значки в окне выбора не показываются, но у тех, кто выбрал раньше, остаются */
  const HIDDEN = ['wings'];
  const PICKS = Object.keys(ICONS).filter(k => !HIDDEN.includes(k));
  const DICE = '<svg class="ava-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><path style="stroke-width:2.8" d="M8.5 8.5h.01M15.500 8.5h.01M12 12h.01M8.5 15.500h.01M15.500 15.500h.01"/></svg>';
  const icon = k => `<svg class="ava-ico" viewBox="0 0 24 24" aria-hidden="true">${ICONS[k]}</svg>`;
  const photoOk = p => typeof p === 'string' && /^data:image\/(jpeg|png);base64,[A-Za-z0-9+/=]+$/.test(p);
  /* всё, что пришло из базы, проверяется: в разметку попадают только известные цвета, значки и картинка data URL */
  /* вместо звезды теперь бицепс */
  const clean = a => (a && a.i === 'star' ? clean({ ...a, i: 'biceps' }) : { c: a && COLORS[a.c] ? a.c : 'heat', i: a && ICONS[a.i] ? a.i : '', p: a && photoOk(a.p) ? a.p : '' });
  const inner = (a, letter) => (a.p ? `<img src="${a.p}" alt="">` : a.i ? icon(a.i) : letter);
  return { COLORS, ICONS, PICKS, DICE, icon, clean, inner };
})();

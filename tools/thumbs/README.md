# Кадры упражнений для карточек каталога

Результат: `img/ex/<id>-m.webp` и `<id>-f.webp` (480×360, прозрачный фон) + id в `EXERFLY.THUMBS` в js/data.js.

1. В эту папку положить `m.glb` (= models/exercises.glb), `f.glb` (= models/exercises_f.glb) и `model-viewer.min.js` (sources-3d/render/).
2. `python3 -m http.server 8790` в этой папке.
3. `python3 shoot.py '[["squat","squat","35deg 78deg 4.4m","0m 0.8m 0m","30deg",null], ...]'`
   поля: id упражнения, анимация, ракурс камеры, точка прицела, угол обзора, доля петли (null — начало фазы «выдох», т.е. нижняя точка).
   Кадр 640×560 → out/<id>-<m|f>.png. Нужны playwright и Chrome (swiftshader).
4. `python3 fit.py` — обрезка по силуэту и вписывание в 480×360 → webp/. Скопировать в img/ex/.

Важно: в r.html стоит animation-crossfade-duration="0", иначе поза смешивается с предыдущей анимацией.

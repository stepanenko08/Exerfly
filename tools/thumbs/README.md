# Кадры упражнений для карточек каталога

Результат: `img/ex/<id>-m.webp` и `<id>-f.webp` (480×360, прозрачный фон) + id в `EXERFLY.THUMBS` в js/data.js.

## Фото — новый способ (25.12.2026), пользоваться им
В эту папку положить `m.glb`, `f.glb`, `model-viewer.min.js` и запустить здесь `python3 -m http.server 8790`, затем
`python3 photos.py ../../js/data.js [id ...]` → webp/ (72 фото за ~4 мин; без id — все). Скопировать в img/ex/ и поменять EXERFLY.THUMB_V в js/data.js, иначе браузер какое-то время показывает старые.
Момент движения и угол камеры — MOMENT, обрезка высоких стоек сверху — CUT, остальной ракурс — model.orbit из data.js.
Видео в карточках временно выключено: EXERFLY.CARD_VIDEO = false в js/data.js (вернуть — true, после пересъёмки петель).

## Старый способ (кадр 640x560)
1. В эту папку положить `m.glb` (= models/exercises.glb), `f.glb` (= models/exercises_f.glb) и `model-viewer.min.js` (sources-3d/render/).
2. `python3 -m http.server 8790` в этой папке.
3. `python3 shoot.py '[["squat","squat","35deg 78deg 4.4m","0m 0.8m 0m","30deg",null], ...]'`
   поля: id упражнения, анимация, ракурс камеры, точка прицела, угол обзора, доля петли (null — начало фазы «выдох», т.е. нижняя точка).
   Кадр 640×560 → out/<id>-<m|f>.png. Нужны playwright и Chrome (swiftshader).
4. `python3 fit.py` — обрезка по силуэту и вписывание в 480×360 → webp/. Скопировать в img/ex/.

Важно: в r.html стоит animation-crossfade-duration="0", иначе поза смешивается с предыдущей анимацией.

## Живой кадр (петля движения)
5. `python3 loop.py squat squat "35deg 78deg 4.4m" "0m 0.8m 0m" 30deg 0.448 15` — кадры петли в out_loop/ (старт с той же доли, что и статичный кадр, 15 кадров/с).
6. `python3 anim.py squat 15` — webp/<id>-<m|f>.anim.webp (~270 КБ) и статичный <id>-<m|f>.webp с той же обрезкой (чтобы при запуске не прыгало). id добавить в EXERFLY.THUMB_ANIMS в js/data.js.
6. MP4 для карточки: из корня проекта `python3 tools/thumbs/video.py 24 <id>`, id добавить в EXERFLY.THUMB_VIDEOS.

## Камера, которая едет за человеком (28.12.2026)
Для упражнений, где есть и высокий прыжок, и поза на полу (бёрпи): после съёмки петли вместо anim.py — `python3 follow.py burpee 24 1.5`. Кадр плавно приближается, пока человек на полу; сразу пишет .anim.webp и .poster.webp, дальше video.py как обычно. Чётче, если снимать петлю в 1280x1120 (размер в r.html и loopfast.py).

## Велотренажёр и бег (29.12.2026)
Карточки снимать не с моделей сайта, а с коротких: собрать `BK_CARD=1 RUN_CARD=1 PROC_ONLY=1 PONLY=stationary_bike,treadmill_run python3 build2.py …` и положить сюда как m.glb / f.glb (петли 3 с и 1,47 с, стык без скачка). Дальше `loopfast.py 24 stationary-bike:0.03 treadmill-run:0.17` (72 и 35 кадров), .anim.webp без minimize_size (method=4), poster — кадр 0 с той же обрезкой, фото — photos.py (доли в MOMENT — для коротких моделей), MP4 — video.py 24.

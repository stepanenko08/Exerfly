# Сборка models/exercises.glb и models/exercises_f.glb

Исходники (персонажи, текстуры, старая модель со снарядами, клипы Mixamo, инструменты проверки кадрами)
лежат в `D:\Exerfly\sources-3d` — вне git. Подробная инструкция по восстановлению и сборке: `sources-3d/README.md`.

## Файлы здесь
- `build_character.py` — сборка персонажа: текстуры (3072 px), снаряды, старые клипы и клипы Mixamo (clips.json), затем запускает proc.py
- `proc.py` — решатель поз: IK рук и ног, хват за снаряд, ключи с плавной интерполяцией, короткие паузы (HOLD = 0.1 с), лёгкое «дыхание»
- `proc_ex.py` — все процедурные упражнения и снаряды (скамьи, блочная стойка, брусья, турник, жим ногами, степ, гиперэкстензия)
- `contact.py` — касание снарядов с кожей (гриф не проходит сквозь тело и не висит), правки мокап-клипов: штанга на трапециях (back_squat), гиря на полу (kettlebell_deadlift), стопы на полу без скольжения (plant_feet: все приседания), горизонтальный гриф и прямые руки (fix_overhead), кисти и гантели вне бёдер (clear_hands). Лежит рядом с build2.py
- `check.py` — проверка готовой модели: `python3 check.py full_m.glb,full_f.glb squat,lunge` печатает подъём и скольжение стоп, вход кистей и гантелей в бедро (больше 0 — входит), углы коленей, наклон грифа. Запускать в /home/claude/mx
- `lib.py`, `props.py` — вспомогательное (чтение клипов, геометрия)
- `shorts_hem.py` — шорты у женщины одним слоем с ровным нижним краем: перерисовывает текстуру вокруг подола и сглаживает бедро (запускать перед сборкой женской модели; результат — папка текстур и персонаж для build2.py, команда в sources-3d/README.md)
- `clips.json` — какие клипы Mixamo брать и как обрезать
- `muscle_overlay.py` — слои подсветки мышц (сейчас подсветка выключена и в модель не входит)

## Команда (из облачного окружения Claude, пути — см. sources-3d/README.md)
```
python3 build2.py <персонаж ath.glb> <old_model/exercises.glb> <папка текстур> <выход.glb>
```

## Новые клипы Mixamo
1. Mixamo → Download: FBX Binary, Without Skin, 30 FPS, Keyframe Reduction: none.
2. FBX → GLB: `FBX2glTF -b --anim-framerate bake30 -i "Back Squat.fbx" -o glb/Back_Squat`
3. Описать клип в clips.json: name, file, prop, from / to (кадры), pingpong.

## Хват
Пальцы: `clean/hand_rig5.py` (скелет кисти, веса, расчёт обхвата грифа по толщине пальцев). В сборке: `curl` ставит позу из hand.json, `hax` — направление грифа в кисти, `align_hands` (contact.py) ставит кисть ровно поперёк грифа в клипах из записи движения.

## Проверка пересечений со снарядами
`python3 pen.py модель_м.glb,модель_ж.glb leg_press,hip_thrust` — глубина в мм по частям тела.

## Осмотр листами кадров
`sheet_jobs.py j.json squat pullup ...` готовит задание, `sheet.py j.json [ШxВ]` снимает фазы × ракурсы для m.glb и f.glb в out/ (рядом sheet.html, model-viewer.min.js и http.server 8790). Около 1,5 мин на 19 упражнений.
`angles.py модель_м.glb,модель_ж.glb deadlift,...` — углы в локтях по ходу анимации.
`clean/hem_strip.py` — ровный край шорт и рукавов (см. sources-3d/README.md).

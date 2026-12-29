/* Exerfly — база упражнений (данные без текста).
   Тексты (названия, описание, техника, ошибки) лежат в js/lang/<язык>.js под тем же id.
   Чтобы добавить упражнение: добавьте объект сюда и тексты в каждый языковой файл.

   muscles.primary / secondary — ключи мышц (см. MUSCLE_KEYS)
   reps     — строка с числами; repsType: 'perSide' (на каждую сторону), 'sec' (секунды), 'min' (минуты), 'max' (до отказа)
   rest     — отдых в секундах: число или [от, до]; null — без отдыха
   model    — только если есть анимация в models/exercises.glb;
              phone — во сколько раз отодвинуть камеру на телефоне (по умолчанию 1.55) */

window.EXERFLY = { LANG: {} };

EXERFLY.MUSCLE_KEYS = ['chest', 'shoulders', 'biceps', 'triceps', 'forearms', 'abs', 'obliques', 'traps', 'lats', 'lower_back', 'glutes', 'quads', 'hamstrings', 'calves'];
EXERFLY.GROUP_KEYS = ['legs', 'back', 'chest', 'shoulders', 'arms', 'core', 'fullbody', 'cardio'];
EXERFLY.EQUIPMENT_KEYS = ['bodyweight', 'dumbbells', 'barbell', 'bench', 'bar', 'dips', 'machine', 'cable', 'rack', 'kettlebell', 'treadmill', 'bike'];

/* у каких упражнений есть кадр для карточки каталога: img/ex/<id>-m.webp и <id>-f.webp (рендер с 3D-моделей) */
EXERFLY.THUMB_V = '20261229b';   // менять, когда фото пересняты, — иначе браузер какое-то время показывает старые
EXERFLY.THUMBS = ['squat', 'back-squat', 'deadlift', 'romanian-deadlift', 'lunge', 'bulgarian-split-squat', 'hip-thrust', 'leg-press', 'calf-raise', 'overhead-squat', 'pistol-squat', 'kettlebell-deadlift','pullup','lat-pulldown','barbell-row','dumbbell-row','back-extension','pushup','bench-press','incline-dumbbell-press','dumbbell-fly','dips','overhead-press','lateral-raise','face-pull','barbell-curl','hammer-curl','skull-crusher','triceps-pushdown','dumbbell-curl','plank','crunch','hanging-leg-raise','bicycle-crunch','clean-and-jerk','treadmill-run', 'burpee', 'stationary-bike'];
/* у каких из них есть живой кадр (петля движения): img/ex/<id>-m.anim.webp — на компьютере при наведении, на телефоне пока карточка на экране */
/* петли в виде видео MP4 (лёгкие, работают и в Safari): файлы img/ex/<id>-<m|f>-<dark|light>.mp4; если видео не запустилось — играет .anim.webp */
EXERFLY.THUMB_VIDEOS = ['squat', 'back-squat', 'deadlift', 'romanian-deadlift', 'lunge', 'bulgarian-split-squat', 'hip-thrust', 'leg-press', 'calf-raise', 'overhead-squat', 'pistol-squat', 'kettlebell-deadlift', 'pullup', 'lat-pulldown', 'barbell-row', 'dumbbell-row', 'back-extension', 'pushup', 'bench-press', 'incline-dumbbell-press', 'dumbbell-fly', 'dips', 'overhead-press', 'lateral-raise', 'face-pull', 'barbell-curl', 'hammer-curl', 'skull-crusher', 'triceps-pushdown', 'dumbbell-curl', 'plank', 'crunch', 'hanging-leg-raise', 'bicycle-crunch', 'clean-and-jerk', 'treadmill-run', 'burpee', 'stationary-bike'];
EXERFLY.THUMB_ANIMS = ['squat', 'back-squat', 'deadlift', 'romanian-deadlift', 'lunge', 'bulgarian-split-squat', 'hip-thrust', 'leg-press', 'calf-raise', 'overhead-squat', 'pistol-squat', 'kettlebell-deadlift', 'pullup', 'lat-pulldown', 'barbell-row', 'dumbbell-row', 'back-extension', 'pushup', 'bench-press', 'incline-dumbbell-press', 'dumbbell-fly', 'dips', 'overhead-press', 'lateral-raise', 'face-pull', 'barbell-curl', 'hammer-curl', 'skull-crusher', 'triceps-pushdown', 'dumbbell-curl', 'plank', 'crunch', 'hanging-leg-raise', 'bicycle-crunch', 'clean-and-jerk', 'treadmill-run', 'burpee', 'stationary-bike'];

EXERFLY.EXERCISES = [
  /* ---------- ноги и ягодицы ---------- */
  { id: 'squat', group: 'legs', level: 1, equipment: ['bodyweight'], sets: '3', reps: '15–20', rest: 60,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'lower_back', 'abs'] },
    model: { phone: 1.75, target: '0m 0.8m 0m', orbit: '35deg 78deg 4.2m', max: '6m', variants: [{ anim: 'squat', label: 'classic' }, { anim: 'squat_arms_forward', label: 'armsForward' }] } },
  { id: 'back-squat', group: 'legs', level: 2, equipment: ['barbell', 'rack'], sets: '4', reps: '6–10', rest: [120, 180],
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'lower_back', 'abs'] },
    model: { target: '0m 0.95m 0m', orbit: '18deg 82deg 4.6m', max: '8m', variants: [{ anim: 'back_squat', label: 'classic' }] } },
  { id: 'deadlift', group: 'legs', level: 3, equipment: ['barbell'], sets: '3–4', reps: '4–6', rest: 180,
    muscles: { primary: ['glutes', 'hamstrings', 'lower_back'], secondary: ['quads', 'traps', 'lats', 'forearms', 'abs'] },
    model: { target: '0m 0.7m 0m', orbit: '55deg 78deg 4.2m', max: '7m', variants: [{ anim: 'deadlift', label: 'classic' }] } },
  { id: 'romanian-deadlift', group: 'legs', level: 2, equipment: ['barbell', 'dumbbells'], sets: '3', reps: '8–12', rest: 90,
    muscles: { primary: ['hamstrings', 'glutes'], secondary: ['lower_back', 'traps', 'forearms'] },
    model: { target: '0m 0.75m -0.1m', orbit: '65deg 80deg 4.2m', max: '7m', variants: [{ anim: 'romanian_deadlift', label: 'classic' }] } },
  { id: 'lunge', group: 'legs', level: 1, equipment: ['bodyweight', 'dumbbells'], sets: '3', reps: '10–12', repsType: 'perSide', rest: 60,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'calves', 'abs'] },
    model: { target: '0m 0.8m 0.3m', orbit: '65deg 80deg 4.6m', max: '8m', variants: [{ anim: 'lunge', label: 'withDumbbells' }, { anim: 'lunge_bodyweight', label: 'noDumbbells' }] } },
  { id: 'bulgarian-split-squat', group: 'legs', level: 2, equipment: ['bench', 'dumbbells'], sets: '3', reps: '8–10', repsType: 'perSide', rest: 90,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'calves', 'abs'] },
    model: { target: '0m 0.7m -0.4m', orbit: '75deg 82deg 4.4m', max: '7m', variants: [{ anim: 'bulgarian_split_squat', label: 'classic' }] } },
  { id: 'hip-thrust', group: 'legs', level: 2, equipment: ['barbell', 'bench'], sets: '3–4', reps: '8–12', rest: 90,
    muscles: { primary: ['glutes'], secondary: ['hamstrings', 'quads'] },
    model: { target: '0m 0.5m 0.1m', orbit: '60deg 78deg 4.4m', max: '7m', variants: [{ anim: 'hip_thrust', label: 'classic' }] } },
  { id: 'leg-press', group: 'legs', level: 1, equipment: ['machine'], sets: '3–4', reps: '10–15', rest: 90,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings'] },
    model: { target: '0m 0.75m 0.4m', orbit: '60deg 72deg 5.2m', max: '9m', variants: [{ anim: 'leg_press', label: 'classic' }] } },
  { id: 'calf-raise', group: 'legs', level: 1, equipment: ['bodyweight', 'machine'], sets: '3–4', reps: '15–20', rest: 45,
    muscles: { primary: ['calves'], secondary: [] },
    model: { target: '0m 0.8m 0.05m', orbit: '60deg 82deg 4.9m', max: '8m', variants: [{ anim: 'calf_raise', label: 'classic' }] } },

  { id: 'overhead-squat', group: 'legs', level: 3, equipment: ['barbell'], sets: '3–4', reps: '5–8', rest: 120,
    muscles: { primary: ['quads', 'glutes'], secondary: ['shoulders', 'traps', 'abs', 'lower_back', 'hamstrings'] },
    model: { target: '0m 1.05m 0m', orbit: '30deg 80deg 5.2m', max: '9m', variants: [{ anim: 'overhead_squat', label: 'classic' }] } },
  { id: 'pistol-squat', group: 'legs', level: 3, equipment: ['bodyweight'], sets: '3', reps: '5–8', repsType: 'perSide', rest: 90,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'calves', 'abs'] },
    model: { target: '0m 0.8m 0m', orbit: '70deg 80deg 4.4m', max: '8m', variants: [{ anim: 'pistol_squat', label: 'classic' }] } },
  { id: 'kettlebell-deadlift', group: 'legs', level: 1, equipment: ['kettlebell'], sets: '3', reps: '10–15', rest: 60,
    muscles: { primary: ['glutes', 'hamstrings'], secondary: ['lower_back', 'quads', 'forearms'] },
    model: { target: '0m 0.75m 0m', orbit: '60deg 80deg 4m', max: '7m', variants: [{ anim: 'kettlebell_deadlift', label: 'classic' }] } },

  /* ---------- спина ---------- */
  { id: 'pullup', group: 'back', level: 2, equipment: ['bar'], sets: '3–4', reps: '', repsType: 'max', rest: 120,
    muscles: { primary: ['lats'], secondary: ['biceps', 'traps', 'shoulders', 'forearms', 'abs'] },
    model: { phone: 1.45, target: '0m 1.25m -0.1m', orbit: '40deg 82deg 6.6m', max: '10m', variants: [{ anim: 'pullup', label: 'overhand' }] } },
  { id: 'lat-pulldown', group: 'back', level: 1, equipment: ['cable', 'machine'], sets: '3–4', reps: '10–12', rest: 90,
    muscles: { primary: ['lats'], secondary: ['biceps', 'traps', 'shoulders', 'forearms'] },
    model: { target: '0m 1.15m 0.25m', orbit: '55deg 80deg 5.7m', max: '9m', variants: [{ anim: 'lat_pulldown', label: 'classic' }] } },
  { id: 'barbell-row', group: 'back', level: 2, equipment: ['barbell'], sets: '3–4', reps: '8–10', rest: 120,
    muscles: { primary: ['lats', 'traps'], secondary: ['shoulders', 'biceps', 'lower_back', 'forearms'] },
    model: { target: '0m 0.75m -0.1m', orbit: '45deg 78deg 4.2m', max: '7m', variants: [{ anim: 'barbell_row', label: 'classic' }] } },
  { id: 'dumbbell-row', group: 'back', level: 1, equipment: ['dumbbells', 'bench'], sets: '3', reps: '10–12', repsType: 'perSide', rest: 60,
    muscles: { primary: ['lats'], secondary: ['traps', 'shoulders', 'biceps', 'forearms'] },
    model: { target: '0m 0.7m 0.1m', orbit: '60deg 75deg 4.2m', max: '7m', variants: [{ anim: 'dumbbell_row', label: 'classic' }] } },
  { id: 'back-extension', group: 'back', level: 1, equipment: ['machine'], sets: '3', reps: '12–15', rest: 60,
    muscles: { primary: ['lower_back'], secondary: ['glutes', 'hamstrings'] },
    model: { target: '0m 0.7m 0.3m', orbit: '70deg 80deg 4.6m', max: '8m', variants: [{ anim: 'back_extension', label: 'classic' }] } },

  /* ---------- грудь ---------- */
  { id: 'pushup', group: 'chest', level: 1, equipment: ['bodyweight'], sets: '3', reps: '10–20', rest: 60,
    muscles: { primary: ['chest'], secondary: ['triceps', 'shoulders', 'abs'] },
    model: { phone: 2.0, target: '0m 0.2m 0m', orbit: '42deg 72deg 4.2m', max: '7m', variants: [{ anim: 'pushup', label: 'classic' }] } },
  { id: 'bench-press', group: 'chest', level: 2, equipment: ['barbell', 'bench'], sets: '4', reps: '6–10', rest: [120, 180],
    muscles: { primary: ['chest'], secondary: ['triceps', 'shoulders'] },
    model: { phone: 1.85, target: '0m 0.65m -0.3m', orbit: '42deg 70deg 5.4m', max: '9m', variants: [{ anim: 'bench_press', label: 'classic' }] } },
  { id: 'incline-dumbbell-press', group: 'chest', level: 2, equipment: ['dumbbells', 'bench'], sets: '3–4', reps: '8–12', rest: 90,
    muscles: { primary: ['chest', 'shoulders'], secondary: ['triceps'] },
    model: { target: '0m 0.64m -0.1m', orbit: '40deg 72deg 4.2m', max: '7m', variants: [{ anim: 'incline_dumbbell_press', label: 'classic' }] } },
  { id: 'dumbbell-fly', group: 'chest', level: 1, equipment: ['dumbbells', 'bench'], sets: '3', reps: '12–15', rest: 60,
    muscles: { primary: ['chest'], secondary: ['shoulders'] },
    model: { target: '0m 0.6m -0.2m', orbit: '60deg 70deg 4.2m', max: '7m', variants: [{ anim: 'dumbbell_fly', label: 'classic' }] } },
  { id: 'dips', group: 'chest', level: 2, equipment: ['dips'], sets: '3', reps: '8–12', rest: 90,
    muscles: { primary: ['chest', 'triceps'], secondary: ['shoulders'] },
    model: { target: '0m 1.05m 0.1m', orbit: '40deg 80deg 4.8m', max: '8m', variants: [{ anim: 'dips', label: 'classic' }] } },

  /* ---------- плечи ---------- */
  { id: 'overhead-press', group: 'shoulders', level: 2, equipment: ['barbell'], sets: '4', reps: '6–10', rest: 120,
    muscles: { primary: ['shoulders'], secondary: ['triceps', 'traps', 'abs'] },
    model: { target: '0m 1.1m 0m', orbit: '40deg 80deg 5.1m', max: '8m', variants: [{ anim: 'overhead_press', label: 'classic' }] } },
  { id: 'lateral-raise', group: 'shoulders', level: 1, equipment: ['dumbbells'], sets: '3–4', reps: '12–15', rest: 60,
    muscles: { primary: ['shoulders'], secondary: ['traps'] },
    model: { target: '0m 1m 0m', orbit: '20deg 80deg 4.8m', max: '7m', variants: [{ anim: 'lateral_raise', label: 'classic' }] } },
  { id: 'face-pull', group: 'shoulders', level: 1, equipment: ['cable'], sets: '3', reps: '15', rest: 60,
    muscles: { primary: ['shoulders', 'traps'], secondary: [] },
    model: { target: '0m 1.1m 0.3m', orbit: '55deg 83deg 6m', max: '9m', variants: [{ anim: 'face_pull', label: 'classic' }] } },

  /* ---------- руки ---------- */
  { id: 'barbell-curl', group: 'arms', level: 1, equipment: ['barbell'], sets: '3', reps: '10–12', rest: 60,
    muscles: { primary: ['biceps'], secondary: ['forearms'] },
    model: { target: '0m 0.95m 0m', orbit: '30deg 82deg 4.2m', max: '7m', variants: [{ anim: 'barbell_curl', label: 'classic' }] } },
  { id: 'hammer-curl', group: 'arms', level: 1, equipment: ['dumbbells'], sets: '3', reps: '10–12', rest: 60,
    muscles: { primary: ['forearms', 'biceps'], secondary: [] },
    model: { target: '0m 0.9m 0m', orbit: '30deg 82deg 4.2m', max: '7m', variants: [{ anim: 'hammer_curl', label: 'classic' }] } },
  { id: 'skull-crusher', group: 'arms', level: 2, equipment: ['barbell', 'bench'], sets: '3', reps: '10–12', rest: 60,
    muscles: { primary: ['triceps'], secondary: [] },
    model: { target: '0m 0.7m -0.42m', orbit: '75deg 75deg 4.6m', max: '7m', minPhi: 60, variants: [{ anim: 'skull_crusher', label: 'classic' }] } },
  { id: 'triceps-pushdown', group: 'arms', level: 1, equipment: ['cable'], sets: '3', reps: '12–15', rest: 60,
    muscles: { primary: ['triceps'], secondary: [] },
    model: { target: '0m 1.1m 0.22m', orbit: '58deg 82deg 5.6m', max: '9m', variants: [{ anim: 'triceps_pushdown', label: 'classic' }] } },

  { id: 'dumbbell-curl', group: 'arms', level: 1, equipment: ['dumbbells'], sets: '3', reps: '10–12', repsType: 'perSide', rest: 60,
    muscles: { primary: ['biceps'], secondary: ['forearms'] },
    model: { phone: 1.75, target: '0m 0.9m 0m', orbit: '30deg 82deg 4.2m', max: '7m', variants: [{ anim: 'dumbbell_curl', label: 'classic' }] } },

  /* ---------- пресс и кор ---------- */
  { id: 'plank', group: 'core', level: 1, equipment: ['bodyweight'], sets: '3', reps: '30–60', repsType: 'sec', rest: 45,
    muscles: { primary: ['abs'], secondary: ['obliques', 'shoulders', 'glutes', 'lower_back'] },
    model: { phone: 2.4, target: '0m 0.25m -0.24m', orbit: '50deg 74deg 4.0m', max: '7m', variants: [{ anim: 'plank', label: 'straightArms' }, { anim: 'plank_forearm', label: 'onForearms' }] } },
  { id: 'crunch', group: 'core', level: 1, equipment: ['bodyweight'], sets: '3', reps: '15–20', rest: 45,
    muscles: { primary: ['abs'], secondary: ['obliques'] },
    model: { phone: 2.1, target: '0m 0.2m -0.2m', orbit: '52deg 68deg 3.9m', max: '7m', variants: [{ anim: 'crunch', label: 'classic' }] } },
  { id: 'hanging-leg-raise', group: 'core', level: 3, equipment: ['bar'], sets: '3', reps: '8–12', rest: 90,
    muscles: { primary: ['abs'], secondary: ['obliques', 'forearms'] },
    model: { phone: 1.45, target: '0m 1.18m -0.1m', orbit: '50deg 82deg 6.3m', max: '9m', variants: [{ anim: 'hanging_leg_raise', label: 'classic' }] } },
  { id: 'bicycle-crunch', group: 'core', level: 1, equipment: ['bodyweight'], sets: '3', reps: '15–20', repsType: 'perSide', rest: 45,
    muscles: { primary: ['abs', 'obliques'], secondary: [] },
    model: { phone: 2.1, target: '0m 0.25m 0m', orbit: '50deg 66deg 3.9m', max: '7m', variants: [{ anim: 'bicycle_crunch', label: 'classic' }] } },

  /* ---------- всё тело ---------- */
  { id: 'clean-and-jerk', group: 'fullbody', level: 3, equipment: ['barbell'], sets: '5', reps: '1–3', rest: [120, 180],
    muscles: { primary: ['quads', 'glutes', 'hamstrings', 'shoulders', 'traps'], secondary: ['triceps', 'lower_back', 'abs', 'calves'] },
    model: { target: '0m 1m 0.2m', orbit: '48deg 80deg 5.6m', max: '9m', variants: [{ anim: 'clean_and_jerk', label: 'classic' }] } },
  { id: 'burpee', group: 'fullbody', level: 2, equipment: ['bodyweight'], sets: '3', reps: '8–12', rest: 90,
    muscles: { primary: ['chest', 'quads', 'glutes'], secondary: ['shoulders', 'triceps', 'abs', 'hamstrings', 'calves'] },
    model: { phone: 1.2, target: '0m 0.86m -0.1m', orbit: '68deg 82deg 5.6m', max: '9m', variants: [{ anim: 'burpee', label: 'classic' }] } },

  /* ---------- кардио ---------- */
  { id: 'treadmill-run', group: 'cardio', level: 1, equipment: ['treadmill'], sets: '1', reps: '20–30', repsType: 'min', rest: null,
    muscles: { primary: ['quads', 'hamstrings', 'glutes', 'calves'], secondary: ['abs'] },
    model: { target: '0m 0.9m -0.05m', orbit: '115deg 74deg 5.8m', max: '10m', variants: [{ anim: 'treadmill_run', label: 'classic' }] } },
  { id: 'stationary-bike', group: 'cardio', level: 1, equipment: ['bike'], sets: '1', reps: '20–30', repsType: 'min', rest: null,
    muscles: { primary: ['quads', 'glutes'], secondary: ['hamstrings', 'calves'] },
    model: { phone: 1.25, desk: 1.12, target: '0m 0.85m 0.05m', orbit: '80deg 66deg 5m', max: '9m', variants: [{ anim: 'stationary_bike', label: 'classic' }] } }
];

/* Дыхание в плеере: по каждой анимации — с какой доли петли (0…1) начинается фаза.
   e — выдох (усилие), i — вдох (возврат), 's' — ровное дыхание (бег, планка и т.п.).
   Посчитано по движению модели скриптом (tools/anim/breath.py); после пересборки 3D — пересчитать. */
EXERFLY.BREATH = {
  pushup: 'e0 i.439',
  squat: 'i0 e.438 i.821',
  squat_arms_forward: 'i0 e.489',
  bench_press: 'i0 e.518',
  pullup: 'e0 i.377 e.877',
  back_squat: 'i0 e.551',
  dumbbell_curl: 'e0 i.222 e.481 i.722',
  bicycle_crunch: 's',
  clean_and_jerk: 'e0 i.18 e.236 i.35 e.44 i.55 e.72 i.86',
  burpee: 'i0 e.213 i.315 e.433 i.559 e.676 i.841',
  treadmill_run: 's', stationary_bike: 's',
  kettlebell_deadlift: 'e0 i.456',
  overhead_squat: 'i0 e.482',
  pistol_squat: 'e0 i.215 e.517 i.723',
  plank: 's', plank_forearm: 's',
  deadlift: 'i0 e.5',
  lunge: 'i0 e.223 i.472 e.723', lunge_bodyweight: 'i0 e.223 i.472 e.723',
  overhead_press: 'e0 i.415',
  lateral_raise: 'e0 i.408',
  incline_dumbbell_press: 'e0 i.375',
  romanian_deadlift: 'i0 e.56',
  barbell_row: 'e0 i.402',
  barbell_curl: 'e0 i.409',
  hammer_curl: 'e0 i.222 e.481 i.722',
  crunch: 'e0 i.402',
  dumbbell_fly: 'i0 e.5',
  skull_crusher: 'i0 e.506',
  dumbbell_row: 'e0 i.414',
  bulgarian_split_squat: 'i0 e.493',
  hip_thrust: 'e0 i.429',
  triceps_pushdown: 'e0 i.378',
  face_pull: 'e0 i.437',
  lat_pulldown: 'e0 i.421',
  dips: 'i0 e.518',
  hanging_leg_raise: 'e0 i.414',
  calf_raise: 'e0 i.578',
  leg_press: 'i0 e.53',
  back_extension: 'i0 e.493'
};

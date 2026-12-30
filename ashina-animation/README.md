# АШИНА: РОЖДЕНИЕ ЛЕГЕНДЫ · Version 1

Анимационный короткометражный фильм, который целиком собирается из этого репозитория: сценарий → кадры → голос → музыка → монтаж → контроль → MP4.

| | |
|---|---|
| **Фильм с прологом** | `renders/ASHINA_v1_prologue_1080p.mp4` — 6:30: пролог «Легенда о волчице» (2:02) и сразу за ним фильм, одна рассказчица |
| Только фильм | `renders/ASHINA_v1_1080p.mp4` — 4:28, 1920×1080, 24 к/с, русский закадровый голос (рассказчица Сара) |
| Только пролог | `renders/PROLOGUE_1080p.mp4`; все картины на одном листе — [`storyboard.jpg`](versions/v1_prologue/storyboard.jpg), по отдельности — `versions/v1_prologue/images/`; сценарий, тайминг и музыка — [`versions/v1_prologue/PROLOGUE.md`](versions/v1_prologue/PROLOGUE.md) |
| Сценарий | [`story/script.md`](story/script.md) |
| Shot list и раскадровка | [`versions/v1/SHOTLIST.md`](versions/v1/SHOTLIST.md), `versions/v1/storyboard/` |
| Персонажи и места | `versions/v1/characters/`, `versions/v1/environments/` |
| Промпты для AI-видео | `versions/v1/prompts/shots/<кадр>.md` — 36 разных, по 13 полей |
| Отчёты о качестве | фильм — `renders/qc/report.md`, пролог и стык — `renders/qc/prologue.md` |
| Авторство и лицензии | [`CREDITS.md`](CREDITS.md) |

> Это художественная адаптация одной из версий предания, а не доказанная история. Что взято из хроник и что придумано, написано в конце сценария.

## Чем сделаны кадры
Все 36 кадров V1 анимированы собственным 3D-движком проекта (`engine/`). У волчицы, людей и лошадей есть скелет и походка с планировщиком шагов: стопа фиксируется на земле, поэтому лапы не скользят (измерено, см. отчёт). Картинка дорисовывается под анимацию: контур, ступенчатые тени, гуашевый фон.

**AI-видеогенератор в V1 не использован.** Доступный ElevenLabs Flows (Veo, Seedance) отвечает `paid_plan_required`: нужен тариф Pro. Промпты и адаптер готовы, кадры можно заменять по одному.

## Пролог «Легенда о волчице»
Девять неподвижных иллюстраций под рассказчика; в самих картинах не движется ничего, меняется только свет перехода. Фильм при этом не тронут: пролог живёт отдельно в `versions/v1_prologue/`, а склейка идёт встык с кадром 001.

```bash
python -m pipeline.build --version v1_prologue     # озвучка (если её нет) → звук → пролог → склейка с фильмом → контроль
python -m pipeline.prologue --still 45,104         # быстрый просмотр кадров
python -m adapters.illustration --id P4 --seed 3   # переписать одну картину локальной моделью
```
- **Поменять картину:** промпт в `versions/v1_prologue/prompts/<id>.md`, готовый PNG (16:9) положить в `versions/v1_prologue/images/<id>.png`. Переход сам подстроится под новую картину. Как написаны нынешние картины (зёрна, правки) — `versions/v1_prologue/prompts/recipe.yaml`. Если меняете P8, пересчитайте тень над волчицей: `python -m pipeline.prologue_veil --at <центр x,y> --size <ширина,высота>`.
- **Поменять хронометраж:** `versions/v1_prologue/timeline.yaml`; музыка и голос привязаны к нему.
- **Поменять текст:** `story/prologue.yaml`, затем `python -m pipeline.voice --version v1_prologue --force` (тратит лимит ElevenLabs).
- **Вставить в игру или на сайт:** папка `web/legend/` (3,2 МБ: картины, звук, субтитры, плеер). Скопируйте её рядом со страницей под именем `legend`, подключите `legend.data.js` и `legend.js`, по нажатию кнопки вызовите `Legend.play({end(){…}})`. Пример — `web/legend/demo.html`, пересборка — `python -m pipeline.web_legend`.

## Фильм в игре или на сайте
Папка `web/film/` (около 35 МБ): семь глав фильма со звуком и субтитрами (`1.mp4`…`7.mp4`) и двадцать коротких немых петель для картин. Скопируйте её рядом со страницей под именем `film`, подключите `film.data.js` и `film.js`.
- `Film.play(3, {end(){…}})` показывает третью главу на весь экран; вызывать по нажатию кнопки.
- `Film.loop(блок, 'smith')` оживляет картину; обычный кадр `film/smith.jpg` ставит сама страница, он же остаётся, если видео не загрузилось.

Где резать главы и какие кадры брать для петель, описано в начале `pipeline/web_film.py`; пересборка — `python -m pipeline.web_film`, около двух минут.

## Голос рассказчика
И пролог, и фильм читает одна рассказчица, Сара. Другие записи лежат рядом; голос выбирает строка `voice:` в монтажном листе версии.

| Запись | Папка в `assets/voice/` |
|---|---|
| Пролог: Сара (стоит), Лили, Матильда, мужской голос | `v1_prologue_sarah`, `v1_prologue_lily`, `v1_prologue_matilda`, `v1_prologue` |
| Фильм: Сара (стоит), мужской голос | `v1_sarah`, `v1` |

После смены голоса картинку пересчитывать не нужно:
```bash
python -m audio.mix --version v1 && python -m pipeline.edit --audio     # новый звук в готовый фильм
```

## Команды
```bash
pip install -r requirements.txt
python -m pipeline.build                       # весь фильм; готовое пропускается
python -m pipeline.farm --shots 203 --force    # пересчитать один кадр
python -m pipeline.build --from audio          # только звук, монтаж, контроль
python -m pipeline.edit --master --size 300 --out renders/tmp/big.mp4   # тот же фильм с меньшим сжатием
python -m pipeline.render --shot 203 --still 2,6 --w 960 --h 540   # быстрый просмотр
```
Без видеокарты полный рендер идёт около полутора часов на 4 ядрах.

## Этапы
| Этап | Где |
|---|---|
| 1. Сценарий | `story/script.md`, `story/narration.yaml` |
| 2. Раскадровка | `versions/v1/storyboard/` (`pipeline.storyboard`) |
| 3. Shot list и хронометраж | `versions/v1/timeline.yaml` → `SHOTLIST.md` |
| 4. Персонажи | `versions/v1/cast.py` → `characters/` (`pipeline.sheets`) |
| 5. Окружения | `engine/world.py`, `versions/v1/looks.py` → `environments/` |
| 6. Ключевые кадры и анимация | `versions/v1/shots/scene*.py`, `engine/` |
| 7. Промпты | `versions/v1/prompts/` (`pipeline.prompts`) |
| 8. Генерация видео | `adapters/video.py` (платно) или `pipeline.farm` (локально) |
| 9. Озвучка | `adapters/voice.py`, `pipeline.voice` → `assets/voice/v1_sarah/` (рассказчица), `assets/voice/v1/` (первая, мужская запись) |
| 10. Музыка | `audio/score.py`, `audio/instruments.py` |
| 11. Звуковой дизайн | `audio/sfx.py`, шаги берутся из анимации (`pipeline.motion`) |
| 12. Монтаж | `pipeline/edit.py` |
| 13. Цвет и сведение | цвет в `looks.py`, звук в `audio/mix.py` + `versions/v1/mix.yaml` |
| 14. Контроль и экспорт | `pipeline/qc.py` → `renders/qc/` |

## Заменить кадр на AI-видео
1. **Через адаптер** (тариф ElevenLabs Pro и выше, ключ в `ELEVENLABS_API_KEY`):
   ```bash
   python -m adapters.video --shot 203                        # показать запрос, ничего не тратя
   python -m adapters.video --shot 203 --send --from-engine   # платно; первый кадр берётся из рендера, чтобы сохранить дизайн
   ```
2. **Любым другим сервисом вручную:** промпт из `versions/v1/prompts/shots/203.md`, готовый клип положить в `assets/clips/v1/203.mp4`.

Затем `python -m pipeline.build --from edit`. Монтаж возьмёт клип вместо рендера, подгонит размер, частоту и длину; звук не сдвинется.
Скачивание готового ролика из Flows проверить было нельзя (нужен платный тариф), остальная часть адаптера проверена на живом сервере.

## Version 2 в другом стиле
Общее и стилевое разделены: `story/`, `pipeline/`, `audio/`, `adapters/` от стиля не зависят, а всё, что видно на экране, лежит в `versions/v1/`.

1. Создать `versions/v2/` со своими `timeline.yaml`, `shots/`, `cast.py`, `looks.py`, `prompts/`, `mix.yaml`.
2. Если картинка целиком из генератора — хватит `timeline.yaml`, `prompts/`, `mix.yaml`, короткого класса с длительностью на каждый кадр и клипов в `assets/clips/v2/`.
3. Голос: скопировать `assets/voice/v1_sarah` или записать новый: `python -m pipeline.voice --version v2`.
4. `python -m pipeline.build --version v2`. V1 при этом не меняется.

V2 не начата — это сделано намеренно.

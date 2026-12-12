# Аркадий Паровозов против Хоумлендера

**Основной движок: Unreal Engine 5.6.** GitHub — единственное хранилище проекта и платформа автоматизации.

## Сценарий фильма
- [SCREENPLAY_RU.md](SCREENPLAY_RU.md) — полный русский сценарий из 41 эпизода, целевой хронометраж ровно 30:00.
- Финальный эпизод 41 занимает 29:40–30:00: зелёный портал, загадочный силуэт и «Продолжение следует».
- [CINEMATIC_ASSEMBLY.md](CINEMATIC_ASSEMBLY.md) — текущий статус постановки и ограничения производства.
- [DEMO_SCENE.md](DEMO_SCENE.md) — состав и запуск отдельной 35-секундной демо-сцены станции.

## Что уже есть
- ArkadyVsHomelander.uproject — проект UE5.6.
- Source/ArkadyFilm/ — C++ модуль и цели Game/Editor.
- Content/Python/film_shot_plan.json — 41 эпизод и 41 соответствующий camera shot; 43 200 кадров при 24 fps.
- Content/Python/create_film_sequence.py — генератор greybox-локаций, камер и Sequencer.
- .github/workflows/ue5-preflight.yml — проверка структуры проекта, сценария и непрерывности 30-минутной временной шкалы.
- build/ — вспомогательная генерация озвучки и аниматика.

## Запуск greybox
Открой проект в Unreal Engine 5.6 и выполни Content/Python/create_film_sequence.py через Tools → Execute Python Script. Скрипт создаёт уровень /Game/Maps/FilmMaster, шесть серых blockout-локаций и последовательность /Game/Cinematics/LS_Film_Master с 41 монтажным отрезком.

## Демо-сцена
Открой `DEMO_SCENE.md` и выполни `Content/Python/create_demo_scene.py` в UE 5.6. Будут созданы `/Game/Maps/Demo_Station` и `/Game/Cinematics/LS_Demo_Station` (35 секунд, 24 fps). Это отдельная greybox-сцена; основной 30-минутный сценарий и его таймлайн не изменяются.

## Ограничения
Greybox — только постановочная основа, а не готовый фильм. Финальные модели персонажей, риги, анимация, материалы, освещение, VFX, синхронизация диалогов и рендер ещё не сделаны. Обычный GitHub Actions runner не содержит UE5 или выделенного GPU и не может выполнить редакторский рендер.

Fish Audio API key должен храниться только в GitHub Actions Secrets как FISH_API_KEY.

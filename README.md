# Аркадий Паровозов против Хоумлендера

**Основной движок: Unreal Engine 5.6.** GitHub — единственное хранилище проекта и платформа автоматизации.

## Что уже есть
- ArkadyVsHomelander.uproject — проект UE5.
- Source/ArkadyFilm/ — C++ модуль и цели Game/Editor.
- Content/Python/film_shot_plan.json — шесть локаций и план камер.
- Content/Python/create_film_sequence.py — генератор greybox-сцен, камер и Sequencer.
- CINEMATIC_ASSEMBLY.md — инструкция запуска генератора в UE5.
- .github/workflows/ue5-preflight.yml — проверка структуры проекта и исходников.
- build/ — вспомогательная генерация озвучки и аниматика.

## Запуск первой сцены
Открой проект в Unreal Engine 5.6 и выполни Content/Python/create_film_sequence.py через Tools → Execute Python Script. Скрипт создаёт уровень /Game/Maps/FilmMaster, шесть серых blockout-локаций и последовательность /Game/Cinematics/LS_Film_Master.

## Ограничения
Созданный greybox — только постановочная основа. Финальные модели персонажей, риги, анимация, материалы, освещение, VFX, синхронизация диалогов и рендер ещё не сделаны. Обычный бесплатный GitHub Actions runner не содержит UE5 или выделенного GPU и не может выполнить редакторский рендер.

Fish Audio API key должен храниться только в GitHub Actions Secrets как FISH_API_KEY.

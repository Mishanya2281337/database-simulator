# АРМ администратора аквапарка «Волна»

Мобильное автоматизированное рабочее место администратора аквапарка на Android
с локальной реляционной базой данных SQLite. Курсовой проект по дисциплине
«Базы данных».

Приложение работает автономно, без сервера и сети: база данных поставляется
вместе с APK, копируется во внутренний каталог при первом запуске и сохраняет
изменения между перезапусками.

<p align="center">
  <img src="docs/screenshots/01_dashboard.png" width="260" alt="Главный экран">
  <img src="docs/screenshots/02_incidents.png" width="260" alt="Журнал происшествий">
  <img src="docs/screenshots/03_incident_detail.png" width="260" alt="Карточка происшествия">
</p>

## Возможности

- Главный экран с оперативными показателями: открытые происшествия, высокая
  критичность, перегруженные зоны, просроченные проверки оборудования.
- Журнал происшествий с поиском, фильтрами по статусу, критичности и периоду
  (7/30/90 дней, произвольные даты или «Все»), сортировкой по дате, критичности
  и длительности, кнопкой сброса фильтров.
- Регистрация происшествия с выбором зоны, типа и оборудования, проверкой
  описания и автоматической подстановкой критичности.
- Карточка происшествия с полной историей событий и действиями по статусу.
- Жизненный цикл `new → in_progress → resolved → closed` с возможностью
  вернуть происшествие из `resolved` в `in_progress`.
- Раздел «Зоны»: загрузка в процентах, добавление, редактирование названия,
  типа, площади, вместимости и статуса, удаление несвязанных зон.
- Раздел «Смены»: недельное расписание, назначение смен с произвольным временем
  и длительностью 1–12 ч, подтверждение отмены, запрет пересечений и
  назначения неактивным сотрудникам.
- Справочники «Сотрудники и оборудование»: просмотр, добавление и
  редактирование записей.
- Три отчёта: оперативный, сводный и проблемный (включая Q03, Q05–Q09);
  экспорт в CSV (UTF-8 BOM, разделитель `;`, передача через FileProvider).
- Восстановление демонстрационных данных из настроек; автоматическое
  обновление локальной демо-базы при смене версии БД в APK.
- Понятные сообщения об ошибках, подтверждения опасных действий, сохранение
  введённых данных при повороте экрана и пустые состояния.

## Стек

| Компонент | Версия / решение |
|---|---|
| Язык | Kotlin 2.0.21 |
| UI | Jetpack Compose, Material 3 (BOM 2024.09.03) |
| Навигация | Navigation Compose 2.8.2 |
| Состояние | ViewModel + StateFlow |
| СУБД | SQLite, `android.database.sqlite`, без ORM |
| Сборка | AGP 8.5.2, Gradle 8.7, JDK 17 |
| minSdk / targetSdk | 26 / 34 (Android 8.0+) |
| Тесты | JUnit 4, Robolectric 4.13 (NATIVE SQLite и графика) |

## База данных

Схема приведена к третьей нормальной форме и содержит 10 таблиц:

`positions`, `staff`, `zones`, `equipment`, `shifts`, `incident_types`,
`incidents`, `incident_events`, `attendance`, `equipment_checks`.

Демонстрационное наполнение: **64 происшествия**, **186 событий истории**,
270 смен, 1080 замеров посещаемости, 48 проверок оборудования.

Целостность обеспечивают:

- первичные, внешние и уникальные ключи, ограничения `CHECK`;
- 13 триггеров: допустимые переходы статуса, неизменяемость реквизитов
  происшествия, запрет удаления происшествий, пересечение смен, активность
  сотрудника при INSERT и UPDATE, удаление только будущих смен, неизменяемость
  решения закрытого происшествия, защита истории событий от UPDATE/DELETE,
  принадлежность оборудования зоне происшествия;
- 3 представления: `v_incident_overview`, `v_zone_load`, `v_equipment_due`;
- 6 индексов; использование `idx_incidents_status_opened` подтверждено
  `EXPLAIN QUERY PLAN`.

Подробнее: [`db/01_schema.sql`](db/01_schema.sql),
[`docs/diagrams/er.png`](docs/diagrams/er.png),
[`docs/diagrams/logical.png`](docs/diagrams/logical.png).

## Структура проекта

```
app/src/main/java/ru/waterpark/admin
├── MainActivity.kt, WaterparkApp.kt
├── data        DatabaseManager, WaterparkRepository, Models, CsvExporter
├── ui          экраны, компоненты, тема, навигация
├── vm          9 ViewModel экранов
└── util        форматирование дат, статусов, длительностей
db              01_schema.sql, 02_seed.sql, 03_queries.sql, 04_reports.sql, 05_demo_operations.sql
docs            пояснительная записка, диаграммы, скриншоты, протоколы
tools           генератор данных, сборка БД, тесты, отрисовка диаграмм
```

## Сборка и установка

Требуются JDK 17 и Android SDK с `platforms;android-34` и
`build-tools;34.0.0`.

```bat
set JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-17.0.17.10-hotspot
set ANDROID_HOME=E:\Android\sdk

gradlew.bat assembleDebug
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

Готовый отладочный APK:
`app/build/outputs/apk/debug/app-debug.apk`.

## Тесты

Все проверки воспроизводимы и работают на копиях демонстрационной базы.

| Набор | Проверок | Команда |
|---|---:|---|
| База данных (Python, sqlite3) | 24 | `python tools\test_database.py` |
| Репозиторий (JUnit + Robolectric, NATIVE SQLite) | 17 | `gradlew.bat testDebugUnitTest` |
| UI-тесты и скриншоты (Robolectric, NATIVE графика) | 8 | `gradlew.bat testDebugUnitTest` |
| SQL-запросы и отчёты | 13 | `python tools\run_queries.py` |

Протокол проверок базы: [`docs/test_results.txt`](docs/test_results.txt).
Сводный протокол: [`docs/test_report.md`](docs/test_report.md).

## SQL-скрипты

| Файл | Содержание |
|---|---|
| `db/01_schema.sql` | DDL, ограничения, триггеры, индексы, представления |
| `db/02_seed.sql` | демонстрационное наполнение |
| `db/03_queries.sql` | 13 запросов по категориям задания + EXPLAIN |
| `db/04_reports.sql` | SQL трёх отчётов |
| `db/05_demo_operations.sql` | демонстрационные операции и транзакции |

Пересборка базы и встроенной копии в APK:

```bat
python tools\generate_seed.py
python tools\build_db.py
```

## Документация

- [Пояснительная записка (DOCX)](docs/Пояснительная_записка_АРМ_аквапарка.docx)
- [Пояснительная записка (PDF)](docs/Пояснительная_записка_АРМ_аквапарка.pdf)
- [Бланк задания](docs/Бланк_задания_Клименко.docx)
- [ER-модель](docs/diagrams/er.png)
- [Логическая модель](docs/diagrams/logical.png)
- [Архитектура приложения](docs/diagrams/architecture.png)
- [Жизненный цикл происшествия](docs/diagrams/status.png)
- [Скриншоты](docs/screenshots)

## Ссылка на репозиторий

Репозиторий: <https://github.com/Mishanya2281337/database-simulator>

<p align="center">
  <img src="docs/diagrams/github_qr.png" width="200" alt="QR-код репозитория">
</p>

## Автор

Клименко М.С., группа ИИ-28.

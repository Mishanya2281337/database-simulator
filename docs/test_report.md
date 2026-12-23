# Сводный протокол тестирования

**Проект:** АРМ администратора аквапарка «Волна»  
**Дата:** 23.12.2026  
**Среда:** Windows, JDK 17.0.17, Android SDK 34, Gradle 8.7,
Robolectric 4.13 (NATIVE SQLite, NATIVE графика), Python 3.14

Все проверки выполняются на копиях демонстрационной базы, поэтому рабочие
данные не изменяются. Общее число автоматических проверок — **62**,
пройдено — **62**, ошибок — **0**.

## 1. Проверки базы данных — 24/24 PASS

Скрипт: `python tools\test_database.py`  
Протокол с ожидаемыми и фактическими значениями:
[`test_results.txt`](test_results.txt).

| ID | Проверка | Результат |
|---|---|---|
| T01 | Успешная транзакция: решение происшествия + запись истории | PASS |
| T02 | Откат транзакции при недопустимом переходе `new→closed` | PASS |
| T03 | Откат при нарушении `CHECK criticality` | PASS |
| T04 | Пересечение смен одного сотрудника | PASS |
| T05 | Удаление будущей смены (разрешено) | PASS |
| T06 | Удаление прошедшей смены (запрещено) | PASS |
| T07 | Удаление зоны со связанными происшествиями | PASS |
| T08 | Дублирование уникального телефона | PASS |
| T09 | Ссылка на несуществующую зону | PASS |
| T10 | Вместимость зоны должна быть больше нуля | PASS |
| T11 | Окончание смены раньше начала | PASS |
| T12 | Недопустимый переход `new→closed` | PASS |
| T13 | Изменение зоны зарегистрированного происшествия | PASS |
| T14 | Удаление исторического происшествия | PASS |
| T15 | Дублирование замера посещаемости | PASS |
| T16 | Смена неактивному сотруднику | PASS |
| T17 | Формат кода оборудования | PASS |
| T18 | Целостность демонстрационной БД (`integrity_check=ok`, FK=OK, 64 происшествия) | PASS |
| T19 | Решение закрытого происшествия неизменяемо | PASS |
| T20 | Изменение записи журнала событий запрещено | PASS |
| T21 | Удаление записи журнала событий запрещено | PASS |
| T22 | Назначение неактивного сотрудника через UPDATE запрещено | PASS |
| T23 | Оборудование происшествия относится к его зоне | PASS |
| T24 | Возраст происшествия считается по локальному времени | PASS |

Итог протокола: **ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ**.

## 2. Тесты репозитория — 17/17 PASS

Команда: `gradlew.bat testDebugUnitTest`  
Класс: `ru.waterpark.admin.RepositoryTest`  
Режим: `@SQLiteMode(NATIVE)` — используются реальные триггеры, представления
и транзакции SQLite.

| № | Тест | Проверяемое поведение | Результат |
|---|---|---|---|
| A01 | dashboard returns seeded statistics | Показатели главного экрана | PASS |
| A02 | incidents support status filter search and sorting | Фильтры, поиск, сортировка | PASS |
| A03 | incident card contains events and details | Реквизиты и история | PASS |
| A04 | create incident writes incident and history atomically | Транзакция регистрации | PASS |
| A05 | status workflow new to in progress to resolved to closed | Полный жизненный цикл | PASS |
| A06 | invalid status transition is rejected | Отказ при `new→closed` | PASS |
| A07 | zones are loaded with current load and cannot be deleted | Загрузка и запрет удаления | PASS |
| A08 | add and update zone validates values | Валидация зоны | PASS |
| A09 | shift overlap is rejected by database trigger | Пересечение смен | PASS |
| A10 | past shift cannot be deleted | Защита прошедшей смены | PASS |
| A11 | reports are built from database | Три отчёта | PASS |
| A12 | data persists after database manager reopen | Сохранение после перезапуска | PASS |
| A13 | CSV export writes BOM and report rows | Экспорт CSV | PASS |
| A14 | formats produce readable values | Форматирование | PASS |
| A15 | database integrity is valid | Целостность | PASS |
| A16 | current admin and local incident age are computed from database | Текущий администратор и локальное время | PASS |
| A17 | staff and equipment can be added and edited | Справочники сотрудников и оборудования | PASS |

## 3. UI-тесты и скриншоты — 8/8 PASS

Класс: `ru.waterpark.admin.ScreenshotTest`  
Режим: `@GraphicsMode(NATIVE)`, экран 411×891 dp, xxhdpi.

| № | Тест | Экран | Скриншот | Результат |
|---|---|---|---|---|
| U01 | dashboardScreen | Главный экран | `screenshots/01_dashboard.png` | PASS |
| U02 | incidentsScreen | Журнал происшествий | `screenshots/02_incidents.png` | PASS |
| U03 | incidentDetailScreen | Карточка происшествия | `screenshots/03_incident_detail.png` | PASS |
| U04 | createIncidentScreen | Форма регистрации | `screenshots/04_create_incident.png` | PASS |
| U05 | zonesScreen | Зоны | `screenshots/05_zones.png` | PASS |
| U06 | shiftsScreen | Смены | `screenshots/06_shifts.png` | PASS |
| U07 | reportsScreens | Три отчёта | `screenshots/07–09_*.png` | PASS |
| U08 | settingsScreen | Настройки | `screenshots/10_settings.png` | PASS |

Скриншоты сохранены в каталоге [`screenshots`](screenshots).

## 4. SQL-запросы и отчёты — 13/13

Команда: `python tools\run_queries.py`. Все запросы выполняются и возвращают
данные; Q10–Q12 демонстрируются в `db/05_demo_operations.sql`.

| Запрос | Категория | Результат |
|---|---|---|
| Q01 | Выборка с условиями и сортировкой | выполнен |
| Q02 | Выборка с условиями и сортировкой | выполнен |
| Q03 | Соединение таблиц | выполнен |
| Q04 | Соединение таблиц | выполнен |
| Q05 | Соединение 4 таблиц | выполнен |
| Q06 | GROUP BY + HAVING | выполнен |
| Q07 | GROUP BY + HAVING | выполнен |
| Q08 | CTE / подзапрос | выполнен |
| Q09 | NOT EXISTS (зона без происшествий) | выполнен |
| Q10 | INSERT | выполнен |
| Q11 | UPDATE | выполнен |
| Q12 | DELETE | выполнен |
| Q13 | Представление + индекс + EXPLAIN | выполнен |

План Q13 содержит
`SEARCH i USING INDEX idx_incidents_status_opened (status=?)`, что
подтверждает использование обоснованного индекса.

## 5. Ограничения среды

Аппаратная виртуализация на рабочей машине отключена, поэтому эмулятор
Android недоступен. Проверка интерфейса выполнена UI-тестами Robolectric с
нативной графикой и скриншотами; APK собран и готов к установке на реальное
устройство.

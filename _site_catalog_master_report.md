# Master report — полный аудит каталогов

Дата: 2026-12-03  
Источник: `_audit_site_catalog.py` → `data/_site_catalog_audit.json` + wheel rebuild + `tools/_audit_ach_coverage.js`

## Итог

| Приоритет | Было (первый прогон) | После фиксов |
|---|---:|---:|
| **P0** | 0 | **0** |
| **P1** | 28 | **0** |
| **P2** | 4 | **13** (в основном известные twins/stubs) |

Каталоги: wiki **4440**, titles **1065**, shop **444**, achievements **382**.

## Что проверили

- Полнота полей гида (имя, image, dead `descriptionLinks`)
- Same-name twins / wrong twin на значках
- Kinds вне UI-групп
- Магазин: иконки, unavailable
- Колесо: `guideId` / thumbs / ambiguous
- Ach coverage (matcher + notes + hasAchievement)
- Алиса: упоминания в тексте (529)

## P0 — неверная информация

**Не найдено.** Ранее известные ошибки (НЛО×2, крылья 5243 на «Владыке севера») уже исправлены в данных и матчере (`isWeakerSameNameTwin`).

## P1 — исправлено в этом прогоне

1. **Колесо без guideId (18→0)**  
   В [`_build_wheel_data.py`](_build_wheel_data.py):
   - алиасы имён (лотос, ковёр, джип, духи, Лириана, Ромео/Джульетта, Luxury, НЛО 2, краски Бовуар → трюмо, …);
   - приоритет гида над магазином (mall омонимы больше не перебивают);
   - титулы без локальной картинки всё равно попадают в индекс;
   - «Титул эксклюзивной серии» → карточка значка `achievements:376`.

2. **Битый thumb джипа** — `1278BD25.webp` → `F6e691cd7474.webp`.

3. **`isWeakerSameNameTwin`** перенесён выше `buildAchRequiresIndex` (аудит/порядок в `titles.js`).

## P2 — осознанно оставлено

- **7 mixed hasAchievement twins** (метла, квадрокоптер, НЛО, олень, торнадо, танк, крылья) — UI оставляет вариант со значком.
- **Stubs плащей 5453/5454** — страницы вики пустые, портрета нет.
- **120 shop unavailable** — снятые с витрины, помечаются в UI.
- **529 Alice text hits** / meta `aliceExchange` — тег в тексте есть; полный backfill source не делали (объём P2).
- **1 duplicate shop name** — косметика.

## Файлы результата

- [`_site_catalog_audit_report.md`](_site_catalog_audit_report.md)
- [`data/_site_catalog_audit.json`](data/_site_catalog_audit.json)
- [`_site_catalog_master_report.md`](_site_catalog_master_report.md) (этот файл)
- Обновлены: `wheel-data.js`, `_build_wheel_data.py`, `titles.js`, возможно `data/wiki_items.json` (sync hasAchievement из coverage)

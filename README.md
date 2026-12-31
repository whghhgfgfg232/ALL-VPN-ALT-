# 🛡️ ALL-VPN-ALT

[![Update VPN Subscription](https://github.com/whghhgfgfg232/ALL-VPN-ALT-/actions/workflows/update.yml/badge.svg)](https://github.com/whghhgfgfg232/ALL-VPN-ALT-/actions/workflows/update.yml)
![Обновление](https://img.shields.io/badge/обновление-каждые%202%20часа-00f0ff)
![Python](https://img.shields.io/badge/python-3.11-3776ab)
![Зависимости](https://img.shields.io/badge/зависимости-нет-b6ff3c)
![Лицензия](https://img.shields.io/badge/лицензия-не%20указана-lightgrey)

Автоматически собираемые VPN-подписки из открытых источников: **HiddifyCode**, **Игорёк**, белые списки РФ и пулы **zieng2**, **kort0881**, **ByeWhiteLists**, **Hidashimora**. Обновляется каждые 2 часа через GitHub Actions, без серверов и без платных сервисов.

> 🌐 **Сайт с инструкциями и живой статистикой:** [whghhgfgfg232.github.io/ALL-VPN-ALT-](https://whghhgfgfg232.github.io/ALL-VPN-ALT-/)

---

## ⚡ Быстрый старт

Скопируйте одну из ссылок в VPN-клиент (Hiddify, Happ, v2rayNG, Nekobox, Streisand и другие):

| Файл | Что внутри | Ссылка |
|---|---|---|
| **sub.txt** | Основная подписка: все белые списки + умная выборка РФ-пула (до 2.8 МБ) | [raw](https://raw.githubusercontent.com/whghhgfgfg232/ALL-VPN-ALT-/main/sub.txt) |
| **sub_wl.txt** | Только узлы белого списка | [raw](https://raw.githubusercontent.com/whghhgfgfg232/ALL-VPN-ALT-/main/sub_wl.txt) |
| **sub_b64.txt** | Та же подписка в Base64 | [raw](https://raw.githubusercontent.com/whghhgfgfg232/ALL-VPN-ALT-/main/sub_b64.txt) |
| **config.json** | JSON-профили автовыбора Xray (для Happ / INCY) | [raw](https://raw.githubusercontent.com/whghhgfgfg232/ALL-VPN-ALT-/main/config.json) |

Пошаговый помощник для новичков, технический каталог, статистика и история обновлений: **[сайт проекта](https://whghhgfgfg232.github.io/ALL-VPN-ALT-/)**.

---

## 🧭 Как это устроено

```
  источники (GitHub, GitLab, сторонние сайты)
          │  параллельная загрузка (15 потоков), таймаут 3.5 с
          ▼
  update_sub.py ──► дедупликация по URI ──► валидация (хост, порт, ключи)
          │
          ├── GeoIP: DNS домена → IPv4 → ip-api.com (кэш geo_cache.json, 7 дней)
          │
          ├── sub.txt / sub_b64.txt  ← весь белый список + случайный РФ-пул (≤ 2.8 МБ)
          ├── sub_wl.txt             ← только белый список
          ├── config.json            ← 13 профилей Xray (автовыбор, geosite, burstObservatory)
          ├── stats.json             ← статистика для сайта
          └── servers_log.txt        ← читаемый отчёт
          │
          ▼
  GitHub Actions (каждые 2 часа) ──► коммит в main ──► raw-ссылки и GitHub Pages
```

**Ключевые решения**

- **Только стандартная библиотека Python** (`urllib`, `json`, `base64`, `socket`). Ничего не устанавливается в CI.
- **Лимит клиентов 4 МБ.** Белый список попадает в файл целиком, обычный пул перемешивается и добавляется до 2.8 МБ. Base64 увеличивает размер на треть, поэтому оба файла остаются под лимитом.
- **Без глобусов 🌐.** Если страна узла не определена, флаг не выводится совсем. В названии остаются только известные данные.

---

## 👥 Источники

| Автор | Категория | Источник | Файлы |
|---|---|---|---|
| **HiddifyCode** | РФ-пул | `is.wepogp.gay` (HC1, HC3) и `Remiuc0ff/vpn-hiddifycode` (HC2, HC4) | HC1–HC4 |
| **Игорёк** | РФ-пул и белый список | `igareck/vpn-configs-for-russia` | IG1–IG8 |
| **zieng2** | ⚪ Белый список | `zieng2/wl` (GitLab, фолбэк GitHub) | `vless_universal.txt` |
| **kort0881 (RU-SNI)** | ⚪ Белый список | `kort0881/vpn-vless-configs-russia` | `data/githubmirror/ru-sni/` |
| **kort0881 (Clean)** | РФ-пул | `kort0881/vpn-vless-configs-russia` | `data/githubmirror/clean/` |
| **ByeWhiteLists** | ⚪ Белый список | `ByeWhiteLists/ByeWhiteLists2` | `ByeWhiteLists2.txt` |
| **Hidashimora** | ⚪ Белый список | `Hidashimora/free-vpn-anti-rkn` | `configs/26.1.txt`, `26.2.txt` |

---

## 📊 Статистика

Каждый запуск пишет `stats.json` и `servers_log.txt`:

- время последнего обновления в UTC и МСК;
- число уникальных узлов и доля белого списка;
- по каждому источнику: HTTP-статус, объём скачанного, найдено строк, уникальных добавлено, попало в подписку;
- распределение по протоколам (VLESS, VMess, Trojan, Hysteria2, SS) и по странам.

Дашборд на сайте читает `stats.json` напрямую из ветки `main`.

---

## 🧩 Файлы репозитория

| Путь | Назначение |
|---|---|
| `update_sub.py` | Сборка подписок, GeoIP, статистика |
| `sub.txt`, `sub_b64.txt`, `sub_wl.txt` | Подписки для клиентов |
| `config.json` | Профили автовыбора Xray |
| `stats.json`, `servers_log.txt` | Статистика и отчёт |
| `geo_cache.json` | Кэш стран IP между запусками |
| `docs/` | Сайт проекта (GitHub Pages): страницы HTML, `assets/`, `sitemap.xml`, `robots.txt` |
| `tools/build_site.py` | Генератор HTML-страниц сайта (стандартная библиотека Python) |
| `.github/workflows/update.yml` | Расписание запуска (каждые 2 часа и вручную) |

---

## 🛠️ Запуск вручную

```bash
python3 update_sub.py
```

Скрипт запишет все файлы в корень репозитория. Для просмотра сайта откройте `docs/index.html` в браузере. Данные сайт читает из raw-ссылок GitHub, поэтому нужен интернет. Страницы сайта пересобираются командой `python3 tools/build_site.py`.

---

## 🌐 Сайт (папка `docs/`)

Сайт собирается без внешних сервисов и публикуется через GitHub Pages (`Settings → Pages → Branch: main, folder: /docs`):

- **Помощник** для новичков (`start.html`), **словарь**, **«Что такое VPN»**, **центр помощи**, **безопасность**, **инструкция для родителей**;
- **каталог** записей (`catalog.html`), **статистика** (`stats.html`), **история** (`history.html`), **источники** (`sources.html`);
- данные читаются напрямую из файлов репозитория (`sub.txt`, `sub_wl.txt`, `stats.json`, `stats_history.json`);
- страницы HTML генерирует `tools/build_site.py` (`python3 tools/build_site.py`), стандартная библиотека Python.

## 🗄️ Архив (страны, удалённые записи, очистка)

Сборщик после каждого запуска сравнивает новую подписку с предыдущей и пишет архивные файлы (`update_sub.py`, функция `run_archive`):

| Файл | Что внутри |
|------|-----------|
| `country_history.json` | По каждой стране: первое и последнее наблюдение, число записей в снимках, появления, исчезновения и возвраты. Записи без страны — категория `Unknown` |
| `removed_servers.json` | Записи, которые были в подписке и пропали: отпечаток (SHA-256 от ключа, без UUID и паролей), адрес, страна, источник, даты и причина |
| `removal_log.json` | Журнал каждого запуска: размер и число записей до/после очистки, превышение 4 МБ, причины |
| `archive_state.json` | Служебное состояние: когда запись впервые попала в подписку и из каких источников |
| `all_vpn_archive.json` | Единый файл для передачи: все три раздела и краткая статистика |

Причины удаления: `random_cleanup` (случайный отбор обычного пула при превышении бюджета 2.8 МБ), `source_removed` (источник ответил, а записи в нём нет), `unknown` (причину установить нельзя, например источник недоступен). Остальные значения (`size_limit`, `duplicate`, `invalid_record`, `manual`) зарезервированы и не выставляются автоматически. Исчезновение из подписки не означает отключения сервера.

Если все источники недоступны, архив не меняется. Алгоритм случайного отбора не изменён. Тесты: `python3 -m unittest tools/test_archive.py`.

## ⚠️ Дисклеймер

Проект собирает публичные конфигурации из открытых источников. Качество и доступность серверов не гарантируются: они меняются, и часть может не работать. Используйте в соответствии с законодательством вашей страны.

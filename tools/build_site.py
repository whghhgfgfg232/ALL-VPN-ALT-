#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерирует страницы сайта docs/ (общая шапка, меню, SEO-теги, sitemap, robots).

Запуск из корня репозитория:  python3 tools/build_site.py
Сайт работает на GitHub Pages без сборки; этот скрипт только создаёт HTML-файлы.
Данные страниц (каталог, статистика, история) загружаются в браузере из файлов репозитория.
"""
import os
from xml.sax.saxutils import escape

SITE = "https://whghhgfgfg232.github.io/ALL-VPN-ALT-/"
REPO = "https://github.com/whghhgfgfg232/ALL-VPN-ALT-"
ISSUES = REPO + "/issues/new"
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")

NAV = [
    ("start.html", "Помощник"),
    ("catalog.html", "Каталог"),
    ("stats.html", "Статистика"),
    ("history.html", "История"),
    ("archive.html", "Архив"),
    ("sources.html", "Источники"),
    ("glossary.html", "Словарь"),
    ("vpn.html", "Что такое VPN"),
    ("help.html", "Помощь"),
    ("security.html", "Безопасность"),
]


def head(p):
    url = SITE + ("" if p["file"] == "index.html" else p["file"])
    extra = p.get("head", "")
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(p['title'])} · ALL-VPN-ALT</title>
<meta name="description" content="{escape(p['desc'])}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="ALL-VPN-ALT">
<meta property="og:title" content="{escape(p['title'])} · ALL-VPN-ALT">
<meta property="og:description" content="{escape(p['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ru_RU">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#0b0f1a">
<link rel="stylesheet" href="assets/style.css">
<script>(function(){{try{{var t=localStorage.getItem("av-theme");if(t!=="light"&&t!=="dark"){{t=matchMedia("(prefers-color-scheme: light)").matches?"light":"dark";}}document.documentElement.setAttribute("data-theme",t);}}catch(e){{document.documentElement.setAttribute("data-theme","dark");}}}})();</script>
{extra}</head>
"""


def header(p):
    items = []
    for f, label in NAV:
        items.append(f'<li><a href="{f}">{label}</a></li>')
    return f"""<body data-page="{p['file']}">
<a class="skip" href="#main">Перейти к содержимому</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="index.html"><i aria-hidden="true"></i>ALL-VPN-ALT</a>
    <nav class="menu" id="mainNav" aria-label="Основная навигация">
      <button class="menu-btn" id="menuBtn" type="button" aria-expanded="false" aria-controls="navList">Меню</button>
      <ul id="navList">{''.join(items)}</ul>
    </nav>
    <button class="theme-btn" id="themeBtn" type="button" aria-label="Переключить тему">☾</button>
  </div>
</header>
"""


def footer():
    return f"""<footer class="site-footer">
  <div class="wrap">
    <ul>
      <li><a href="index.html">Главная</a></li>
      <li><a href="start.html">Помощник</a></li>
      <li><a href="catalog.html">Каталог</a></li>
      <li><a href="stats.html">Статистика</a></li>
      <li><a href="history.html">История</a></li>
      <li><a href="archive.html">Архив</a></li>
      <li><a href="sources.html">Источники</a></li>
      <li><a href="help.html">Центр помощи</a></li>
      <li><a href="security.html">Безопасность</a></li>
      <li><a href="parents.html">Для родителей</a></li>
      <li><a href="{REPO}" rel="noopener">GitHub</a></li>
    </ul>
    <p>Лицензия: MIT. Подписки собираются автоматически из публичных источников. Наличие записи в каталоге не означает, что сервер работает. Сайт не использует рекламу, счётчики и сторонние скрипты. Хостинг GitHub Pages может вести собственные технические журналы.</p>
  </div>
</footer>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
"""


def page(p):
    scripts = ['<script src="assets/js/app.js" defer></script>']
    if p.get("qr"):
        scripts.append('<script src="assets/js/qrcode.js" defer></script>')
    scripts.append('<script src="assets/js/newyear.js" defer></script>')
    for s in p.get("js", []):
        scripts.append(f'<script src="{s}" defer></script>')
    html = head(p) + header(p) + f'<main id="main" class="wrap" tabindex="-1">\n{p["body"]}\n</main>\n' + footer()
    html += "\n".join(scripts) + "\n</body>\n</html>\n"
    with open(os.path.join(DOCS, p["file"]), "w", encoding="utf-8") as f:
        f.write(html)


def source_repos():
    """Публичные репозитории, на которые ссылается код update_sub.py (токенизированные URL не попадают: только owner/repo)."""
    import re
    path = os.path.join(DOCS, "..", "update_sub.py")
    try:
        with open(path, encoding="utf-8") as f:
            src = f.read()
    except OSError:
        return []
    out = []
    pat = r"https?://(raw\.githubusercontent\.com|github\.com|gitlab\.com)/([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+)"
    for host, owner, repo in re.findall(pat, src):
        if owner.lower() == "whghhgfgfg232":
            continue
        base = "https://gitlab.com/" if host == "gitlab.com" else "https://github.com/"
        url = base + owner + "/" + repo
        if url not in out:
            out.append(url)
    return out


def repos_html():
    repos = source_repos()
    if not repos:
        return '<p class="empty">Список репозиториев не найден в коде сборщика.</p>'
    items = "".join(f'<li><a href="{escape(u)}" rel="noopener">{escape(u.split("//", 1)[1])}</a></li>' for u in repos)
    return f'<h3 style="font-size:1.2rem;margin-top:24px">Публичные репозитории, которые читает сборщик</h3><ul id="repoList" style="padding-left:18px">{items}</ul>'


PAGES = []

# ---------------------------------------------------------------- ГЛАВНАЯ
PAGES.append(dict(
    file="index.html",
    title="Технологии и настройка интернета — проще, чем кажется",
    desc="ALL-VPN-ALT: понятные инструкции по настройке VPN для новичков, технический каталог подписок, статистика и история обновлений.",
    qr=True, js=["assets/js/pages/home.js"],
    body="""
<section class="hero" aria-labelledby="hero-h">
  <p class="eyebrow">Универсальный помощник</p>
  <h1 id="hero-h">ALL-VPN-ALT</h1>
  <p class="lead">Технологии и настройка интернета — проще, чем кажется.</p>
  <div class="row" style="margin-top:14px">
    <span class="pill">Последнее обновление данных: <b id="lastUpdate">загрузка…</b></span>
  </div>
</section>

<section class="grid hero-cards" aria-label="Выберите, с чего начать">
  <article class="card hero-card" data-reveal>
    <div class="ico" aria-hidden="true">🧭</div>
    <h2>Я новичок</h2>
    <p>Поможем разобраться с настройкой. Всё объясним простыми словами, шаг за шагом.</p>
    <div class="cta"><a class="btn btn-primary" href="start.html">Начать обучение</a></div>
  </article>
  <article class="card hero-card" data-reveal>
    <div class="ico" aria-hidden="true">🛠️</div>
    <h2>Я разбираюсь в технологиях</h2>
    <p>Открыть технический каталог, статистику, источники и инструменты.</p>
    <div class="cta"><a class="btn btn-primary" href="catalog.html">Открыть каталог</a></div>
  </article>
</section>

<section aria-labelledby="kpi-h" data-reveal>
  <h2 id="kpi-h">Коротко о проекте</h2>
  <div class="grid" id="kpis">
    <div class="card kpi"><div class="v">…</div><div class="l">уникальных записей</div></div>
    <div class="card kpi"><div class="v">…</div><div class="l">из них белый список</div></div>
    <div class="card kpi"><div class="v">…</div><div class="l">авторов источников</div></div>
    <div class="card kpi"><div class="v">…</div><div class="l">стран (по GeoIP)</div></div>
  </div>
  <p class="muted" id="statsNote" style="margin-top:10px"></p>
</section>

<section class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))" aria-label="Полезные разделы">
  <div class="card" data-reveal><h3>Центр помощи</h3><p>Ответы на частые вопросы и что делать при ошибках.</p><a href="help.html">Открыть центр помощи →</a></div>
  <div class="card" data-reveal><h3>Безопасность</h3><p>Откуда берутся данные и чего VPN не гарантирует.</p><a href="security.html">Читать →</a></div>
  <div class="card" data-reveal><h3>Архив</h3><p>Какие страны появлялись и исчезали, что удалено из подписки и почему.</p><a href="archive.html">Открыть архив →</a></div>
  <div class="card" data-reveal><h3>История изменений</h3><p>Обновления данных, сайта и кода проекта.</p><a href="history.html">Смотреть историю →</a></div>
  <div class="card" data-reveal><h3>GitHub</h3><p>Исходный код, сборщик и список изменений.</p><a href="https://github.com/whghhgfgfg232/ALL-VPN-ALT-" rel="noopener">Открыть репозиторий →</a></div>
</section>

<section class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)" data-reveal aria-label="Поделиться и последние изменения">
  <div class="card">
    <h2 style="font-size:1.4rem">Поделиться сайтом</h2>
    <p class="muted">Отсканируйте код телефоном или отправьте ссылку близким.</p>
    <div id="homeQr" style="background:#fff;padding:10px;border-radius:14px;width:fit-content;margin:12px 0"></div>
    <div class="row">
      <button class="btn btn-primary" type="button" data-share="https://whghhgfgfg232.github.io/ALL-VPN-ALT-/" data-share-text="ALL-VPN-ALT — понятная настройка VPN">Поделиться</button>
      <a class="btn" href="parents.html">Инструкция для родителей</a>
    </div>
  </div>
  <div class="card">
    <h2 style="font-size:1.4rem">Последние изменения проекта</h2>
    <p class="muted">Из истории коммитов GitHub.</p>
    <ul id="recentChanges" class="loading" style="padding-left:18px"><li>Загрузка…</li></ul>
    <p><a href="history.html">Вся история →</a></p>
  </div>
</section>
"""))

# ---------------------------------------------------------------- ПОМОЩНИК
PAGES.append(dict(
    file="start.html",
    title="Помощник по настройке для новичков",
    desc="Пошаговый помощник: выберите устройство, приложение и ссылку, отмечайте выполненные шаги. Ничего не устанавливается и не подключается автоматически.",
    js=["assets/js/pages/start.js"], qr=True,
    body="""
<p class="eyebrow">Помощник</p>
<h1>Настройка шаг за шагом</h1>
<p class="lead">Идите по шагам по порядку. Ваш прогресс сохраняется в этом браузере. Ничего не устанавливается и не подключается автоматически: всё делаете вы сами, а мы подсказываем.</p>

<nav aria-label="Шаги помощника" class="steps" id="stepDots"></nav>
<div class="progress" aria-hidden="true"><div id="wizBar"></div></div>
<p class="muted" id="wizInfo" aria-live="polite"></p>

<section class="card step" data-step="1" hidden aria-labelledby="s1">
  <h2 id="s1">Шаг 1. Какое у вас устройство?</h2>
  <div class="choice" role="group" aria-label="Выбор устройства">
    <button type="button" data-device="android" aria-pressed="false"><span class="big" aria-hidden="true">📱</span>Android</button>
    <button type="button" data-device="iphone" aria-pressed="false"><span class="big" aria-hidden="true">🍎</span>iPhone</button>
    <button type="button" data-device="windows" aria-pressed="false"><span class="big" aria-hidden="true">💻</span>Windows</button>
    <button type="button" data-device="other" aria-pressed="false"><span class="big" aria-hidden="true">❔</span>Другое</button>
  </div>
</section>

<section class="card step" data-step="2" hidden aria-labelledby="s2">
  <h2 id="s2">Шаг 2. Для чего вам это нужно?</h2>
  <div class="choice" role="group" aria-label="Выбор цели">
    <button type="button" data-goal="public" aria-pressed="false"><span class="big" aria-hidden="true">📶</span>Защитить соединение в общем Wi‑Fi</button>
    <button type="button" data-goal="site" aria-pressed="false"><span class="big" aria-hidden="true">🌐</span>Открыть сайт, который не открывается</button>
    <button type="button" data-goal="learn" aria-pressed="false"><span class="big" aria-hidden="true">📖</span>Пока просто разобраться</button>
  </div>
  <p class="note" id="goalNote" style="margin-top:16px"></p>
  <p class="muted">Не знаете, что такое VPN? Сначала прочитайте <a href="vpn.html">«Что такое VPN»</a> — это займёт пять минут.</p>
</section>

<section class="card step" data-step="3" hidden aria-labelledby="s3">
  <h2 id="s3">Шаг 3. Приложение для подключения</h2>
  <p>Нужно приложение-клиент. Оно получает список серверов по ссылке и подключает ваше устройство. Ставьте только с официальных страниц, указанных ниже.</p>
  <div id="appList"></div>
  <p class="muted" style="margin-top:12px">Названия и внешний вид меню в приложениях могут отличаться от описания. Если что-то не совпало, ищите похожий пункт.</p>
</section>

<section class="card step" data-step="4" hidden aria-labelledby="s4">
  <h2 id="s4">Шаг 4. Ссылка-подписка</h2>
  <p>Это адрес, по которому приложение получает список серверов. <a href="glossary.html#subscription">Что такое подписка?</a></p>
  <div class="choice" role="group" aria-label="Выбор ссылки">
    <button type="button" data-link="main" aria-pressed="true"><span class="big" aria-hidden="true">📋</span>Основная ссылка</button>
    <button type="button" data-link="wl" aria-pressed="false"><span class="big" aria-hidden="true">🛡️</span>Ссылка «Белый список»</button>
  </div>
  <p id="linkHelp" class="note" style="margin-top:14px"></p>
  <div class="field"><label for="linkBox">Ссылка</label><input type="text" id="linkBox" readonly></div>
  <div class="row">
    <button class="btn btn-primary" type="button" id="copyLink">Скопировать ссылку</button>
    <button class="btn" type="button" id="showQr">Показать QR-код</button>
  </div>
  <div id="linkQr" style="background:#fff;padding:12px;border-radius:14px;width:fit-content;margin:14px 0" hidden></div>
</section>

<section class="card step" data-step="5" hidden aria-labelledby="s5">
  <h2 id="s5">Шаг 5. Выполните действия по порядку</h2>
  <p class="muted">Отмечайте каждый пункт, когда сделали его. Отметки сохраняются.</p>
  <ul class="checklist" id="checklist"></ul>
</section>

<section class="card step" data-step="6" hidden aria-labelledby="s6">
  <h2 id="s6">Шаг 6. Проверка</h2>
  <ul class="checklist">
    <li><input type="checkbox" id="chkOpen" data-check="verify"><div><label for="chkOpen" class="stxt">Я сам(а) проверил(а): приложение показывает, что подключение активно.</label><div class="sub">Проверяйте по экрану приложения. Сайт не может увидеть ваше подключение.</div></div></li>
    <li><input type="checkbox" id="chkSite" data-check="site"><div><label for="chkSite" class="stxt">Я открыл(а) обычный сайт в браузере.</label><div class="sub">Если сайт не открывается, перейдите в раздел «Возможные ошибки» ниже.</div></div></li>
  </ul>
  <div class="note" style="margin-top:12px">Не отправляйте никому свою ссылку-подписку, пароли и ключи. Их нельзя публиковать в чатах и на форумах.</div>
</section>

<div class="row" id="wizNav" style="margin:22px 0" hidden>
  <button class="btn" type="button" id="prevBtn">← Назад</button>
  <button class="btn btn-primary" type="button" id="nextBtn">Далее →</button>
  <button class="btn btn-ghost" type="button" id="saveBtn">Сохранить и продолжить позже</button>
  <button class="btn btn-ghost" type="button" id="resetBtn">Начать заново</button>
</div>

<section style="margin-top:36px" aria-labelledby="errs">
  <h2 id="errs">Возможные ошибки</h2>
  <details class="faq"><summary>Список серверов пуст</summary><div class="body"><p>Обычно это временная проблема источника. Подождите час и обновите подписку. Попробуйте ссылку «Белый список». Если пусто и там — откройте <a href="history.html">историю обновлений</a>: там видно, какие источники отвечали.</p></div></details>
  <details class="faq"><summary>Приложение не видит ссылку</summary><div class="body"><p>Проверьте, что вы вставили ссылку целиком, без пробелов. Ссылка должна начинаться с <code>https://</code>. Скопируйте её ещё раз кнопкой на шаге 4.</p></div></details>
  <details class="faq"><summary>Подключение не работает</summary><div class="body"><p>Выберите другой сервер в списке или включите режим «Автоматически». Серверы меняются, поэтому часть может не отвечать. Попробуйте позже.</p></div></details>
  <details class="faq"><summary>Сайты открываются медленно</summary><div class="body"><p>Это нормально для VPN: трафик идёт через дополнительный сервер. Выберите сервер поближе или отключите VPN, если он не нужен.</p></div></details>
  <p><a href="help.html">Все вопросы и ответы →</a> · <a href="<REPO_ISSUES>" rel="noopener">Сообщить о проблеме на GitHub</a></p>
</section>
""".replace("<REPO_ISSUES>", ISSUES)))

# ---------------------------------------------------------------- ГЛОССАРИЙ
TERMS = [
    ("vpn", "VPN", "Виртуальная частная сеть. Устройство создаёт защищённый канал до сервера в другой точке сети, и весь трафик идёт через него.",
     "Туннель с шифрованием между клиентом и VPN-сервером. Клиент инкапсулирует IP-пакеты в зашифрованный транспорт; сервер выполняет NAT/маршрутизацию в публичную сеть."),
    ("ip", "IP-адрес", "Номер вашего устройства в интернете, похожий на адрес дома. По нему сайты понимают, куда отправить ответ.",
     "Сетевой адрес уровня L3 (IPv4 или IPv6). Используется для маршрутизации; по нему можно примерно определить страну и провайдера."),
    ("dns", "DNS", "Служба, которая переводит понятное имя сайта, например «example.com», в числовой адрес, который понимает сеть.",
     "Система доменных имён: распределённая база записей (A, AAAA, CNAME и др.) с иерархической делегацией зон. Запросы DNS могут идти через провайдера или через туннель."),
    ("server", "Сервер", "Компьютер в интернете, через который проходит ваш трафик. У VPN-сервера есть адрес и страна.",
     "Удалённый узел (обычно VPS), на котором запущен серверный компонент протокола. Характеризуется адресом, портом, страной размещения и параметрами шифрования."),
    ("protocol", "Протокол", "Правила, по которым устройство и сервер общаются. Как язык, на котором договорились обе стороны.",
     "Спецификация обмена: VLESS, VMess, Trojan, Shadowsocks, Hysteria2 и др. Различаются шифрованием, маскировкой трафика и накладными расходами."),
    ("config", "Конфигурация", "Набор настроек для одного сервера: адрес, пароль или ключ, тип защиты. Обычно записан в одной строке.",
     "Параметры подключения: хост, порт, идентификатор пользователя, транспорт (tcp, ws, grpc), TLS/Reality, SNI, fingerprint. Часто передаётся в виде URI-схемы."),
    ("subscription", "Подписка", "Ссылка, по которой приложение скачивает сразу много серверов и обновляет их список.",
     "HTTP(S)-адрес, отдающий список URI (base64 или plain text) с заголовками вроде profile-update-interval. Клиент периодически переспрашивает ссылку."),
    ("geo", "Геолокация", "Определение, в какой стране находится устройство или сервер. Обычно по адресу IP.",
     "GeoIP-поиск по базам соответствия IP и стран. Точность ограничена: адрес может быть зарегистрирован в одной стране, а физически находиться в другой."),
    ("crypto", "Шифрование", "Превращение данных в набор, который без специального ключа невозможно прочитать. Так никто по пути не видит содержимое.",
     "Симметричное (AES, ChaCha20) и асимметричное (ECDH, RSA) шифрование, TLS-рукопожатие. Шифрует содержимое, но не скрывает сам факт соединения и адреса сервера."),
    ("whitelist", "Белый список", "Список серверов и адресов, которые отобраны по отдельным признакам. Это не гарантия работы.",
     "Категория записей в проекте: узлы из источников, помеченных как белый список (категория в sub_wl.txt). Признак определяется источником, а не проверкой работоспособности."),
]


def glossary_body():
    cards = []
    for tid, name, simple, tech in TERMS:
        cards.append(f"""<article class="card term" id="{tid}" data-term="{name.lower()}" data-reveal>
  <h2 style="font-size:1.4rem">{name}</h2>
  <p><span class="tag ok">Простыми словами</span></p>
  <p>{simple}</p>
  <details class="faq" style="margin-top:10px"><summary>Технически</summary><div class="body"><p>{tech}</p></div></details>
</article>""")
    return f"""
<p class="eyebrow">Словарь</p>
<h1>Словарь терминов</h1>
<p class="lead">У каждого слова два объяснения: короткое — для начала, и техническое — если вы хотите разобраться глубже.</p>
<div class="field" style="max-width:520px"><label for="termSearch">Поиск по словам</label><input type="search" id="termSearch" placeholder="Например: подписка" autocomplete="off"></div>
<p class="muted" id="termCount" aria-live="polite"></p>
<div class="grid" id="terms" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))">
{''.join(cards)}
</div>
"""


PAGES.append(dict(
    file="glossary.html",
    title="Словарь: VPN, IP, DNS, подписка и другие термины",
    desc="Простые и технические объяснения терминов VPN: IP, DNS, сервер, протокол, конфигурация, подписка, геолокация, шифрование.",
    js=["assets/js/pages/glossary.js"], body=glossary_body()))

# ---------------------------------------------------------------- ЧТО ТАКОЕ VPN
PAGES.append(dict(
    file="vpn.html",
    title="Что такое VPN: простыми словами",
    desc="Что такое VPN, для чего он нужен, как устроено защищённое соединение, его ограничения и почему VPN не даёт полной анонимности.",
    body="""
<p class="eyebrow">Образование</p>
<h1>Что такое VPN</h1>
<p class="lead">VPN — это способ создать защищённый туннель между вашим устройством и другим компьютером в интернете. Ниже — что он делает, а что нет.</p>

<section data-reveal>
  <h2>Простыми словами</h2>
  <p>Представьте, что вы отправляете письма в закрытом конверте через надёжного посредника. Почтальон видит, что вы что-то отправили, и знает адрес посредника, но содержимое письма ему не видно. VPN работает похоже: он прячет содержимое ваших данных от тех, кто находится между вами и сервером.</p>
</section>

<section class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))" data-reveal>
  <div class="card"><h3>Для чего используют</h3><ul><li>Защита данных в общедоступных сетях Wi‑Fi.</li><li>Доступ к сервисам, которые ограничены в вашей сети.</li><li>Работа из другой страны, если это разрешено вашими правилами и работодателем.</li></ul></div>
  <div class="card"><h3>Что VPN не делает</h3><ul><li>Не защищает от вирусов и мошеннических сайтов.</li><li>Не скрывает, кто вы, от сайтов, в которые вы вошли под своим именем.</li><li>Не делает ваш компьютер безопасным сам по себе.</li></ul></div>
</section>

<section data-reveal>
  <h2>Как работает защищённое соединение</h2>
  <ol class="card" style="padding-left:40px">
    <li>Приложение на вашем устройстве шифрует данные.</li>
    <li>Зашифрованные данные уходят на VPN-сервер по защищённому каналу, который называется туннелем.</li>
    <li>Сервер расшифровывает данные и отправляет их дальше, в обычный интернет.</li>
    <li>Ответ возвращается тем же путём и снова шифруется.</li>
  </ol>
  <p class="muted">Шифрование защищает содержимое. Провайдер всё равно может видеть, что вы подключились к определённому адресу, и объём трафика.</p>
</section>

<section data-reveal>
  <h2>Ограничения</h2>
  <div class="card">
    <ul>
      <li><b>Скорость.</b> Трафик проходит через дополнительный узел, поэтому обычно медленнее.</li>
      <li><b>Доступность серверов.</b> Серверы могут перестать работать или быть заблокированы без предупреждения.</li>
      <li><b>Доверие.</b> VPN-сервер видит адреса сайтов, на которые вы заходите (не содержимое при HTTPS). Поэтому важно, кто его держит.</li>
    </ul>
  </div>
</section>

<section data-reveal>
  <h2>Почему VPN не даёт полной анонимности</h2>
  <p>Защищённый канал не означает, что вас невозможно узнать. Сайты видят вход в ваш аккаунт; владелец сервера видит IP-адрес подключения; cookie-файлы и отпечаток браузера остаются. VPN меняет адрес, с которого виден ваш трафик, но не отменяет всё остальное.</p>
</section>

<section data-reveal>
  <h2>Почему важно доверять поставщику</h2>
  <p>Пока трафик идёт через сервер, владелец этого сервера технически может его видеть. Поэтому выбирайте проверенные приложения с официальных страниц и не вставляйте в приложение ссылки из случайных источников. Подробнее: <a href="security.html">страница безопасности</a>.</p>
</section>

<section class="card" data-reveal style="margin-top:24px">
  <h3>Дальше</h3>
  <p><a class="btn btn-primary" href="start.html">Перейти к помощнику по настройке</a> <a class="btn" href="glossary.html">Словарь терминов</a></p>
</section>
"""))

# ---------------------------------------------------------------- КАТАЛОГ
PAGES.append(dict(
    file="catalog.html",
    title="Технический каталог записей подписки",
    desc="Каталог записей из подписок ALL-VPN-ALT: поиск, фильтры по странам, протоколам, источникам и категориям. Без секретов и ключей.",
    js=["assets/js/pages/catalog.js"],
    body="""
<p class="eyebrow">Технический каталог</p>
<h1>Каталог записей</h1>
<p class="lead">Записи взяты из файлов <code>sub.txt</code> и <code>sub_wl.txt</code> этого репозитория. В карточках нет UUID, паролей и ключей: только тип, страна и источник.</p>

<div class="note warn-box" role="note"><b>Важно.</b> Запись в каталоге — это не проверенный работающий сервер. Статус проверки не выполняется: там, где его нет, мы пишем «Неизвестно». Страна определяется по адресу IP и может быть неточной.</div>

<div class="grid" id="catKpis" style="margin:18px 0" aria-live="polite"><div class="card kpi"><div class="l">Загрузка данных…</div></div></div>

<section class="card" aria-labelledby="fh" style="margin-bottom:18px">
  <h2 id="fh" style="font-size:1.4rem">Поиск и фильтры</h2>
  <div class="filters">
    <div class="field" style="grid-column:1/-1"><label for="q">Поиск по названию, хосту или источнику</label><input type="search" id="q" placeholder="Например: Germany или kort0881" autocomplete="off"></div>
    <div class="field"><label for="fCountry">Страна</label><select id="fCountry"><option value="">Все страны</option></select></div>
    <div class="field"><label for="fProto">Протокол</label><select id="fProto"><option value="">Все протоколы</option></select></div>
    <div class="field"><label for="fSource">Источник</label><select id="fSource"><option value="">Все источники</option></select></div>
    <div class="field"><label for="fCat">Категория</label><select id="fCat"><option value="">Все категории</option><option value="Белый список">Белый список</option><option value="Обычный пул">Обычный пул</option></select></div>
    <div class="field"><label for="fSort">Сортировка</label><select id="fSort"><option value="name">По названию</option><option value="country">По стране</option><option value="proto">По протоколу</option><option value="source">По источнику</option></select></div>
  </div>
  <div class="row" style="justify-content:space-between">
    <p class="muted" id="resultInfo" aria-live="polite" style="margin:0"></p>
    <button class="btn btn-ghost" type="button" id="resetFilters">Сбросить фильтры</button>
  </div>
</section>

<section aria-labelledby="listH">
  <h2 id="listH" class="visually-hidden" style="position:absolute;left:-9999px">Список записей</h2>
  <div class="cat-list" id="catList"><p class="loading">Загрузка каталога…</p></div>
  <nav class="pager" id="pager" aria-label="Страницы каталога"></nav>
</section>

<section aria-labelledby="catsH" style="margin-top:34px">
  <h2 id="catsH">Категории и источники</h2>
  <div class="grid" id="catCards"></div>
  <p class="muted" style="margin-top:12px">Полная таблица источников и их статус последнего запуска — на странице <a href="sources.html">«Источники»</a>.</p>
</section>

<div class="detail" id="detail" role="dialog" aria-modal="true" aria-labelledby="dTitle" aria-hidden="true">
  <div class="sheet">
    <div class="row" style="justify-content:space-between;align-items:flex-start">
      <h2 id="dTitle" style="font-size:1.35rem;margin:0;word-break:break-word"></h2>
      <button class="btn" type="button" id="dClose" aria-label="Закрыть">✕</button>
    </div>
    <dl class="kv" id="dBody" style="margin-top:14px"></dl>
    <p class="note" style="margin-top:14px">Статус проверки: <b>неизвестно</b>. Проверка работоспособности не проводилась.</p>
  </div>
</div>
"""))

# ---------------------------------------------------------------- СТАТИСТИКА
PAGES.append(dict(
    file="stats.html",
    title="Статистика серверов и источников",
    desc="Статистика ALL-VPN-ALT: число уникальных записей, распределение по протоколам, странам и источникам, история снимков.",
    js=["assets/js/pages/stats.js"],
    body="""
<p class="eyebrow">Аналитика</p>
<h1>Статистика</h1>
<p class="lead">Все цифры берутся из <code>stats.json</code> и <code>stats_history.json</code> этого репозитория. Значений, которых нет в файлах, здесь не будет.</p>
<p class="pill" style="margin:10px 0">Обновлено: <b id="updated">загрузка…</b></p>

<div class="grid" id="kpis" style="margin:18px 0"><div class="card kpi"><div class="l">Загрузка…</div></div></div>

<section class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">
  <div class="card" data-reveal><h2 style="font-size:1.3rem">Протоколы</h2><div id="protoBars"></div></div>
  <div class="card" data-reveal><h2 style="font-size:1.3rem">Страны (по GeoIP)</h2><p class="muted" style="margin-top:0">Показаны 12 крупнейших стран; «Неизвестно» — страна не определена.</p><div id="countryBars"></div></div>
  <div class="card" data-reveal><h2 style="font-size:1.3rem">Доля записей по авторам</h2><p class="muted" style="margin-top:0">Одна запись может принадлежать нескольким авторам, поэтому доли не дают в сумме 100%.</p><div id="authorBars"></div></div>
  <div class="card" data-reveal><h2 style="font-size:1.3rem">Категории</h2><div id="catBars"></div></div>
</section>

<section class="card" data-reveal style="margin-top:20px" aria-labelledby="histH">
  <h2 id="histH" style="font-size:1.3rem">История: число уникальных записей</h2>
  <div id="history"><p class="loading">Загрузка истории…</p></div>
</section>

<section style="margin-top:24px" data-reveal aria-labelledby="detH">
  <h2 id="detH" style="font-size:1.3rem">Подробности</h2>
  <details class="faq"><summary>Размеры файлов</summary><div class="body"><div id="sizes"></div></div></details>
  <details class="faq"><summary>Источники: результат последнего запуска</summary><div class="body"><div class="table-wrap stack" id="srcTable"></div></div></details>
  <details class="faq"><summary>Географическая статистика: что она значит</summary><div class="body"><p>Страна относится к адресу IP сервера по базе GeoIP. Это показывает, где зарегистрирован адрес, а не обязательно где физически стоит сервер. Записи с неизвестной страной считаются отдельно.</p></div></details>
</section>
"""))

# ---------------------------------------------------------------- ИСТОРИЯ
PAGES.append(dict(
    file="history.html",
    title="История обновлений данных, сайта и кода",
    desc="История ALL-VPN-ALT: обновления данных подписок, изменения кода и сайта, последние запуски автоматизации и ошибки источников.",
    js=["assets/js/pages/history.js"],
    body="""
<p class="eyebrow">История</p>
<h1>История обновлений</h1>
<p class="lead">Здесь разделены три вида изменений: данные подписок, код проекта и сайт. Каждый пункт взят из реальных журналов, а не придуман.</p>

<section data-reveal aria-labelledby="runH">
  <h2 id="runH">Последние запуски автоматического обновления</h2>
  <p class="muted">Из журнала GitHub Actions. Это показывает, что запуск был, а не то, что данные хорошие.</p>
  <div class="table-wrap stack" id="runs"><p class="loading">Загрузка…</p></div>
</section>

<section data-reveal aria-labelledby="dataH" style="margin-top:28px">
  <h2 id="dataH">Обновления данных</h2>
  <p class="muted">Снимки из <code>stats_history.json</code>. Новые снимки появляются только после того, как этот файл начнёт коммититься в репозиторий.</p>
  <div id="snapshots"><p class="loading">Загрузка…</p></div>
</section>

<section data-reveal aria-labelledby="errH" style="margin-top:28px">
  <h2 id="errH">Ошибки источников в последнем запуске</h2>
  <div id="errors"><p class="loading">Загрузка…</p></div>
</section>

<section data-reveal aria-labelledby="gitH" style="margin-top:28px">
  <h2 id="gitH">Изменения кода и сайта</h2>
  <p class="muted">Последние коммиты из GitHub. Коммиты автоматического обновления данных отмечены отдельно.</p>
  <div id="commits"><p class="loading">Загрузка…</p></div>
</section>
"""))

# ---------------------------------------------------------------- ИСТОЧНИКИ
PAGES.append(dict(
    file="sources.html",
    title="Источники данных: кто предоставляет подписки",
    desc="Источники записей ALL-VPN-ALT: авторы, ссылки на публичные репозитории и результат последнего запуска. Наличие источника не означает проверку его качества.",
    js=["assets/js/pages/sources.js"],
    body="""
<p class="eyebrow">Источники</p>
<h1>Откуда берутся данные</h1>
<p class="lead">Проект не создаёт серверы сам. Он собирает публичные списки, которые публикуют другие авторы, и объединяет их. Ниже указано, кто автор и где опубликован список.</p>

<div class="note warn-box" role="note">Мы не утверждаем, что какой-либо источник проверен или надёжен. Ссылки ведут на публичные страницы авторов; оценивать их — ваше решение.</div>

<section style="margin-top:22px" data-reveal aria-labelledby="authH">
  <h2 id="authH">Авторы</h2>
  <div class="grid" id="authors"><p class="loading">Загрузка…</p></div>
</section>

<section style="margin-top:28px" data-reveal aria-labelledby="srcH">
  <h2 id="srcH">Все источники и последний результат</h2>
  <p class="muted">HTTP-статус и число строк взяты из последнего запуска. Это не гарантия работы серверов.</p>
  <div class="table-wrap stack" id="srcList"><p class="loading">Загрузка…</p></div>
</section>
<section style="margin-top:20px" data-reveal aria-labelledby="repoH">
  <h2 id="repoH" style="font-size:1.4rem">Ссылки на публичные репозитории</h2>
  <p class="muted">Ссылки взяты из кода сборщика. Наличие ссылки не означает, что мы проверили репозиторий.</p>
  {REPOS}
</section>
""".replace("{REPOS}", repos_html())))

# ---------------------------------------------------------------- ПОМОЩЬ
FAQ = [
    ("Начало работы", [
        ("Нужно ли регистрироваться на сайте?", "Нет. Сайт не требует регистрации, ничего не собирает о вас и не хранит данные на сервере. Прогресс помощника сохраняется только в вашем браузере."),
        ("Я ничего не знаю про VPN. С чего начать?", "Прочитайте страницу «Что такое VPN», затем откройте помощник и пройдите шаги по порядку."),
        ("Это бесплатно?", "Сами списки и сайт бесплатны. Приложения-клиенты тоже обычно бесплатны, но проверяйте условия на официальной странице."),
    ]),
    ("Установка приложений", [
        ("Какое приложение выбрать на Android?", "Можно начать с v2rayNG или Hiddify. Скачивайте только с официальной страницы проекта на GitHub или из магазина приложений."),
        ("Какое приложение на iPhone?", "Используйте Streisand или Happ из App Store. Найдите приложение по точному названию и проверьте разработчика."),
        ("Почему некоторые приложения архивные?", "Старые проекты Nekoray и NekoBox больше не развиваются. Если хотите использовать их, ищите актуальные форки и проверяйте источник."),
        ("Можно ли не устанавливать приложение?", "Для подписки нужен клиент. Сам сайт ничего не устанавливает на ваше устройство."),
    ]),
    ("Настройка", [
        ("Что такое ссылка-подписка?", "Адрес, по которому приложение скачивает список серверов. Вставьте его в приложение в разделе подписок или импорта по URL."),
        ("Какую ссылку выбрать: основную или «Белый список»?", "Начните с основной. Если она не работает в вашей сети, попробуйте ссылку «Белый список»."),
        ("Как обновлять список серверов?", "В приложении включите автообновление. Интервал в подписке указан в заголовке profile-update-interval."),
        ("Что выбрать из списка серверов?", "Если не разбираетесь — выберите режим автоматического выбора. Он сам выбирает сервер по задержке."),
    ]),
    ("Ошибки", [
        ("Список серверов пустой.", "Подождите и обновите подписку. Проверьте историю обновлений: возможно, источники временно не отвечали."),
        ("Приложение пишет, что ссылка неверная.", "Скопируйте ссылку заново целиком. В начале должно быть https://."),
        ("Подключение есть, но сайты не открываются.", "Попробуйте другой сервер или перезапустите приложение. Проверьте, что VPN не конфликтует с другим VPN или антивирусом."),
        ("Почему сервер работал вчера, а сегодня нет?", "Серверы публичных списков меняются. Это нормальное явление: список обновляется, а старые серверы могут исчезать."),
    ]),
    ("Безопасность", [
        ("Безопасно ли это?", "VPN защищает содержимое трафика, но не делает вас полностью анонимным. Подробности — на странице «Безопасность»."),
        ("Вы просите мой пароль или ключ?", "Нет. Никогда не публикуйте и не отправляйте свои пароли, ключи и ссылки-подписки в чатах и на форумах."),
        ("Почему запись в каталоге не означает, что сервер работает?", "В каталоге перечислены записи из публичных списков. Мы не проверяем их работоспособность, поэтому статус «неизвестно»."),
    ]),
    ("Частые вопросы", [
        ("VPN ускоряет интернет?", "Обычно нет: трафик идёт через дополнительный узел, поэтому скорость чаще ниже."),
        ("Нужно ли включать VPN всё время?", "Нет. Включайте его, когда он нужен, например в общедоступной сети Wi‑Fi."),
        ("Как сообщить об ошибке на сайте?", "Нажмите «Сообщить о проблеме» внизу раздела. Откроется страница GitHub Issues. Не прикладывайте ссылки-подписки и пароли."),
    ]),
]


def help_body():
    blocks = []
    for cat, items in FAQ:
        qs = []
        for q, a in items:
            dq = escape((q + " " + a).lower()).replace('"', '&quot;')
            qs.append(f'<details class="faq" data-q="{dq}"><summary>{escape(q)}</summary><div class="body"><p>{escape(a)}</p></div></details>')
        blocks.append(f'<section aria-labelledby="c-{cat.replace(" ", "-")}" style="margin-top:26px"><h2 id="c-{cat.replace(" ", "-")}" style="font-size:1.4rem">{escape(cat)}</h2>{"".join(qs)}</section>')
    return f"""
<p class="eyebrow">Центр помощи</p>
<h1>Центр помощи</h1>
<p class="lead">Ответы простыми словами. Если не нашли нужное — напишите нам на GitHub.</p>
<div class="field" style="max-width:560px"><label for="faqSearch">Поиск по вопросам</label><input type="search" id="faqSearch" placeholder="Например: ссылка или ошибка" autocomplete="off"></div>
<p class="muted" id="faqCount" aria-live="polite"></p>
<div id="faqList">{''.join(blocks)}</div>
<div class="card" style="margin-top:30px" data-reveal>
  <h2 style="font-size:1.3rem">Не нашли ответ?</h2>
  <p>Опишите проблему и устройство. <b>Не прикладывайте</b> ссылки-подписки, пароли, ключи и конфигурации.</p>
  <p><a class="btn btn-primary" href="{ISSUES}" rel="noopener">Сообщить о проблеме на GitHub</a></p>
</div>
"""


PAGES.append(dict(
    file="help.html",
    title="Центр помощи: ответы на частые вопросы",
    desc="Центр помощи ALL-VPN-ALT: начало работы, установка приложений, настройка, ошибки, безопасность и частые вопросы с поиском.",
    js=["assets/js/pages/help.js"], body=help_body()))

# ---------------------------------------------------------------- БЕЗОПАСНОСТЬ
PAGES.append(dict(
    file="security.html",
    title="Безопасность и прозрачность",
    desc="Откуда берутся данные ALL-VPN-ALT, как они обрабатываются, что значит географическая статистика и какие риски есть у неизвестных сервисов.",
    body="""
<p class="eyebrow">Прозрачность</p>
<h1>Безопасность и прозрачность</h1>
<p class="lead">Здесь написано, что мы делаем с данными, что они означают и чего не гарантируют. Никаких сертификатов доверия и рейтингов у нас нет.</p>

<section data-reveal><h2>Откуда поступают данные</h2>
  <p>Записи берутся из публичных списков, которые публикуют другие авторы: см. страницу <a href="sources.html">«Источники»</a>. Проект скачивает списки, объединяет их, удаляет дубликаты и пропускает строки, которые не удаётся разобрать.</p></section>

<section data-reveal><h2>Как происходит обработка</h2>
  <ol class="card" style="padding-left:40px">
    <li>Скрипт <code>update_sub.py</code> скачивает списки по адресам из своего кода.</li>
    <li>Строки объединяются, дубликаты удаляются, некорректные отбрасываются.</li>
    <li>Определяется страна по адресу IP через GeoIP-сервис ip-api.com. Домены сначала переводятся в адреса.</li>
    <li>Результат записывается в файлы репозитория: подписки, <code>config.json</code>, <code>stats.json</code>, журналы.</li>
  </ol>
  <p class="muted">Код обработки открыт и лежит в том же репозитории.</p></section>

<section data-reveal><h2>Что означает географическая статистика</h2>
  <div class="card"><ul>
    <li><b>«Реал»</b> — страна, которую вернула база GeoIP по адресу IP. Это где зарегистрирован адрес, а не обязательно точное место сервера.</li>
    <li><b>«Заявл»</b> — страна, которая указана в названии записи. Её мог написать автор списка, и она может не совпадать с реальной.</li>
    <li>Если страна не определена, она отмечена как «Неизвестно», а не угадывается.</li>
  </ul></div></section>

<section data-reveal><h2>Почему наличие записи не гарантирует работоспособность</h2>
  <p>Списки публичные и меняются часто. Сервер может быть выключен, заблокирован, переполнен или принадлежать кому-то, кому вы не доверяете. Проект не проверяет работоспособность каждого сервера, поэтому статус проверки показан как «неизвестно».</p></section>

<section data-reveal><h2>Риски использования неизвестных сервисов</h2>
  <div class="card"><ul>
    <li>Сервер, через который идёт трафик, может видеть адреса сайтов, на которые вы заходите.</li>
    <li>Неизвестный владелец сервера теоретически может вести журналы подключений.</li>
    <li>Ссылки и приложения из случайных мест могут содержать вредоносное ПО. Ставьте только с официальных страниц.</li>
    <li>Не вводите пароли от банков и госуслуг через неизвестные сервисы без крайней необходимости.</li>
  </ul></div></section>

<section data-reveal><h2>Персональные данные</h2>
  <p>Сайт не собирает персональные данные, не использует рекламу, счётчики и сторонние скрипты. Тема оформления и прогресс помощника хранятся только в вашем браузере (localStorage). Хостинг GitHub Pages может вести собственные технические журналы — это политика GitHub.</p></section>

<section class="card" data-reveal style="margin-top:24px"><h3>Сообщить о проблеме</h3><p>Не публикуйте ссылки-подписки, пароли и ключи.</p><p><a class="btn" href="<ISSUES>" rel="noopener">Открыть GitHub Issues</a></p></section>
""".replace("<ISSUES>", ISSUES)))

# ---------------------------------------------------------------- РОДИТЕЛЯМ
PAGES.append(dict(
    file="parents.html",
    title="Инструкция для родителей: простыми словами",
    desc="Простая печатная инструкция для родственников: что такое VPN и как настроить его по шагам. Без рекламы.",
    body="""
<p class="eyebrow no-print">Для родителей и близких</p>
<h1>Как настроить VPN: короткая инструкция</h1>
<p class="lead" style="font-size:1.3rem">Эта инструкция — для тех, кто никогда не настраивал VPN. Читайте по одному пункту и не спешите.</p>

<div class="row no-print" style="margin:16px 0">
  <button class="btn btn-primary" type="button" onclick="window.print()">Распечатать инструкцию</button>
  <button class="btn" type="button" data-share="https://whghhgfgfg232.github.io/ALL-VPN-ALT-/parents.html" data-share-text="Инструкция по VPN простыми словами">Отправить родственникам</button>
</div>

<section class="card" style="font-size:1.12rem">
  <h2 style="font-size:1.6rem">Что такое VPN</h2>
  <p>VPN — это защищённый «коридор» в интернете между вашим телефоном или компьютером и другим компьютером. Так ваши данные труднее подсмотреть в общей сети Wi‑Fi.</p>
  <p><b>VPN не делает вас невидимкой</b> и не защищает от мошенников. Будьте внимательны к письмам и звонкам, как и прежде.</p>

  <h2 style="font-size:1.6rem;margin-top:24px">Что нужно</h2>
  <ul>
    <li>Телефон или компьютер, подключённый к интернету.</li>
    <li>Приложение для VPN. Его лучше установить вам вместе с родственником или на <a href="start.html">сайте-помощнике</a>.</li>
    <li>Ссылка, которую вам пришлют. <b>Никому, кроме вас, её не отправляйте.</b></li>
  </ul>

  <h2 style="font-size:1.6rem;margin-top:24px">Шаги</h2>
  <ol style="font-size:1.15rem; line-height:1.8">
    <li>Откройте сайт <b>ALL-VPN-ALT</b> и выберите свое устройство.</li>
    <li>Установите приложение с официальной страницы. Не скачивайте его по ссылкам из сообщений.</li>
    <li>Скопируйте ссылку кнопкой «Скопировать».</li>
    <li>Откройте приложение и добавьте ссылку: обычно кнопка «+» и пункт «из буфера» или «подписка по URL».</li>
    <li>Выберите сервер или режим «Автоматически».</li>
    <li>Нажмите подключение и разрешите VPN, если телефон спросит. Разрешайте только тогда, когда сами начали подключение.</li>
  </ol>

  <h2 style="font-size:1.6rem;margin-top:24px">Если что-то не работает</h2>
  <ul>
    <li>Подождите час и попробуйте снова: список серверов обновляется.</li>
    <li>Попробуйте другой сервер.</li>
    <li>Не меняйте настройки без необходимости и не отправляйте ссылку в чаты.</li>
  </ul>

  <h2 style="font-size:1.6rem;margin-top:24px">Важно помнить</h2>
  <ul>
    <li>Не сообщайте пароли от банков и госуслуг неизвестным людям.</li>
    <li>Если кто-то просит установить программу «для вас» по телефону, это почти всегда мошенничество.</li>
  </ul>
</section>
"""))

# ---------------------------------------------------------------- АРХИВ
def _archive_table(headers, body_id):
    ths = "".join(f'<th scope="col">{h}</th>' for h in headers)
    return (f'<div class="table-wrap stack"><table><thead><tr>{ths}</tr></thead>'
            f'<tbody id="{body_id}"><tr><td colspan="{len(headers)}" class="muted">Загрузка…</td></tr></tbody></table></div>')


PAGES.append(dict(
    file="archive.html",
    title="Архив: страны, удалённые записи и очистка подписки",
    desc="Архив ALL-VPN-ALT: история появления и исчезновения стран, удалённые записи с причинами, журнал очистки подписки и экспорт JSON.",
    js=["assets/js/pages/archive.js"],
    body="""
<p class="eyebrow">Архив</p>
<h1>Архив записей и стран</h1>
<p class="lead">Здесь видно, какие страны появлялись и исчезали, какие записи пропали из подписки и почему, и когда срабатывала очистка при лимите размера. Всё берётся из файлов репозитория.</p>

<div class="note warn-box" role="note"><b>Важно.</b> Исчезновение записи из подписки — это не доказанное отключение сервера. Причина «случайная очистка» означает, что запись есть у источника, но не вошла в ограниченный бюджет подписки.</div>

<section id="egg3" class="card" hidden style="margin:18px 0"></section>

<nav class="row" aria-label="Разделы архива" style="margin:18px 0">
  <a class="btn" href="#countries">Страны</a>
  <a class="btn" href="#removed">Удалённые серверы</a>
  <a class="btn" href="#cleanup">Очистка подписки</a>
  <a class="btn" href="#export">Скачать архив</a>
</nav>

<section id="countries" aria-labelledby="countriesH" data-reveal style="margin-top:20px">
  <h2 id="countriesH">Страны</h2>
  <p class="muted">Страна считается по GeoIP. Записи без определённой страны собраны в категорию «Unknown», а не угадываются.</p>
  <div class="grid" id="countKpis"><div class="card kpi"><div class="l">Загрузка…</div></div></div>

  <h3 style="margin-top:22px">Активные страны</h3>
  """ + _archive_table(["Страна", "Записей сейчас", "Первое наблюдение", "Последнее наблюдение", "Запусков с присутствием", "Возвратов"], "activeList") + """
  <nav class="pager" id="activePager" aria-label="Страницы: активные страны"></nav>

  <h3 style="margin-top:22px">Исчезнувшие страны</h3>
  """ + _archive_table(["Страна", "Записей сейчас", "Первое наблюдение", "Последнее наблюдение", "Запусков с присутствием", "Возвратов"], "removedList") + """
  <nav class="pager" id="removedPager" aria-label="Страницы: исчезнувшие страны"></nav>

  <h3 style="margin-top:22px">Вернувшиеся страны</h3>
  """ + _archive_table(["Страна", "Записей сейчас", "Первое наблюдение", "Последнее наблюдение", "Запусков с присутствием", "Возвратов"], "returnedList") + """
  <nav class="pager" id="returnedPager" aria-label="Страницы: вернувшиеся страны"></nav>

  <h3 style="margin-top:22px">График записей по стране</h3>
  <div class="field" style="max-width:420px"><label for="chartCountry">Страна</label><select id="chartCountry"></select></div>
  <div class="card" id="chartBox" style="margin-top:12px"><p class="loading">Загрузка…</p></div>

  <h3 style="margin-top:22px">История появления и исчезновения</h3>
  """ + _archive_table(["Время", "Страна", "Событие", "Записей"], "eventsList") + """
  <nav class="pager" id="eventsPager" aria-label="Страницы: события стран"></nav>
</section>

<section id="removed" aria-labelledby="removedH" data-reveal style="margin-top:34px">
  <h2 id="removedH">Удалённые серверы</h2>
  <p class="muted">Записи, которые были в подписке и пропали при следующем запуске. Адрес хранится как узел, без UUID, паролей и ключей; идентификатор — короткий отпечаток.</p>
  <div class="grid" id="remKpis"><div class="card kpi"><div class="l">Загрузка…</div></div></div>
  <p class="note" id="remNote" style="margin-top:12px"></p>

  <div class="card" style="margin:16px 0">
    <div class="filters">
      <div class="field" style="grid-column:1/-1"><label for="rQ">Поиск: адрес, протокол, страна, источник или отпечаток</label><input type="search" id="rQ" autocomplete="off"></div>
      <div class="field"><label for="rCountry">Страна</label><select id="rCountry"></select></div>
      <div class="field"><label for="rSource">Источник</label><select id="rSource"></select></div>
      <div class="field"><label for="rReason">Причина</label><select id="rReason"></select></div>
      <div class="field"><label for="rFrom">Удалено с (дата)</label><input type="date" id="rFrom"></div>
      <div class="field"><label for="rTo">Удалено по (дата)</label><input type="date" id="rTo"></div>
    </div>
    <div class="row" style="justify-content:space-between;margin-top:8px">
      <p class="muted" id="rCount" aria-live="polite" style="margin:0"></p>
      <button class="btn btn-ghost" type="button" id="rReset">Сбросить фильтры</button>
    </div>
  </div>

  """ + _archive_table(["Удалено", "Страна", "Источник", "Протокол", "Причина", "Первое обнаружение", "Последнее обнаружение", "Вернулась"], "remList") + """
  <nav class="pager" id="remPager" aria-label="Страницы: удалённые серверы"></nav>
</section>

<section id="cleanup" aria-labelledby="cleanH" data-reveal style="margin-top:34px">
  <h2 id="cleanH">Очистка подписки</h2>
  <p class="muted">Каждый запуск сборщика: размер до и после очистки, сколько записей удалено, и срабатывало ли ограничение размера 4 МБ.</p>
  <div class="grid" id="cleanKpis"><div class="card kpi"><div class="l">Загрузка…</div></div></div>
  <p class="note" id="cleanNote" style="margin-top:12px"></p>
  <label class="row" style="gap:10px;margin:14px 0"><input type="checkbox" id="cOnly" style="width:22px;height:22px"> Показать только запуски с превышением 4 МБ</label>
  """ + _archive_table(["Время", "Размер до", "Размер после", "Записей до", "Записей после", "Удалено при очистке", "Удалено из подписки", "Причина запуска", "Превышение 4 МБ", "Причины"], "runsList") + """
  <nav class="pager" id="runsPager" aria-label="Страницы: запуски очистки"></nav>
</section>

<section id="export" aria-labelledby="exportH" data-reveal style="margin-top:34px">
  <h2 id="exportH">Скачать архив</h2>
  <p class="muted">Файлы формируются сборщиком из реальных данных проекта. Секретов (UUID, паролей, ключей) в них нет.</p>
  <div class="row">
    <button class="btn btn-primary" type="button" data-export="all_vpn_archive.json">Единый архив (all_vpn_archive.json)</button>
    <button class="btn" type="button" data-export="country_history.json">История стран</button>
    <button class="btn" type="button" data-export="removed_servers.json">Удалённые серверы</button>
    <button class="btn" type="button" data-export="removal_log.json">Журнал очистки</button>
  </div>
</section>
"""))

# ---------------------------------------------------------------- ЗАГЛУШКА ОШИБКИ
PAGES.append(dict(
    file="404.html",
    title="Страница не найдена",
    desc="Такой страницы нет. Вернитесь на главную или в центр помощи.",
    body="""
<h1>Страница не найдена</h1>
<p class="lead">Возможно, ссылка устарела. Вернитесь на главную или откройте центр помощи.</p>
<div class="row"><a class="btn btn-primary" href="index.html">На главную</a><a class="btn" href="help.html">Центр помощи</a></div>
"""))


def sitemap():
    urls = [p["file"] for p in PAGES if p["file"] not in ("404.html",)]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for f in urls:
        loc = SITE + ("" if f == "index.html" else f)
        lines.append(f"  <url><loc>{loc}</loc></url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def robots():
    return f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n"


def main():
    os.makedirs(DOCS, exist_ok=True)
    for p in PAGES:
        page(p)
    with open(os.path.join(DOCS, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap())
    with open(os.path.join(DOCS, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots())
    print("страниц:", len(PAGES))


if __name__ == "__main__":
    main()

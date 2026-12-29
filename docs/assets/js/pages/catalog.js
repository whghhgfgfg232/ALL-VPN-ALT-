/* Технический каталог: записи читаются из sub.txt и sub_wl.txt репозитория.
   Секреты (UUID, пароли, ключи, полный адрес с параметрами) на странице не показываются. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var UNK = "Неизвестно";
  var PAGE = 50;
  var PROTO = { vless: "VLESS", vmess: "VMess", trojan: "Trojan", ss: "Shadowsocks", hysteria2: "Hysteria2", hy2: "Hysteria2", tuic: "TUIC" };
  var WL = "Белый список", POOL = "Обычный пул";
  var S = { all: [], view: [], page: 1, meta: null };

  // Флаг страны из блока «Реал: 🇩🇪» в названии записи. Нет флага — «Неизвестно».
  function flagCode(s) {
    var m = s.match(/Реал:\s*([\u{1F1E6}-\u{1F1FF}])([\u{1F1E6}-\u{1F1FF}])/u);
    if (!m) return "";
    return String.fromCharCode(65 + m[1].codePointAt(0) - 0x1F1E6, 65 + m[2].codePointAt(0) - 0x1F1E6);
  }

  function parseLine(line, fromWl) {
    var h = line.indexOf("#");
    var base = h >= 0 ? line.slice(0, h) : line;
    var raw = h >= 0 ? line.slice(h + 1) : "";
    var name;
    try { name = decodeURIComponent(raw); } catch (e) { name = raw; }
    var p = base.indexOf("://");
    if (p < 0) return null;
    var scheme = base.slice(0, p).toLowerCase();
    var proto = PROTO[scheme] || "Другое";

    var host = UNK;
    if (scheme !== "vmess") { // у vmess адрес спрятан внутри base64
      var rest = base.slice(p + 3);
      var at = rest.lastIndexOf("@");
      var hp = (at >= 0 ? rest.slice(at + 1) : rest).split(/[\/?]/)[0];
      hp = hp.replace(/:\d+$/, "");
      if (hp) host = hp;
    }

    var am = name.match(/\[Автор:\s*([^\]]*)\]/);
    var authorsRaw = am ? am[1].split("|")[0] : "";
    var wl = !!fromWl || /\(Белый список\)/.test(authorsRaw);
    var authors = authorsRaw.replace(/\(Белый список\)/g, "").split("+").map(function (x) { return x.trim(); }).filter(Boolean);
    if (!authors.length) authors = [UNK];

    var country = flagCode(name) || UNK;
    var title = name.replace(/\[Автор:[^\]]*\]\s*/, "").replace(/\s+/g, " ").trim() || (proto + " · " + country);
    return { key: base, proto: proto, host: host, country: country, authors: authors, title: title, wl: wl };
  }

  function ingest(map, text, fromWl) {
    text.split("\n").forEach(function (line) {
      line = line.trim();
      if (!line || line.charAt(0) === "#") return;
      var r = parseLine(line, fromWl);
      if (!r) return;
      var old = map.get(r.key);
      if (old) { if (r.wl) old.wl = true; return; }
      map.set(r.key, r);
    });
  }

  function cmp(a, b) { return a.localeCompare(b, "ru"); }
  function optionList(select, values, allLabel) {
    var sel = select.value;
    select.innerHTML = "<option value=\"\">" + allLabel + "</option>" + values.map(function (v) {
      return "<option value=\"" + AV.esc(v) + "\">" + AV.esc(v) + "</option>";
    }).join("");
    select.value = values.indexOf(sel) >= 0 ? sel : "";
  }

  function applyFilters() {
    var q = $("q").value.trim().toLowerCase();
    var fc = $("fCountry").value, fp = $("fProto").value, fs = $("fSource").value, fk = $("fCat").value;
    var sort = $("fSort").value;
    var list = S.all.filter(function (r) {
      if (fc && r.country !== fc) return false;
      if (fp && r.proto !== fp) return false;
      if (fs && r.authors.indexOf(fs) < 0) return false;
      if (fk && (r.wl ? WL : POOL) !== fk) return false;
      if (q) {
        var hay = (r.title + " " + r.host + " " + r.authors.join(" ") + " " + r.country + " " + r.proto).toLowerCase();
        if (hay.indexOf(q) < 0) return false;
      }
      return true;
    });
    var key = {
      name: function (r) { return r.title; },
      country: function (r) { return r.country === UNK ? "\uffff" : r.country; },
      proto: function (r) { return r.proto; },
      source: function (r) { return r.authors[0]; }
    }[sort] || function (r) { return r.title; };
    list.sort(function (a, b) { return cmp(String(key(a)), String(key(b))); });
    S.view = list;
    S.page = 1;
    render();
  }

  function render() {
    var total = S.view.length;
    var pages = Math.max(1, Math.ceil(total / PAGE));
    if (S.page > pages) S.page = pages;
    var from = (S.page - 1) * PAGE;
    var slice = S.view.slice(from, from + PAGE);
    var box = $("catList");
    if (!total) {
      box.innerHTML = "<p class=\"empty\" style=\"grid-column:1/-1\">По этим фильтрам ничего не найдено. Сбросьте фильтры или измените поиск.</p>";
    } else {
      box.innerHTML = slice.map(function (r) {
        var idx = S.all.indexOf(r);
        var t = r.title.length > 90 ? r.title.slice(0, 89) + "…" : r.title;
        return "<button type=\"button\" class=\"item\" data-idx=\"" + idx + "\">" +
          "<span class=\"tag\">" + AV.esc(r.proto) + "</span> <span class=\"tag\">" + AV.esc(r.country) + "</span> " +
          "<span class=\"tag " + (r.wl ? "ok" : "") + "\">" + AV.esc(r.wl ? WL : POOL) + "</span>" +
          "<span class=\"t\" style=\"margin-top:8px\">" + AV.esc(t) + "</span>" +
          "<span class=\"m\">Источник: " + AV.esc(r.authors.join(", ")) + "</span>" +
          "<span class=\"m\">Проверка работоспособности: неизвестно</span></button>";
      }).join("");
    }
    $("resultInfo").textContent = total
      ? "Найдено: " + total.toLocaleString("ru-RU") + " из " + S.all.length.toLocaleString("ru-RU") + ". Страница " + S.page + " из " + pages + "."
      : "Найдено: 0 из " + S.all.length.toLocaleString("ru-RU") + ".";

    var pager = $("pager");
    pager.innerHTML = pages <= 1 ? "" :
      "<button class=\"btn\" type=\"button\" data-page=\"" + (S.page - 1) + "\"" + (S.page === 1 ? " disabled" : "") + ">← Назад</button>" +
      "<span class=\"muted\">Страница " + S.page + " из " + pages + "</span>" +
      "<button class=\"btn\" type=\"button\" data-page=\"" + (S.page + 1) + "\"" + (S.page === pages ? " disabled" : "") + ">Далее →</button>";
  }

  var lastFocus = null;
  function openDetail(idx) {
    var r = S.all[idx];
    if (!r) return;
    lastFocus = document.activeElement;
    $("dTitle").textContent = r.title;
    $("dBody").innerHTML =
      "<dt>Протокол</dt><dd>" + AV.esc(r.proto) + "</dd>" +
      "<dt>Страна (по GeoIP)</dt><dd>" + AV.esc(r.country) + "</dd>" +
      "<dt>Адрес сервера</dt><dd>" + AV.esc(r.host) + "</dd>" +
      "<dt>Источник</dt><dd>" + AV.esc(r.authors.join(", ")) + "</dd>" +
      "<dt>Категория</dt><dd>" + AV.esc(r.wl ? WL : POOL) + "</dd>" +
      "<dt>Проверка работоспособности</dt><dd>Неизвестно: не проводилась</dd>";
    var d = $("detail");
    d.classList.add("show");
    d.setAttribute("aria-hidden", "false");
    $("dClose").focus();
  }
  function closeDetail() {
    var d = $("detail");
    d.classList.remove("show");
    d.setAttribute("aria-hidden", "true");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function renderKpis() {
    var wl = S.all.filter(function (r) { return r.wl; }).length;
    var countries = {}, protos = {};
    S.all.forEach(function (r) { countries[r.country] = 1; protos[r.proto] = 1; });
    var items = [
      [S.all.length, "записей в подписках"],
      [wl, "из них белый список"],
      [Object.keys(countries).length, "стран (включая «Неизвестно»)"],
      [Object.keys(protos).length, "протоколов"]
    ];
    $("catKpis").innerHTML = items.map(function (it) {
      return "<div class=\"card kpi\"><div class=\"v\">" + it[0].toLocaleString("ru-RU") + "</div><div class=\"l\">" + it[1] + "</div></div>";
    }).join("");
  }

  function renderCats() {
    var wl = S.all.filter(function (r) { return r.wl; }).length;
    var authors = (S.meta && S.meta.authors) || [];
    var html = "<div class=\"card\"><h3>Белый список</h3><p>" + wl.toLocaleString("ru-RU") + " записей. Категория по источнику; проверка работоспособности не проводилась.</p></div>" +
      "<div class=\"card\"><h3>Обычный пул</h3><p>" + (S.all.length - wl).toLocaleString("ru-RU") + " записей. Выборка из публичных списков.</p></div>";
    if (authors.length) {
      html += "<div class=\"card\"><h3>Источники (авторы)</h3><p>Всего авторов: " + authors.length + ". Подробности и ссылки — на странице «Источники».</p></div>";
    }
    $("catCards").innerHTML = html;
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!$("catList")) return;
    Promise.all([
      AV.loadText(AV.RAW + "sub.txt"),
      AV.loadText(AV.RAW + "sub_wl.txt"),
      AV.loadJSON(AV.RAW + "stats.json").catch(function () { return null; })
    ]).then(function (parts) {
      var map = new Map();
      ingest(map, parts[0], false);
      ingest(map, parts[1], true);
      S.all = Array.from(map.values());
      S.meta = parts[2];

      var countries = {}, protos = {}, authors = {};
      S.all.forEach(function (r) {
        countries[r.country] = 1; protos[r.proto] = 1;
        r.authors.forEach(function (a) { authors[a] = 1; });
      });
      var cKeys = Object.keys(countries).filter(function (c) { return c !== UNK; }).sort(cmp);
      if (countries[UNK]) cKeys.push(UNK);
      optionList($("fCountry"), cKeys, "Все страны");
      optionList($("fProto"), Object.keys(protos).sort(cmp), "Все протоколы");
      optionList($("fSource"), Object.keys(authors).sort(cmp), "Все источники");

      renderKpis();
      renderCats();
      applyFilters();
      $("resultInfo").setAttribute("data-ready", "1");
    }).catch(function () {
      $("catList").innerHTML = "<p class=\"empty\" style=\"grid-column:1/-1\">Не удалось загрузить файлы подписок из репозитория. Попробуйте позже или откройте файлы на GitHub.</p>";
      $("catKpis").innerHTML = "";
      $("resultInfo").textContent = "";
    });

    var debounce = null;
    $("q").addEventListener("input", function () { clearTimeout(debounce); debounce = setTimeout(applyFilters, 150); });
    ["fCountry", "fProto", "fSource", "fCat", "fSort"].forEach(function (id) {
      $(id).addEventListener("change", applyFilters);
    });
    $("resetFilters").addEventListener("click", function () {
      $("q").value = "";
      ["fCountry", "fProto", "fSource", "fCat"].forEach(function (id) { $(id).value = ""; });
      $("fSort").value = "name";
      applyFilters();
    });
    $("pager").addEventListener("click", function (e) {
      var b = e.target.closest("[data-page]");
      if (!b || b.disabled) return;
      S.page = Number(b.getAttribute("data-page"));
      render();
      $("listH").scrollIntoView({ block: "start" });
    });
    $("catList").addEventListener("click", function (e) {
      var b = e.target.closest("[data-idx]");
      if (b) openDetail(Number(b.getAttribute("data-idx")));
    });
    $("dClose").addEventListener("click", closeDetail);
    $("detail").addEventListener("click", function (e) { if (e.target === $("detail")) closeDetail(); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && $("detail").classList.contains("show")) closeDetail();
    });
  });
})();

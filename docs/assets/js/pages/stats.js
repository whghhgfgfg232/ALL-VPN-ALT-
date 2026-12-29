/* Статистика: только реальные данные из stats.json и stats_history.json. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var UNK = "Неизвестно";

  function num(v) { return typeof v === "number" ? v : 0; }
  function pct(part, total) {
    if (!total) return "—";
    return (part / total * 100).toFixed(1).replace(".", ",") + "%";
  }
  function srcStatus(s) {
    var http = String(s.http_status || "");
    if (http === "200" && num(s.lines_found) > 0) return "Ответ получен, строк: " + s.lines_found;
    if (http === "200") return "Ответ получен, записей нет";
    return "Ошибка: " + (s.error || ("HTTP " + (http || "нет ответа")));
  }
  function table(head, rows) {
    return "<table><thead><tr>" + head.map(function (h) { return "<th scope=\"col\">" + AV.esc(h) + "</th>"; }).join("") +
      "</tr></thead><tbody>" + rows.map(function (r) {
        return "<tr>" + r.map(function (c) { return "<td>" + c + "</td>"; }).join("") + "</tr>";
      }).join("") + "</tbody></table>";
  }

  function renderKpis(st) {
    var box = $("kpis");
    var items = [
      [num(st.unique_nodes), "уникальных записей"],
      [2, "категории: белый список и обычный пул"],
      [(st.sources || []).length, "источников данных"],
      [(st.protocols ? Object.keys(st.protocols).length : 0), "протоколов"],
      [(st.countries || []).filter(function (c) { return c.code !== UNK; }).length, "стран (по GeoIP)"]
    ];
    box.innerHTML = items.map(function (it) {
      return "<div class=\"card kpi\"><div class=\"v\">" + it[0].toLocaleString("ru-RU") + "</div><div class=\"l\">" + AV.esc(it[1]) + "</div></div>";
    }).join("") + "<div class=\"card kpi\"><div class=\"v\" style=\"font-size:1.2rem\">" + AV.esc(st.updated_msk || st.updated_utc || "неизвестно") +
      "</div><div class=\"l\">последнее обновление</div></div>";
  }

  function renderProtocols(st) {
    var p = st.protocols || {};
    var total = Object.keys(p).reduce(function (s, k) { return s + num(p[k]); }, 0);
    var items = Object.keys(p).map(function (k) { return { label: k, value: num(p[k]), suffix: pct(num(p[k]), total) }; });
    items.sort(function (a, b) { return b.value - a.value; });
    var max = items.length ? items[0].value : 0;
    $("protoBars").innerHTML = items.length ? AV.barRows(items, max) : "<p class=\"empty\">Данных о протоколах нет.</p>";
  }

  function renderCountries(st) {
    var list = (st.countries || []).slice();
    var unknown = null;
    list = list.filter(function (c) {
      if (c.code === UNK) { unknown = c; return false; }
      return true;
    });
    var total = list.reduce(function (s, c) { return s + num(c.count); }, 0) + (unknown ? num(unknown.count) : 0);
    var top = list.slice(0, 12).map(function (c) { return { label: c.code, value: num(c.count), suffix: pct(num(c.count), total) }; });
    if (unknown) top.push({ label: UNK, value: num(unknown.count), suffix: pct(num(unknown.count), total) });
    var max = top.length ? Math.max.apply(null, top.map(function (x) { return x.value; })) : 0;
    $("countryBars").innerHTML = top.length ? AV.barRows(top, max, true) : "<p class=\"empty\">Данных о странах нет.</p>";
  }

  function renderAuthors(st) {
    var total = num(st.unique_nodes);
    var list = (st.authors || []).map(function (a) { return { label: a.name, value: num(a.unique_nodes), suffix: pct(num(a.unique_nodes), total) }; });
    list.sort(function (a, b) { return b.value - a.value; });
    var max = list.length ? list[0].value : 0;
    $("authorBars").innerHTML = list.length ? AV.barRows(list, max) : "<p class=\"empty\">Данных по авторам нет.</p>";
  }

  function renderCats(st) {
    var total = num(st.unique_nodes);
    var items = [
      { label: "Белый список", value: num(st.whitelist_nodes), suffix: pct(num(st.whitelist_nodes), total) },
      { label: "Обычный пул", value: num(st.regular_nodes), suffix: pct(num(st.regular_nodes), total) }
    ];
    $("catBars").innerHTML = AV.barRows(items, Math.max(items[0].value, items[1].value), true);
  }

  function renderSizes(st) {
    var s = st.sizes || {};
    var keys = Object.keys(s);
    $("sizes").innerHTML = keys.length
      ? "<dl class=\"kv\">" + keys.map(function (k) { return "<dt>" + AV.esc(k) + "</dt><dd>" + AV.esc(s[k]) + "</dd>"; }).join("") + "</dl>"
      : "<p class=\"empty\">Нет данных о размерах.</p>";
  }

  function renderSources(st) {
    var rows = (st.sources || []).map(function (s) {
      return [AV.esc(s.id), AV.esc(s.author), AV.esc(s.category || UNK), AV.esc(String(s.http_status || UNK)),
        AV.esc(String(s.lines_found != null ? s.lines_found : UNK)), AV.esc(String(s.in_subscription != null ? s.in_subscription : UNK)),
        AV.esc(srcStatus(s))];
    });
    $("srcTable").innerHTML = rows.length
      ? table(["ID", "Автор", "Категория", "HTTP", "Строк найдено", "В подписке", "Результат запуска"], rows)
      : "<p class=\"empty\">Нет данных об источниках.</p>";
  }

  function svgLine(list) {
    var W = 640, H = 220, P = 40;
    var vals = list.map(function (e) { return num(e.unique_nodes); });
    var min = Math.min.apply(null, vals), max = Math.max.apply(null, vals);
    if (max === min) { max = min + 1; }
    var n = list.length;
    function x(i) { return P + (n === 1 ? (W - 2 * P) / 2 : i * (W - 2 * P) / (n - 1)); }
    function y(v) { return H - P - (v - min) / (max - min) * (H - 2 * P); }
    var pts = vals.map(function (v, i) { return x(i).toFixed(1) + "," + y(v).toFixed(1); }).join(" ");
    var dots = vals.map(function (v, i) {
      return "<circle cx=\"" + x(i).toFixed(1) + "\" cy=\"" + y(v).toFixed(1) + "\" r=\"4\" style=\"fill:var(--accent)\"><title>" +
        AV.esc((list[i].msk || list[i].utc || "") + ": " + v.toLocaleString("ru-RU")) + "</title></circle>";
    }).join("");
    return "<svg viewBox=\"0 0 " + W + " " + H + "\" width=\"100%\" role=\"img\" aria-label=\"График числа уникальных записей по снимкам: от " +
      min.toLocaleString("ru-RU") + " до " + max.toLocaleString("ru-RU") + "\" style=\"max-width:100%;height:auto\">" +
      "<line x1=\"" + P + "\" y1=\"" + (H - P) + "\" x2=\"" + (W - P) + "\" y2=\"" + (H - P) + "\" style=\"stroke:var(--line)\"/>" +
      "<line x1=\"" + P + "\" y1=\"" + P + "\" x2=\"" + P + "\" y2=\"" + (H - P) + "\" style=\"stroke:var(--line)\"/>" +
      "<text x=\"4\" y=\"" + (P + 4) + "\" style=\"fill:var(--muted);font-size:12px\">" + max.toLocaleString("ru-RU") + "</text>" +
      "<text x=\"4\" y=\"" + (H - P) + "\" style=\"fill:var(--muted);font-size:12px\">" + min.toLocaleString("ru-RU") + "</text>" +
      "<text x=\"" + P + "\" y=\"" + (H - 8) + "\" style=\"fill:var(--muted);font-size:12px\">" + AV.esc(list[0].msk || list[0].utc || "") + "</text>" +
      "<text x=\"" + (W - P) + "\" y=\"" + (H - 8) + "\" text-anchor=\"end\" style=\"fill:var(--muted);font-size:12px\">" + AV.esc(list[n - 1].msk || list[n - 1].utc || "") + "</text>" +
      "<polyline points=\"" + pts + "\" fill=\"none\" stroke-width=\"3\" style=\"stroke:var(--accent)\"/>" + dots + "</svg>";
  }

  function renderHistory(list) {
    var box = $("history");
    if (!Array.isArray(list) || list.length === 0) {
      box.innerHTML = "<p class=\"note\">Накопление истории не началось: в репозитории пока нет реальных снимков (файл stats_history.json). " +
        "Как только снимки начнут сохраняться, здесь появится график.</p>";
      return;
    }
    var note = list.length === 1
      ? "<p class=\"note\">Накоплен один снимок. Для графика нужно минимум два.</p>"
      : "";
    var chart = list.length >= 2 ? svgLine(list) : "";
    var rows = list.slice(-15).reverse().map(function (e) {
      return [AV.esc(e.msk || e.utc || UNK), AV.esc(num(e.unique_nodes).toLocaleString("ru-RU")),
        AV.esc(num(e.whitelist_nodes).toLocaleString("ru-RU")), AV.esc(num(e.in_subscription).toLocaleString("ru-RU")),
        AV.esc((e.sources_http_ok != null ? e.sources_http_ok : UNK) + " из " + (e.sources_total != null ? e.sources_total : UNK))];
    });
    box.innerHTML = note + chart + "<div class=\"table-wrap stack\" style=\"margin-top:14px\">" +
      table(["Время (МСК)", "Уникальных", "Белый список", "В подписке", "Источников с ответом"], rows) + "</div>";
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!$("kpis")) return;
    AV.loadJSON(AV.RAW + "stats.json").then(function (st) {
      $("updated").textContent = st.updated_msk || st.updated_utc || "неизвестно";
      renderKpis(st);
      renderProtocols(st);
      renderCountries(st);
      renderAuthors(st);
      renderCats(st);
      renderSizes(st);
      renderSources(st);
      AV.animateBars(document);
      AV.revealNew(document);
      return AV.loadJSON(AV.RAW + "stats_history.json").catch(function () { return []; });
    }).then(renderHistory).catch(function () {
      $("kpis").innerHTML = "<div class=\"empty\" style=\"grid-column:1/-1\">Не удалось загрузить stats.json. Попробуйте позже.</div>";
      $("history").innerHTML = "<p class=\"note\">История недоступна: не удалось загрузить данные.</p>";
    });
  });
})();

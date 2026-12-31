/* Архив: страны, удалённые записи, журнал очистки и экспорт.
   Все данные читаются из файлов репозитория. Списки постраничные: тысячи записей не выводятся сразу. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var UNK = "Неизвестно";
  var REASON_LABEL = {
    random_cleanup: "Случайная очистка (бюджет)",
    size_limit: "Ограничение размера",
    duplicate: "Дубликат",
    source_removed: "Источник перестал публиковать",
    invalid_record: "Некорректная запись",
    manual: "Ручное удаление",
    unknown: "Причина не установлена"
  };
  var FILES = ["country_history.json", "removed_servers.json", "removal_log.json"];
  var PER = { countries: 25, events: 50, removed: 50, runs: 30 };
  var pagers = {};   // name -> { items, page, render, per }

  function mskDate(iso) {
    if (!iso) return UNK;
    var d = new Date(iso);
    if (isNaN(d)) return String(iso);
    return d.toLocaleString("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Moscow" }) + " МСК";
  }
  function mb(bytes) {
    if (typeof bytes !== "number") return UNK;
    return (bytes / 1048576).toFixed(2).replace(".", ",") + " МБ";
  }
  function n(v) { return typeof v === "number" ? v.toLocaleString("ru-RU") : UNK; }
  function txt(v) { return v == null || v === "" ? UNK : String(v); }
  function cell(label, value) { return "<td data-label=\"" + AV.esc(label) + "\">" + value + "</td>"; }

  /* ---------- постраничный вывод ---------- */
  function setPaged(name, items, per, renderRow, containerId, pagerId, emptyText) {
    pagers[name] = { items: items, page: 1, per: per, renderRow: renderRow, containerId: containerId, pagerId: pagerId, emptyText: emptyText };
    drawPaged(name);
  }
  function drawPaged(name) {
    var p = pagers[name];
    var pages = Math.max(1, Math.ceil(p.items.length / p.per));
    if (p.page > pages) p.page = pages;
    var from = (p.page - 1) * p.per;
    var box = $(p.containerId), pager = $(p.pagerId);
    if (!p.items.length) {
      var cols = box.closest("table") ? box.closest("table").querySelectorAll("thead th").length : 1;
      box.innerHTML = "<tr><td colspan=\"" + cols + "\" class=\"muted\">" + AV.esc(p.emptyText) + "</td></tr>";
      pager.innerHTML = "";
      return;
    }
    box.innerHTML = p.items.slice(from, from + p.per).map(p.renderRow).join("");
    pager.innerHTML = pages <= 1 ? "" :
      "<button class=\"btn\" type=\"button\" data-pager=\"" + name + "\" data-to=\"" + (p.page - 1) + "\"" + (p.page === 1 ? " disabled" : "") + ">← Назад</button>" +
      "<span class=\"muted\">Страница " + p.page + " из " + pages + " (всего " + n(p.items.length) + ")</span>" +
      "<button class=\"btn\" type=\"button\" data-pager=\"" + name + "\" data-to=\"" + (p.page + 1) + "\"" + (p.page === pages ? " disabled" : "") + ">Далее →</button>";
  }

  /* ---------- график ---------- */
  function lineChart(snaps) {
    var W = 640, H = 220, P = 44;
    var vals = snaps.map(function (s) { return n_(s.records); });
    var min = Math.min.apply(null, vals), max = Math.max.apply(null, vals);
    if (max === min) max = min + 1;
    var len = snaps.length;
    function x(i) { return P + (len === 1 ? (W - 2 * P) / 2 : i * (W - 2 * P) / (len - 1)); }
    function y(v) { return H - P - (v - min) / (max - min) * (H - 2 * P); }
    var pts = vals.map(function (v, i) { return x(i).toFixed(1) + "," + y(v).toFixed(1); }).join(" ");
    var dots = vals.map(function (v, i) {
      return "<circle cx=\"" + x(i).toFixed(1) + "\" cy=\"" + y(v).toFixed(1) + "\" r=\"3.5\" style=\"fill:var(--accent)\"><title>" +
        AV.esc(mskDate(snaps[i].timestamp) + ": " + v.toLocaleString("ru-RU")) + "</title></circle>";
    }).join("");
    return "<svg viewBox=\"0 0 " + W + " " + H + "\" width=\"100%\" role=\"img\" aria-label=\"График записей по снимкам: от " +
      min.toLocaleString("ru-RU") + " до " + max.toLocaleString("ru-RU") + "\" style=\"max-width:100%;height:auto\">" +
      "<line x1=\"" + P + "\" y1=\"" + (H - P) + "\" x2=\"" + (W - P) + "\" y2=\"" + (H - P) + "\" style=\"stroke:var(--line)\"/>" +
      "<line x1=\"" + P + "\" y1=\"" + P + "\" x2=\"" + P + "\" y2=\"" + (H - P) + "\" style=\"stroke:var(--line)\"/>" +
      "<text x=\"4\" y=\"" + (P + 4) + "\" style=\"fill:var(--muted);font-size:12px\">" + max.toLocaleString("ru-RU") + "</text>" +
      "<text x=\"4\" y=\"" + (H - P) + "\" style=\"fill:var(--muted);font-size:12px\">" + min.toLocaleString("ru-RU") + "</text>" +
      "<text x=\"" + P + "\" y=\"" + (H - 8) + "\" style=\"fill:var(--muted);font-size:12px\">" + AV.esc(mskDate(snaps[0].timestamp)) + "</text>" +
      "<text x=\"" + (W - P) + "\" y=\"" + (H - 8) + "\" text-anchor=\"end\" style=\"fill:var(--muted);font-size:12px\">" + AV.esc(mskDate(snaps[len - 1].timestamp)) + "</text>" +
      "<polyline points=\"" + pts + "\" fill=\"none\" stroke-width=\"3\" style=\"stroke:var(--accent)\"/>" + dots + "</svg>";
  }
  function n_(v) { return typeof v === "number" ? v : 0; }

  /* ---------- страны ---------- */
  function renderCountries(doc) {
    var list = Object.keys(doc.countries || {}).map(function (code) {
      var c = doc.countries[code]; c.code = code; return c;
    });
    var active = list.filter(function (c) { return c.status === "active"; })
      .sort(function (a, b) { return n_(b.records_now) - n_(a.records_now); });
    var removed = list.filter(function (c) { return c.status === "removed"; })
      .sort(function (a, b) { return String(b.last_seen).localeCompare(String(a.last_seen)); });
    var returned = list.filter(function (c) { return n_(c.returns) > 0; })
      .sort(function (a, b) { return n_(b.returns) - n_(a.returns); });

    $("countKpis").innerHTML = [
      [list.length, "стран в архиве"], [active.length, "активных сейчас"],
      [removed.length, "исчезли из текущего списка"], [returned.length, "возвращались хотя бы раз"]
    ].map(function (it) {
      return "<div class=\"card kpi\"><div class=\"v\">" + n(it[0]) + "</div><div class=\"l\">" + it[1] + "</div></div>";
    }).join("");

    var head = ["Страна", "Записей сейчас", "Первое наблюдение", "Последнее наблюдение", "Запусков с присутствием", "Возвратов"];
    var rowFn = function (c) {
      return "<tr>" + cell("Страна", "<b>" + AV.esc(c.code) + "</b>") + cell("Записей сейчас", n(c.records_now)) +
        cell("Первое наблюдение", AV.esc(mskDate(c.first_seen))) + cell("Последнее наблюдение", AV.esc(mskDate(c.last_seen))) +
        cell("Запусков с присутствием", n(c.runs_present)) + cell("Возвратов", n(c.returns || 0)) + "</tr>";
    };
    setPaged("active", active, PER.countries, rowFn, "activeList", "activePager", "Активных стран нет.");
    setPaged("removed", removed, PER.countries, rowFn, "removedList", "removedPager", "Исчезнувших стран нет.");
    setPaged("returned", returned, PER.countries, rowFn, "returnedList", "returnedPager", "Возвращённых стран пока нет.");

    // График: выбор страны
    var sel = $("chartCountry");
    var byRecords = list.slice().sort(function (a, b) { return n_(b.records_now) - n_(a.records_now); });
    sel.innerHTML = byRecords.map(function (c) {
      return "<option value=\"" + AV.esc(c.code) + "\">" + AV.esc(c.code) + " (сейчас " + n(c.records_now) + ")</option>";
    }).join("");
    if (byRecords.length) sel.value = (byRecords.find(function (c) { return c.code === "DE"; }) || byRecords[0]).code;
    sel.onchange = function () { drawChart(doc); };
    drawChart(doc);

    // Все события появления и исчезновения
    var events = [];
    list.forEach(function (c) {
      (c.events || []).forEach(function (e) {
        events.push({ code: c.code, ts: e.timestamp, type: e.type, records: e.records });
      });
    });
    events.sort(function (a, b) { return String(b.ts).localeCompare(String(a.ts)); });
    var TYPE = { appeared: "Появилась", disappeared: "Исчезла", returned: "Вернулась" };
    setPaged("events", events, PER.events, function (e) {
      return "<tr>" + cell("Время", AV.esc(mskDate(e.ts))) + cell("Страна", "<b>" + AV.esc(e.code) + "</b>") +
        cell("Событие", AV.esc(TYPE[e.type] || e.type)) + cell("Записей", n(e.records)) + "</tr>";
    }, "eventsList", "eventsPager", "Событий по странам пока нет.");
  }
  function drawChart(doc) {
    var code = $("chartCountry").value;
    var c = doc.countries[code];
    var box = $("chartBox");
    if (!c) { box.innerHTML = "<p class=\"empty\">Нет данных по стране.</p>"; return; }
    var snaps = c.snapshots || [];
    if (snaps.length < 2) {
      box.innerHTML = "<p class=\"note\">Для графика нужно минимум два снимка. Накоплено: " + snaps.length + ".</p>";
      return;
    }
    box.innerHTML = lineChart(snaps);
  }

  /* ---------- удалённые серверы ---------- */
  function renderRemoved(doc) {
    var recs = Array.isArray(doc.records) ? doc.records : [];
    var totals = doc.reason_totals || {};
    $("remKpis").innerHTML = [
      [doc.events_total, "событий удаления всего"], [doc.stored, "подробно хранится (последние)"],
      [totals.random_cleanup, "случайная очистка"], [totals.source_removed, "источник перестал публиковать"]
    ].map(function (it) {
      return "<div class=\"card kpi\"><div class=\"v\">" + n(it[0]) + "</div><div class=\"l\">" + it[1] + "</div></div>";
    }).join("");
    $("remNote").textContent = "Хранится подробно последние " + n(doc.max_stored) + " событий; счётчики по причинам — за всё время. " +
      "Исчезновение записи из подписки не означает, что сервер отключён: см. причины ниже.";

    fillSelect("rCountry", recs.map(function (r) { return r.country; }), "Все страны");
    fillSelect("rSource", [].concat.apply([], recs.map(function (r) { return r.sources || []; })), "Все источники");
    var rs = $("rReason");
    rs.innerHTML = "<option value=\"\">Все причины</option>" + Object.keys(REASON_LABEL).map(function (k) {
      return "<option value=\"" + k + "\">" + AV.esc(REASON_LABEL[k]) + "</option>";
    }).join("");

    var apply = function () {
      var q = $("rQ").value.trim().toLowerCase();
      var fc = $("rCountry").value, fs = $("rSource").value, fr = rs.value;
      var from = $("rFrom").value, to = $("rTo").value;
      var list = recs.filter(function (r) {
        if (fc && r.country !== fc) return false;
        if (fs && (r.sources || []).indexOf(fs) < 0) return false;
        if (fr && r.reason !== fr) return false;
        var day = String(r.removed_at || "").slice(0, 10);
        if (from && day < from) return false;
        if (to && day > to) return false;
        if (q) {
          var hay = [r.host, r.protocol, r.country, r.id].concat(r.sources || []).join(" ").toLowerCase();
          if (hay.indexOf(q) < 0) return false;
        }
        return true;
      });
      $("rCount").textContent = "Найдено: " + n(list.length) + " из " + n(recs.length) + " хранимых.";
      setPaged("removed", list, PER.removed, function (r) {
        return "<tr>" + cell("Удалено", AV.esc(mskDate(r.removed_at))) + cell("Страна", AV.esc(txt(r.country))) +
          cell("Источник", AV.esc((r.sources || []).join(", ") || UNK)) + cell("Протокол", AV.esc(txt(r.protocol))) +
          cell("Причина", AV.esc(REASON_LABEL[r.reason] || r.reason)) + cell("Первое обнаружение", AV.esc(mskDate(r.first_seen))) +
          cell("Последнее обнаружение", AV.esc(mskDate(r.last_seen))) + cell("Вернулась", r.returned_at ? AV.esc(mskDate(r.returned_at)) : "нет") + "</tr>";
      }, "remList", "remPager", "По этим фильтрам записей нет.");
    };
    ["rQ", "rCountry", "rSource", "rReason", "rFrom", "rTo"].forEach(function (id) {
      var e = $(id);
      e.addEventListener(e.tagName === "SELECT" || e.type === "date" ? "change" : "input", apply);
    });
    $("rReset").addEventListener("click", function () {
      ["rQ", "rFrom", "rTo"].forEach(function (id) { $(id).value = ""; });
      ["rCountry", "rSource", "rReason"].forEach(function (id) { $(id).value = ""; });
      apply();
    });
    apply();
  }
  function fillSelect(id, values, all) {
    var uniq = Array.from(new Set(values.filter(function (v) { return v; }))).sort(function (a, b) { return String(a).localeCompare(String(b), "ru"); });
    $(id).innerHTML = "<option value=\"\">" + all + "</option>" + uniq.map(function (v) {
      return "<option value=\"" + AV.esc(v) + "\">" + AV.esc(v) + "</option>";
    }).join("");
  }

  /* ---------- очистка подписки ---------- */
  function renderCleanup(log) {
    var runs = Array.isArray(log.runs) ? log.runs : [];
    var exceeded = runs.filter(function (r) { return r.limit_4mb_exceeded; });
    var removedSum = runs.reduce(function (s, r) { return s + n_(r.subscription_removed); }, 0);
    $("cleanKpis").innerHTML = [
      [runs.length, "запусков в журнале"], [exceeded.length, "запусков с превышением 4 МБ"],
      [removedSum, "записей удалено из подписки"], [runs.length ? runs[runs.length - 1].size_before_bytes : null, "размер до очистки в последнем запуске, байт"]
    ].map(function (it) {
      return "<div class=\"card kpi\"><div class=\"v\">" + (typeof it[0] === "number" ? n(it[0]) : UNK) + "</div><div class=\"l\">" + it[1] + "</div></div>";
    }).join("");
    $("cleanNote").textContent = "Алгоритм «" + (log.algorithm || UNK) + "»: обычный пул перемешивается случайно и обрезается по бюджету " +
      "2.8 МБ; белый список не режется. Записи, не попавшие в бюджет, получают причину random_cleanup. Лимит клиента — 4 МБ.";

    var drawRuns = function () {
      var only = $("cOnly").checked;
      var list = runs.slice().reverse().filter(function (r) { return !only || r.limit_4mb_exceeded; });
      setPaged("runs", list, PER.runs, function (r) {
        var by = r.by_reason || {};
        var reasons = Object.keys(by).filter(function (k) { return by[k]; }).map(function (k) {
          return (REASON_LABEL[k] || k) + ": " + n(by[k]);
        }).join("; ") || "нет";
        return "<tr>" + cell("Время", AV.esc(r.msk || mskDate(r.utc))) +
          cell("Размер до очистки", AV.esc(mb(r.size_before_bytes))) + cell("Размер после", AV.esc(mb(r.size_after_bytes))) +
          cell("Записей до", n(r.nodes_before)) + cell("Записей после", n(r.nodes_after)) +
          cell("Удалено при очистке", n(r.cleanup_removed)) + cell("Удалено из подписки", n(r.subscription_removed)) +
          cell("Причина запуска", r.cause === "size_limit" ? "Ограничение размера" : "Нет очистки") +
          cell("Превышение 4 МБ", r.limit_4mb_exceeded ? "<span class=\"tag warn\">да</span>" : "нет") +
          cell("Причины", AV.esc(reasons)) + "</tr>";
      }, "runsList", "runsPager", "Запусков с этим фильтром нет.");
    };
    $("cOnly").addEventListener("change", drawRuns);
    drawRuns();
  }

  /* ---------- пасхалка 3: исторический архив ---------- */
  function egg3(history, log) {
    var found = null;
    (Array.isArray(history) ? history : []).forEach(function (e) {
      if (e && typeof e.msk === "string" && e.msk.indexOf("2026-12-31") === 0) found = e.msk;
    });
    (log && Array.isArray(log.runs) ? log.runs : []).forEach(function (r) {
      if (r && typeof r.msk === "string" && r.msk.indexOf("2026-12-31") === 0) found = r.msk;
    });
    if (!found) return;  // показываем только при наличии реального снимка за 31.12.2026
    var box = $("egg3");
    box.hidden = false;
    box.innerHTML = "<p class=\"eyebrow\">Исторический архив</p><p style=\"margin:0\"><b>31.12.2026 — Последнее обновление года</b></p>" +
      "<p class=\"muted\" style=\"margin:4px 0 0\">Снимок данных: " + AV.esc(found) + "</p>";
  }

  /* ---------- экспорт ---------- */
  function download(file) {
    AV.loadText(AV.RAW + file).then(function (text) {
      var blob = new Blob([text], { type: "application/json;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url; a.download = file;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      AV.toast("Файл " + file + " подготовлен к скачиванию");
    }).catch(function () {
      AV.toast("Файл пока недоступен: архив ещё не накоплен в репозитории");
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!$("countKpis")) return;
    var missing = function (id, msg) { $(id).innerHTML = "<p class=\"note\">" + AV.esc(msg) + "</p>"; };
    var NOT_YET = "Накопление истории не началось: файлов архива в репозитории пока нет. Они появятся после первого запуска сборщика с архивом.";

    Promise.all(FILES.map(function (f) { return AV.loadJSON(AV.RAW + f).catch(function () { return null; }); }))
      .then(function (docs) {
        var country = docs[0], removed = docs[1], log = docs[2];
        if (!country || !country.countries) missing("countKpis", NOT_YET);
        else renderCountries(country);
        if (!removed || !Array.isArray(removed.records)) { missing("remKpis", NOT_YET); $("remList").innerHTML = "<tr><td colspan=\"8\" class=\"muted\">Нет данных.</td></tr>"; }
        else renderRemoved(removed);
        if (!log || !Array.isArray(log.runs)) missing("cleanKpis", NOT_YET);
        else renderCleanup(log);
        return AV.loadJSON(AV.RAW + "stats_history.json").catch(function () { return null; }).then(function (h) {
          egg3(h, log);
        });
      });

    document.addEventListener("click", function (e) {
      var pb = e.target.closest && e.target.closest("[data-pager]");
      if (pb && !pb.disabled) {
        var name = pb.getAttribute("data-pager");
        pagers[name].page = Number(pb.getAttribute("data-to"));
        drawPaged(name);
        var anchor = pagers[name].containerId;
        var box = $(anchor);
        if (box && box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: "start" });
        return;
      }
      var ex = e.target.closest && e.target.closest("[data-export]");
      if (ex) download(ex.getAttribute("data-export"));
    });

    AV.revealNew(document);
  });
})();

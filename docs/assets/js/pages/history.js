/* История: запуски из GitHub Actions, снимки stats_history.json, ошибки источников из stats.json, коммиты. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var REPO = "whghhgfgfg232/ALL-VPN-ALT-";
  var UNK = "Неизвестно";

  function fmt(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return UNK;
    return d.toLocaleString("ru-RU", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Zurich" });
  }
  function table(head, rows) {
    return "<table><thead><tr>" + head.map(function (h) { return "<th scope=\"col\">" + AV.esc(h) + "</th>"; }).join("") +
      "</tr></thead><tbody>" + rows.map(function (r) {
        return "<tr>" + r.map(function (c) { return "<td>" + c + "</td>"; }).join("") + "</tr>";
      }).join("") + "</tbody></table>";
  }
  function gh(path) {
    return fetch("https://api.github.com/repos/" + REPO + path, { headers: { Accept: "application/vnd.github+json" } })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  }
  var RUN_STATUS = { success: "завершён успешно", failure: "завершён с ошибкой", cancelled: "отменён", skipped: "пропущен" };
  var EVENT = { schedule: "по расписанию", workflow_dispatch: "запущен вручную", push: "при изменении кода" };

  function renderRuns() {
    var box = $("runs");
    gh("/actions/workflows/update.yml/runs?per_page=10").then(function (data) {
      var list = data.workflow_runs || [];
      if (!list.length) { box.innerHTML = "<p class=\"empty\">Запусков пока не найдено.</p>"; return; }
      box.innerHTML = table(["Дата", "Результат", "Как запущен", "Журнал"], list.map(function (r) {
        var st = r.conclusion ? (RUN_STATUS[r.conclusion] || r.conclusion) : "выполняется";
        return [AV.esc(fmt(r.created_at)), AV.esc(st), AV.esc(EVENT[r.event] || r.event || UNK),
          "<a href=\"" + AV.esc(r.html_url) + "\" rel=\"noopener\">Открыть</a>"];
      }));
    }).catch(function () {
      box.innerHTML = "<p class=\"note\">Не удалось загрузить журнал запусков из GitHub. Откройте <a href=\"https://github.com/" + REPO + "/actions\" rel=\"noopener\">вкладку Actions</a>.</p>";
    });
  }

  function renderSnapshots(list) {
    var box = $("snapshots");
    if (!Array.isArray(list) || !list.length) {
      box.innerHTML = "<p class=\"note\">Накопление истории не началось: реальных снимков пока нет. Список появится, когда файл stats_history.json начнёт сохраняться в репозиторий.</p>";
      return;
    }
    box.innerHTML = table(["Время (МСК)", "Уникальных", "Белый список", "В подписке"], list.slice(-30).reverse().map(function (e) {
      return [AV.esc(e.msk || e.utc || UNK), AV.esc(e.unique_nodes), AV.esc(e.whitelist_nodes), AV.esc(e.in_subscription)];
    }));
  }

  function renderErrors(st) {
    var box = $("errors");
    var bad = (st.sources || []).filter(function (s) { return String(s.http_status) !== "200" || s.error; });
    if (!bad.length) {
      box.innerHTML = "<p class=\"note\">В файле stats.json последнего запуска ошибок источников не записано.</p>";
      return;
    }
    box.innerHTML = table(["ID", "Автор", "Код ответа", "Ошибка"], bad.map(function (s) {
      return [AV.esc(s.id), AV.esc(s.author), AV.esc(String(s.http_status || UNK)), AV.esc(s.error || "нет текста ошибки")];
    }));
  }

  function renderCommits() {
    var box = $("commits");
    gh("/commits?per_page=20").then(function (list) {
      if (!list.length) { box.innerHTML = "<p class=\"empty\">Коммитов пока нет.</p>"; return; }
      box.innerHTML = table(["Дата", "Раздел", "Изменение", "Коммит"], list.map(function (c) {
        var auto = c.author && c.author.login === "github-actions[bot]";
        var msg = (c.commit && c.commit.message || "").split("\n")[0];
        return [AV.esc(fmt(c.commit.author.date)), AV.esc(auto ? "Данные (автообновление)" : "Код и сайт"),
          AV.esc(msg), "<a href=\"" + AV.esc(c.html_url) + "\" rel=\"noopener\">" + AV.esc(c.sha.slice(0, 7)) + "</a>"];
      }));
    }).catch(function () {
      box.innerHTML = "<p class=\"note\">Не удалось загрузить коммиты из GitHub. Откройте <a href=\"https://github.com/" + REPO + "/commits/main\" rel=\"noopener\">список коммитов</a>.</p>";
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!$("runs")) return;
    renderRuns();
    AV.loadJSON(AV.RAW + "stats.json").then(function (st) { renderErrors(st); }).catch(function () {
      $("errors").innerHTML = "<p class=\"note\">Не удалось загрузить stats.json.</p>";
    });
    AV.loadJSON(AV.RAW + "stats_history.json").catch(function () { return []; }).then(renderSnapshots);
    renderCommits();
    AV.revealNew(document);
  });
})();

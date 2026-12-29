/* Источники: авторы и результаты последнего запуска из stats.json. Ссылки на репозитории — в HTML (берутся из кода сборщика). */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var UNK = "Неизвестно";

  function num(v) { return typeof v === "number" ? v : 0; }
  function statusText(s) {
    var http = String(s.http_status || "");
    if (http === "200" && num(s.lines_found) > 0) return "Ответ получен, строк: " + s.lines_found;
    if (http === "200") return "Ответ получен, записей нет";
    return "Ошибка: " + (s.error || ("HTTP " + (http || "нет ответа")));
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!$("authors")) return;
    AV.loadJSON(AV.RAW + "stats.json").then(function (st) {
      var authors = st.authors || [];
      $("authors").innerHTML = authors.length ? authors.map(function (a) {
        return "<article class=\"card\" data-reveal><h3 style=\"font-size:1.2rem\">" + AV.esc(a.name) + "</h3>" +
          "<p class=\"muted\" style=\"margin:0\">Уникальных записей: <b>" + num(a.unique_nodes).toLocaleString("ru-RU") + "</b></p>" +
          "<p class=\"muted\" style=\"margin:4px 0 0\">В белом списке: " + num(a.whitelist_nodes).toLocaleString("ru-RU") +
          ". В подписке: " + num(a.in_subscription).toLocaleString("ru-RU") + ".</p></article>";
      }).join("") : "<p class=\"empty\">Данных об авторах нет.</p>";

      var rows = (st.sources || []).map(function (s) {
        return "<tr><td>" + AV.esc(s.id) + "</td><td>" + AV.esc(s.author || UNK) + "</td><td>" + AV.esc(s.category || UNK) +
          "</td><td>" + AV.esc(statusText(s)) + "</td></tr>";
      });
      $("srcList").innerHTML = rows.length
        ? "<table><thead><tr><th scope=\"col\">ID</th><th scope=\"col\">Автор</th><th scope=\"col\">Категория</th><th scope=\"col\">Результат последнего запуска</th></tr></thead><tbody>" + rows.join("") + "</tbody></table>"
        : "<p class=\"empty\">Данных об источниках нет.</p>";
      AV.revealNew(document);
    }).catch(function () {
      $("authors").innerHTML = "<p class=\"note\">Не удалось загрузить stats.json.</p>";
      $("srcList").innerHTML = "";
    });
  });
})();

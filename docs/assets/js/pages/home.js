/* Главная: короткая статистика из stats.json, QR и последние коммиты GitHub. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;

  function countCountries(list) {
    return (list || []).filter(function (c) { return c && c.code && c.code !== "Неизвестно"; }).length;
  }
  function fmtDate(iso) {
    var d = new Date(iso);
    return isNaN(d) ? "" : d.toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" });
  }

  document.addEventListener("DOMContentLoaded", function () {
    if ($("homeQr")) AV.renderQR($("homeQr"), AV.SITE);

    var kpis = document.querySelectorAll("#kpis .kpi .v");
    AV.loadJSON(AV.RAW + "stats.json").then(function (st) {
      $("lastUpdate").textContent = st.updated_msk || st.updated_utc || "неизвестно";
      AV.countUp(kpis[0], st.unique_nodes);
      AV.countUp(kpis[1], st.whitelist_nodes);
      AV.countUp(kpis[2], (st.authors || []).length);
      AV.countUp(kpis[3], countCountries(st.countries));
      $("statsNote").textContent = "Цифры взяты из файла stats.json в репозитории. Страна определяется по адресу IP и может быть неточной.";
    }).catch(function () {
      $("lastUpdate").textContent = "не удалось загрузить";
      kpis.forEach(function (el) { el.textContent = "—"; });
      $("statsNote").textContent = "Не удалось загрузить stats.json. Попробуйте обновить страницу позже.";
    });

    var ul = $("recentChanges");
    fetch("https://api.github.com/repos/whghhgfgfg232/ALL-VPN-ALT-/commits?per_page=5", {
      headers: { Accept: "application/vnd.github+json" }
    }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (list) {
      ul.classList.remove("loading");
      if (!list.length) { ul.innerHTML = "<li>Коммитов пока нет.</li>"; return; }
      ul.innerHTML = list.map(function (c) {
        var msg = (c.commit && c.commit.message || "").split("\n")[0];
        var date = fmtDate(c.commit && c.commit.author && c.commit.author.date);
        return "<li style=\"margin:6px 0\"><span class=\"muted\">" + AV.esc(date) + "</span> — " +
          "<a href=\"" + AV.esc(c.html_url) + "\" rel=\"noopener\">" + AV.esc(msg) + "</a></li>";
      }).join("");
    }).catch(function () {
      ul.classList.remove("loading");
      ul.innerHTML = "<li>Не удалось загрузить историю из GitHub. Откройте <a href=\"https://github.com/whghhgfgfg232/ALL-VPN-ALT-/commits/main\" rel=\"noopener\">список коммитов</a>.</li>";
    });
  });
})();

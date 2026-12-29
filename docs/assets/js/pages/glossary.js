/* Словарь: поиск по терминам. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;

  document.addEventListener("DOMContentLoaded", function () {
    var input = $("termSearch");
    if (!input) return;
    var cards = Array.prototype.slice.call(document.querySelectorAll(".term"));
    var count = $("termCount");

    function apply() {
      var q = input.value.trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (c) {
        var hit = !q || (c.getAttribute("data-term") || "").indexOf(q) >= 0 || c.textContent.toLowerCase().indexOf(q) >= 0;
        c.hidden = !hit;
        if (hit) shown++;
      });
      count.textContent = q ? "Найдено терминов: " + shown + " из " + cards.length : "Всего терминов: " + cards.length;
    }
    input.addEventListener("input", apply);
    apply();
  });
})();

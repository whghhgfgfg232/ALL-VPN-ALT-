/* Центр помощи: поиск по вопросам и ответам. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;

  document.addEventListener("DOMContentLoaded", function () {
    var input = $("faqSearch");
    if (!input) return;
    var items = Array.prototype.slice.call(document.querySelectorAll("details.faq[data-q]"));
    var sections = Array.prototype.slice.call(document.querySelectorAll("#faqList > section"));
    var count = $("faqCount");

    function apply() {
      var q = input.value.trim().toLowerCase();
      var shown = 0;
      items.forEach(function (d) {
        var hit = !q || d.getAttribute("data-q").indexOf(q) >= 0;
        d.hidden = !hit;
        if (hit) shown++;
        if (q && hit) d.open = true;
      });
      sections.forEach(function (s) {
        s.hidden = !s.querySelector("details.faq:not([hidden])");
      });
      count.textContent = q
        ? (shown ? "Найдено вопросов: " + shown + " из " + items.length : "Ничего не найдено. Попробуйте другое слово или напишите нам на GitHub.")
        : "Вопросов: " + items.length;
    }
    input.addEventListener("input", apply);
    apply();
  });
})();

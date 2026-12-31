/* Новогодние пасхалки 2027. Работают только в окне 31 декабря — 1 января по Москве
   (UTC+3, без летнего времени). Вне окна праздничных элементов нет.
   Пасхалки: 1 — новогодний режим (баннер, снег один раз), 2 — логотип ×7,
   4 — GG EASY 2027 (последовательные нажатия), 5 — обратный отсчёт. Пасхалку 3 выводит archive.js. */
(function () {
  "use strict";
  var AV = window.AV;
  if (!AV) return;

  var MSK = 3 * 3600 * 1000;
  var START = Date.UTC(2026, 11, 31) - MSK;   // 2026-12-31 00:00 МСК
  var NY = Date.UTC(2027, 0, 1) - MSK;        // 2027-01-01 00:00 МСК
  var END = Date.UTC(2027, 0, 2) - MSK;       // 2027-01-02 00:00 МСК (конец 1 января)
  var HIDE_KEY = "av-ny-banner-hidden-2027";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Фаза: "off" | "countdown" | "celebrate". Используется и в тестах.
  AV.nyState = function (now) {
    var t = typeof now === "number" ? now : Date.now();
    if (t < START || t >= END) return { phase: "off", left: 0 };
    if (t < NY) return { phase: "countdown", left: NY - t };
    return { phase: "celebrate", left: 0 };
  };
  AV.nyFormat = function (ms) {
    var s = Math.floor(ms / 1000);
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    return h + " ч " + p(m) + " мин " + p(sec) + " с";
  };

  var st = AV.nyState(Date.now());
  var active = st.phase !== "off";
  var root = document.documentElement;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  /* ---------- 1. Новогодний режим ---------- */
  function banner() {
    var b = el("div", "ny-banner");
    b.id = "nyBanner";
    var text = el("span", "ny-text");
    text.id = "nyText";
    var hide = el("button", "btn ny-hide", "Скрыть");
    hide.type = "button";
    hide.setAttribute("aria-label", "Скрыть праздничное сообщение");
    hide.addEventListener("click", function () {
      try { localStorage.setItem(HIDE_KEY, "1"); } catch (e) {}
      b.remove();
    });
    b.appendChild(text);
    b.appendChild(hide);
    document.querySelector("header.site-header").insertAdjacentElement("afterend", b);
    return text;
  }

  function snow() {
    if (reduce) return;
    var box = el("div", "ny-snow");
    box.setAttribute("aria-hidden", "true");
    for (var i = 0; i < 14; i++) {
      var f = el("span", "ny-flake", "❄");
      f.style.left = (Math.round(Math.random() * 1000) / 10) + "%";
      f.style.animationDuration = (7 + Math.round(Math.random() * 40) / 10) + "s";
      f.style.animationDelay = (Math.round(Math.random() * 30) / 10) + "s";
      f.style.fontSize = (10 + Math.round(Math.random() * 10)) + "px";
      box.appendChild(f);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 12000);  // снег идёт один раз, не постоянно
  }

  function setupNewYear() {
    root.classList.add("ny-on");
    // Тема по умолчанию для праздника — тёмная, но только если пользователь сам ничего не выбирал
    if (AV.applyTheme && !(AV.savedTheme && AV.savedTheme()) && root.getAttribute("data-theme") !== "dark") {
      AV.applyTheme("dark");
    }
    var hidden = false;
    try { hidden = localStorage.getItem(HIDE_KEY) === "1"; } catch (e) {}
    if (!hidden) {
      var textEl = banner();
      var tick = function () {
        var s = AV.nyState(Date.now());
        if (s.phase === "off") { var b = document.getElementById("nyBanner"); if (b) b.remove(); return false; }
        if (s.phase === "countdown") {
          // Пасхалка 5: обратный отсчёт по Москве
          textEl.textContent = "До Нового года по Москве: " + AV.nyFormat(s.left);
        } else {
          // После наступления 2027 года отсчёт заменяется праздничным сообщением
          textEl.textContent = "С Новым годом! 🎄";
        }
        return true;
      };
      if (tick()) {
        var timer = setInterval(function () { if (!tick()) clearInterval(timer); }, 1000);
      }
      snow();
    }
  }

  /* ---------- 2. Секретный код 2027: логотип ×7 ---------- */
  var logoCount = 0, logoTimer = null;
  function eggModal() {
    var wrap = el("div", "egg-modal");
    wrap.id = "eggModal";
    var box = el("div", "egg-box");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-labelledby", "eggTitle");
    var h = el("h2", "", "Секретный код 2027");
    h.id = "eggTitle";
    h.style.fontSize = "1.3rem";
    var p = el("p", "", "2027: соединение установлено. Новый год загружен на 100%.");
    var btn = el("button", "btn btn-primary", "Закрыть");
    btn.type = "button";
    btn.addEventListener("click", function () { wrap.remove(); });
    box.appendChild(h); box.appendChild(p); box.appendChild(btn);
    wrap.appendChild(box);
    wrap.addEventListener("click", function (e) { if (e.target === wrap) wrap.remove(); });
    document.addEventListener("keydown", function esc(e) {
      if (e.key === "Escape" && document.getElementById("eggModal")) { wrap.remove(); document.removeEventListener("keydown", esc); }
    });
    document.body.appendChild(wrap);
    btn.focus();
  }
  function setupLogo() {
    var logo = document.querySelector(".brand");
    if (!logo) return;
    logo.addEventListener("click", function (e) {
      // На главной клик по логотипу не перезагружает страницу, а считается для пасхалки
      var target = (logo.getAttribute("href") || "").split("/").pop();
      var here = location.pathname.split("/").pop() || "index.html";
      if (target !== here) return;
      e.preventDefault();
      logoCount++;
      clearTimeout(logoTimer);
      logoTimer = setTimeout(function () { logoCount = 0; }, 4000);
      if (logoCount >= 7) {
        logoCount = 0;
        eggModal();
      }
    });
  }

  /* ---------- 4. GG EASY 2027: последовательные нажатия ---------- */
  var seq = [], seqStep = 0, seqTimer = null;
  function ggLabel() {
    var l = el("div", "gg-label", "GG EASY 2027");
    l.setAttribute("role", "status");
    document.body.appendChild(l);
    setTimeout(function () { l.remove(); }, 3500);
  }
  function setupGG() {
    var targets = [
      { sel: "#themeBtn", step: 1 },
      { sel: ".eyebrow", step: 2 },
      { sel: ".pill", step: 3 }
    ];
    document.addEventListener("click", function (e) {
      var hit = 0;
      for (var i = 0; i < targets.length; i++) {
        if (e.target.closest && e.target.closest(targets[i].sel)) { hit = targets[i].step; break; }
      }
      if (!hit) return; // обычные клики не сбрасывают, но и не продвигают
      clearTimeout(seqTimer);
      seqTimer = setTimeout(function () { seqStep = 0; }, 6000);
      if (hit === seqStep + 1) {
        seqStep = hit;
        if (seqStep === 3) { seqStep = 0; ggLabel(); }
      } else {
        seqStep = hit === 1 ? 1 : 0; // неверный порядок: начинаем заново
      }
    });
  }

  var started = false;
  function start() {
    if (started) return;  // защита от повторной инициализации: обработчики не дублируются
    started = true;
    setupLogo();
    setupGG();
    if (active) setupNewYear();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();

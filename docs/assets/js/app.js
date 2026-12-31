/* ALL-VPN-ALT 2.0 — общий скрипт. Без трекеров и сторонних скриптов. */
(function () {
  "use strict";
  var RAW = "https://raw.githubusercontent.com/whghhgfgfg232/ALL-VPN-ALT-/main/";
  var REPO = "https://github.com/whghhgfgfg232/ALL-VPN-ALT-";
  var SITE = "https://whghhgfgfg232.github.io/ALL-VPN-ALT-/";

  var AV = window.AV = {
    RAW: RAW, REPO: REPO, SITE: SITE,
    $: function (id) { return document.getElementById(id); },
    esc: function (s) {
      return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    },
    fmt: function (n) { return typeof n === "number" ? n.toLocaleString("ru-RU") : "—"; }
  };

  /* ---------- тема ---------- */
  var THEME_KEY = "av-theme";
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    var b = AV.$("themeBtn");
    if (b) {
      b.textContent = t === "light" ? "☀" : "☾";
      b.setAttribute("aria-label", t === "light" ? "Светлая тема включена. Переключить на тёмную" : "Тёмная тема включена. Переключить на светлую");
      b.setAttribute("title", b.getAttribute("aria-label"));
    }
  }
  function currentTheme() {
    var saved = null;
    try { saved = localStorage.getItem(THEME_KEY); } catch (e) {}
    if (saved === "light" || saved === "dark") return saved;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  applyTheme(currentTheme());
  AV.applyTheme = applyTheme;
  AV.savedTheme = function () { try { return localStorage.getItem(THEME_KEY); } catch (e) { return null; } };
  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(currentTheme());
    var b = AV.$("themeBtn");
    if (b) b.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
      applyTheme(next);
      AV.toast(next === "light" ? "Включена светлая тема" : "Включена тёмная тема");
    });
    markCurrentNav();
    initReveal();
    initMenuClose();
  });

  /* ---------- меню ---------- */
  function markCurrentNav() {
    var here = location.pathname.split("/").pop() || "index.html";
    document.querySelectorAll(".menu a[href]").forEach(function (a) {
      var target = a.getAttribute("href").split("#")[0];
      if (target === here || (here === "" && target === "index.html")) a.setAttribute("aria-current", "page");
    });
  }
  function initMenuClose() {
    var nav = document.querySelector(".menu"), btn = AV.$("menuBtn");
    if (!nav || !btn) return;
    btn.addEventListener("click", function () {
      var open = !nav.classList.contains("open");
      nav.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("click", function (e) {
      if (nav.classList.contains("open") && !nav.contains(e.target)) { nav.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) { nav.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); btn.focus(); }
    });
  }

  /* ---------- уведомления ---------- */
  var toastTimer = null;
  AV.toast = function (msg) {
    var t = AV.$("toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove("show"); }, 2200);
  };

  /* ---------- копирование и «Поделиться» ---------- */
  AV.copy = function (text) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) {}
      ta.remove();
      AV.toast(ok ? "Ссылка скопирована" : "Не удалось скопировать. Выделите текст вручную.");
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { AV.toast("Ссылка скопирована"); }, fallback);
    } else { fallback(); }
  };
  AV.share = function (title, url, text) {
    if (navigator.share) {
      navigator.share({ title: title, text: text || title, url: url }).catch(function () {});
    } else {
      AV.copy(url);
    }
  };
  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-copy]");
    if (el) { AV.copy(el.getAttribute("data-copy")); return; }
    var sh = e.target.closest && e.target.closest("[data-share]");
    if (sh) { AV.share(document.title, sh.getAttribute("data-share"), sh.getAttribute("data-share-text") || document.title); }
  });

  /* ---------- QR-код (локальная библиотека) ---------- */
  AV.qrSvg = function (text) {
    if (typeof qrcode !== "function") return "";
    var q = qrcode(0, "M"); q.addData(text); q.make();
    return q.createSvgTag(4, 0);
  };
  AV.renderQR = function (el, text) {
    el.innerHTML = AV.qrSvg(text);
    var svg = el.querySelector("svg");
    if (svg) { svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "QR-код: " + text); }
  };

  /* ---------- загрузка данных ---------- */
  AV.loadJSON = function (urls) {
    urls = [].concat(urls);
    return urls.reduce(function (p, url) {
      return p.catch(function () {
        return fetch(url, { cache: "no-store" }).then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        });
      });
    }, Promise.reject(new Error("start")));
  };
  AV.loadText = function (url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.text();
    });
  };

  /* ---------- появление элементов ---------- */
  function initReveal() {
    var els = document.querySelectorAll("[data-reveal]");
    if (!("IntersectionObserver" in window)) { els.forEach(function (el) { el.classList.add("in"); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.08 });
    els.forEach(function (el) { io.observe(el); });
  }
  AV.revealNew = function (root) {
    if (!("IntersectionObserver" in window)) return;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.08 });
    (root || document).querySelectorAll("[data-reveal]:not(.in)").forEach(function (el) { io.observe(el); });
  };

  /* ---------- полоски прогресса ---------- */
  AV.animateBars = function (root) {
    requestAnimationFrame(function () {
      (root || document).querySelectorAll(".fill[data-w]").forEach(function (el) { el.style.width = el.getAttribute("data-w") + "%"; });
    });
  };
  AV.barRows = function (items, max, alt) {
    max = Math.max(1, max || 1);
    return items.map(function (it) {
      var pct = Math.max(it.value > 0 ? 2 : 0, Math.round(it.value / max * 100));
      return '<div class="bar-row"><div class="top"><span>' + AV.esc(it.label) + '</span><span><b>' +
        AV.fmt(it.value) + '</b>' + (it.suffix ? ' <span class="muted">' + AV.esc(it.suffix) + '</span>' : "") + '</span></div>' +
        '<div class="track" role="presentation"><div class="fill' + (alt ? " alt" : "") + '" data-w="' + pct + '"></div></div></div>';
    }).join("");
  };
  AV.countUp = function (el, to) {
    if (typeof to !== "number") { el.textContent = "—"; return; }
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) { el.textContent = AV.fmt(to); return; }
    var start = performance.now(), dur = 900;
    (function step(now) {
      var k = Math.min(1, (now - start) / dur);
      el.textContent = AV.fmt(Math.round(to * (1 - Math.pow(1 - k, 3))));
      if (k < 1) requestAnimationFrame(step);
    })(start);
  };
  AV.fmtDate = function (s) { return s || "неизвестно"; };
})();

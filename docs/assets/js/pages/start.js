/* Пошаговый помощник для новичков. Ничего не устанавливает и не подключает.
   Прогресс хранится только в localStorage этого браузера. */
(function () {
  "use strict";
  var AV = window.AV, $ = AV.$;
  var KEY = "av-wizard-v1";
  var TOTAL = 6;
  var NAMES = ["Устройство", "Цель", "Приложение", "Ссылка", "Действия", "Проверка"];
  var DEVICE_NAMES = { android: "Android", iphone: "iPhone", windows: "Windows", other: "Другое устройство" };

  var APPS = {
    android: [
      { n: "v2rayNG", d: "Клиент с открытым кодом для Android. Ставьте со страницы проекта на GitHub.", u: "https://github.com/2dust/v2rayNG" },
      { n: "Hiddify", d: "Клиент с открытым кодом, работает со ссылками-подписками.", u: "https://github.com/hiddify/hiddify-app" }
    ],
    iphone: [
      { n: "Streisand", d: "Клиент для iPhone. Найдите его в App Store по точному названию и проверьте разработчика.", u: null },
      { n: "Happ", d: "Клиент для iPhone. Найдите его в App Store по точному названию и проверьте разработчика.", u: null }
    ],
    windows: [
      { n: "Hiddify", d: "Клиент с открытым кодом для Windows. Скачивайте со страницы проекта на GitHub, раздел Releases.", u: "https://github.com/hiddify/hiddify-app" }
    ],
    other: [
      { n: "Hiddify", d: "Клиент с открытым кодом для нескольких систем. Скачивайте только с официальной страницы.", u: "https://github.com/hiddify/hiddify-app" }
    ]
  };

  var CHECKLISTS = {
    android: [
      "Установите приложение из шага 3 с официальной страницы.",
      "Откройте приложение и найдите раздел «Подписки» или «Группы». Часто там кнопка «+».",
      "Вставьте ссылку из шага 4 и сохраните.",
      "Обновите подписку: в меню подписки выберите «Обновить».",
      "Выберите сервер или режим «Автоматически».",
      "Нажмите кнопку подключения и разрешите VPN, если телефон спросит. Разрешайте, только если сами начали подключение."
    ],
    iphone: [
      "Установите приложение из шага 3 из App Store.",
      "Откройте приложение и выберите «Добавить подписку» или «Добавить по ссылке».",
      "Вставьте ссылку из шага 4 и сохраните.",
      "Обновите подписку в настройках этой подписки.",
      "Выберите сервер или режим «Автоматически».",
      "Включите подключение и разрешите добавление VPN-конфигурации, если iPhone спросит. Только если сами начали подключение."
    ],
    windows: [
      "Установите приложение из шага 3 с официальной страницы.",
      "Откройте раздел «Профили» или «Подписки» и добавьте ссылку из шага 4.",
      "Обновите профиль или подписку.",
      "Выберите сервер или режим «Автоматически».",
      "Нажмите «Подключить» и подтвердите, если Windows спросит."
    ],
    other: [
      "Установите клиент для своей системы с официальной страницы.",
      "В клиенте найдите раздел для подписок или импорта по ссылке.",
      "Вставьте ссылку из шага 4 и сохраните.",
      "Обновите подписку.",
      "Выберите сервер или режим «Автоматически» и подключитесь.",
      "Если клиент спрашивает разрешение на VPN, разрешайте только после того, как сами начали подключение."
    ]
  };

  var GOAL_NOTES = {
    public: "Общий Wi‑Fi: VPN защищает содержимое вашего трафика от посторонних в этой сети. Он не делает вас невидимым для сайтов.",
    site: "Часть сайтов может быть недоступна. VPN не гарантирует доступ к любым сайтам. Соблюдайте правила сети и законы вашей страны.",
    learn: "Ничего не нужно делать сразу. Проходите шаги по порядку, на каждом есть объяснения. Можно остановиться и вернуться позже."
  };

  var LINKS = {
    main: { title: "Основная ссылка", help: "Все серверы из подписки. Начните с неё.", url: AV.RAW + "sub.txt" },
    wl: { title: "Белый список", help: "Только серверы из категории «Белый список». Попробуйте, если основная ссылка не подходит.", url: AV.RAW + "sub_wl.txt" }
  };

  function defaults() {
    return { step: 1, reached: 1, device: null, goal: null, link: "main", cl: {}, checks: {} };
  }
  function load() {
    var d = defaults();
    try {
      var s = JSON.parse(localStorage.getItem(KEY) || "null");
      if (s && typeof s === "object") {
        if (Number.isInteger(s.step) && s.step >= 1 && s.step <= TOTAL) d.step = s.step;
        if (Number.isInteger(s.reached) && s.reached >= 1 && s.reached <= TOTAL) d.reached = s.reached;
        if (DEVICE_NAMES[s.device]) d.device = s.device;
        if (GOAL_NOTES[s.goal]) d.goal = s.goal;
        if (LINKS[s.link]) d.link = s.link;
        if (s.cl && typeof s.cl === "object") d.cl = s.cl;
        if (s.checks && typeof s.checks === "object") d.checks = s.checks;
      }
    } catch (e) {}
    return d;
  }
  var st = load();
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {}
  }

  function clState() {
    var key = st.device || "other";
    var list = CHECKLISTS[key];
    if (!st.cl[key] || st.cl[key].length !== list.length) st.cl[key] = list.map(function () { return false; });
    return st.cl[key];
  }

  function canGoNext() {
    if (st.step === 1) return !!st.device;
    if (st.step === 2) return !!st.goal;
    return true;
  }

  function render() {
    // Шаги: показываем только текущий
    document.querySelectorAll("[data-step]").forEach(function (sec) {
      sec.hidden = Number(sec.getAttribute("data-step")) !== st.step;
    });

    // Точки навигации
    var dots = $("stepDots");
    dots.innerHTML = NAMES.map(function (name, i) {
      var n = i + 1;
      var cls = "dot" + (n === st.step ? " on" : "") + (n < st.step ? " done" : "");
      var dis = n > st.reached ? " disabled" : "";
      return "<button type=\"button\" class=\"" + cls + "\" data-goto=\"" + n + "\"" + dis +
        " aria-label=\"Шаг " + n + ": " + name + "\"" + (n === st.step ? " aria-current=\"step\"" : "") + ">" + n + "</button>";
    }).join("");

    $("wizBar").style.width = (st.step / TOTAL * 100) + "%";
    $("wizInfo").textContent = "Шаг " + st.step + " из " + TOTAL + ": " + NAMES[st.step - 1] + ".";
    $("wizNav").hidden = false;
    $("prevBtn").disabled = st.step === 1;
    $("nextBtn").textContent = st.step === TOTAL ? "Готово" : "Далее →";
    $("nextBtn").disabled = !canGoNext();

    // Шаг 1
    document.querySelectorAll("[data-device]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-device") === st.device));
    });
    // Шаг 2
    document.querySelectorAll("[data-goal]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-goal") === st.goal));
    });
    $("goalNote").textContent = st.goal ? GOAL_NOTES[st.goal] : "";

    // Шаг 3
    var apps = $("appList");
    if (!st.device) {
      apps.innerHTML = "<p class=\"empty\">Сначала выберите устройство на шаге 1.</p>";
    } else {
      apps.innerHTML = APPS[st.device].map(function (a) {
        var link = a.u
          ? "<a class=\"btn\" href=\"" + AV.esc(a.u) + "\" rel=\"noopener\">Официальная страница</a>"
          : "<span class=\"muted\">Ссылки здесь нет: найдите приложение в магазине по названию.</span>";
        return "<div class=\"card\" style=\"margin:12px 0\"><h3 style=\"font-size:1.2rem\">" + AV.esc(a.n) + "</h3>" +
          "<p>" + AV.esc(a.d) + "</p><div class=\"row\">" + link + "</div></div>";
      }).join("");
    }

    // Шаг 4
    document.querySelectorAll("[data-link]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-link") === st.link));
    });
    var L = LINKS[st.link];
    $("linkHelp").textContent = L.title + ": " + L.help;
    $("linkBox").value = L.url;
    if (!$("linkQr").hidden) AV.renderQR($("linkQr"), L.url);

    // Шаг 5
    var list = $("checklist");
    if (!st.device) {
      list.innerHTML = "<li><div class=\"sub\">Сначала выберите устройство на шаге 1.</div></li>";
    } else {
      var state = clState();
      list.innerHTML = CHECKLISTS[st.device].map(function (text, i) {
        return "<li class=\"" + (state[i] ? "done" : "") + "\"><input type=\"checkbox\" id=\"cl-" + i + "\" data-cl=\"" + i + "\"" +
          (state[i] ? " checked" : "") + "><div><label for=\"cl-" + i + "\" class=\"stxt\">" + AV.esc(text) + "</label></div></li>";
      }).join("");
    }

    // Шаг 6
    document.querySelectorAll("[data-check]").forEach(function (cb) {
      cb.checked = !!st.checks[cb.getAttribute("data-check")];
      cb.closest("li").classList.toggle("done", cb.checked);
    });
  }

  function go(n) {
    if (n < 1 || n > TOTAL || n > st.reached) return;
    st.step = n;
    save();
    render();
    var main = $("main");
    if (main && main.focus) main.focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function init() {
    if (!$("stepDots")) return;
    if (st.step > st.reached) st.step = st.reached;
    render();

    document.addEventListener("click", function (e) {
      var t = e.target;
      var b;
      if ((b = t.closest("[data-device]"))) { st.device = b.getAttribute("data-device"); st.reached = Math.max(st.reached, 1); }
      else if ((b = t.closest("[data-goal]"))) { st.goal = b.getAttribute("data-goal"); }
      else if ((b = t.closest("[data-link]"))) { st.link = b.getAttribute("data-link"); }
      else if ((b = t.closest("[data-goto]"))) { go(Number(b.getAttribute("data-goto"))); return; }
      else if (t.closest("#prevBtn")) { go(st.step - 1); return; }
      else if (t.closest("#nextBtn")) {
        if (st.step === TOTAL) {
          $("wizInfo").textContent = "Готово. Если подключение не работает, откройте раздел «Возможные ошибки» ниже.";
          return;
        }
        if (!canGoNext()) return;
        st.reached = Math.max(st.reached, st.step + 1);
        go(st.step + 1);
        return;
      }
      else if (t.closest("#copyLink")) { AV.copy($("linkBox").value); return; }
      else if (t.closest("#showQr")) {
        var box = $("linkQr");
        box.hidden = !box.hidden;
        if (!box.hidden) AV.renderQR(box, LINKS[st.link].url);
        return;
      }
      else if (t.closest("#saveBtn")) {
        save();
        AV.toast("Прогресс сохранён в этом браузере");
        return;
      }
      else if (t.closest("#resetBtn")) {
        if (window.confirm("Сбросить помощник и начать заново? Отметки в этом браузере будут удалены.")) {
          st = defaults();
          save();
          render();
          AV.toast("Помощник сброшен");
        }
        return;
      }
      else { return; }
      save();
      render();
    });

    document.addEventListener("change", function (e) {
      var t = e.target;
      if (t.hasAttribute("data-cl")) {
        var state = clState();
        state[Number(t.getAttribute("data-cl"))] = t.checked;
        save();
        render();
      } else if (t.hasAttribute("data-check")) {
        st.checks[t.getAttribute("data-check")] = t.checked;
        save();
        render();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();

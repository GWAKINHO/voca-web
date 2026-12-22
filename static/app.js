/* SmartVoca Offline UI Utilities (Theme, Accent, Sound FX, Web Speech TTS) */
(function () {
  "use strict";

  var KEYS = {
    theme: "sv_theme",
    accent: "sv_accent",
    sound: "sv_sound",
    autoTts: "sv_auto_tts",
    celloOn: "sv_cello_on",
    celloColor: "sv_cello_color",
    celloTarget: "sv_cello_target",
    celloMode: "sv_cello_mode"
  };

  function getStored(key, fallback) {
    try {
      var val = localStorage.getItem(key);
      return val === null ? fallback : val;
    } catch (e) {
      return fallback;
    }
  }

  function setStored(key, val) {
    try {
      localStorage.setItem(key, val);
    } catch (e) {
      /* ignore storage errors */
    }
  }

  function applyTheme(mode) {
    var root = document.documentElement;
    if (mode === "dark" || mode === "light") {
      root.dataset.theme = mode;
    } else {
      delete root.dataset.theme;
      mode = "system";
    }
    setStored(KEYS.theme, mode);
    updateQuickThemeBtn();
  }

  function applyAccent(color) {
    var root = document.documentElement;
    if (color && color !== "blue") {
      root.dataset.accent = color;
    } else {
      delete root.dataset.accent;
      color = "blue";
    }
    setStored(KEYS.accent, color);
  }

  function isDarkActive() {
    var t = document.documentElement.dataset.theme;
    if (t === "dark") return true;
    if (t === "light") return false;
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function updateQuickThemeBtn() {
    var btn = document.getElementById("quick-theme-btn");
    if (!btn) return;
    var dark = isDarkActive();
    btn.textContent = dark ? "☀" : "🌙";
    btn.title = dark ? "라이트 모드로 전환" : "다크 모드로 전환";
    btn.setAttribute("aria-label", btn.title);
  }

  function isSoundOn() {
    return getStored(KEYS.sound, "on") !== "off";
  }

  function setSound(on) {
    setStored(KEYS.sound, on ? "on" : "off");
  }

  function isAutoTtsOn() {
    return getStored(KEYS.autoTts, "off") === "on";
  }

  function setAutoTts(on) {
    setStored(KEYS.autoTts, on ? "on" : "off");
  }

  var audioCtx = null;
  function playSound(type) {
    if (!isSoundOn()) return;
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    try {
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      osc.connect(gain);
      gain.connect(audioCtx.destination);

      var now = audioCtx.currentTime;
      if (type === "ok") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(523.25, now);
        osc.frequency.setValueAtTime(659.25, now + 0.08);
        gain.gain.setValueAtTime(0.08, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
        osc.start(now);
        osc.stop(now + 0.22);
      } else if (type === "err") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(220, now);
        osc.frequency.setValueAtTime(175, now + 0.1);
        gain.gain.setValueAtTime(0.09, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
        osc.start(now);
        osc.stop(now + 0.24);
      } else {
        osc.type = "sine";
        osc.frequency.setValueAtTime(440, now);
        gain.gain.setValueAtTime(0.05, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);
        osc.start(now);
        osc.stop(now + 0.09);
      }
    } catch (e) {
      /* ignore Web Audio errors */
    }
  }

  function speak(text, lang) {
    if (!text || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = lang || "en-US";
      u.rate = lang && lang.indexOf("ko") === 0 ? 1.0 : 0.95;
      window.speechSynthesis.speak(u);
    } catch (e) {
      /* ignore TTS errors */
    }
  }

  function initCellophaneScope(scope) {
    var stage = scope.querySelector(".cello-stage");
    var sheet = scope.querySelector(".cello-sheet");
    var handle = scope.querySelector("[data-cello-handle]");
    var toggleBtn = scope.querySelector("[data-cello-toggle]");
    var colorBtns = scope.querySelectorAll("[data-cello-color]");
    var targetBtns = scope.querySelectorAll("[data-cello-target]");
    var modeBtns = scope.querySelectorAll("[data-cello-mode]");
    var sizeBtns = scope.querySelectorAll("[data-cello-height]");
    if (!stage) return;

    var state = {
      on: getStored(KEYS.celloOn, "off") === "on",
      color: getStored(KEYS.celloColor, "red"),
      target: getStored(KEYS.celloTarget, "ko"),
      mode: getStored(KEYS.celloMode, "mask"),
      sheetTop: 42,
      sheetHeight: 200
    };
    if (["red", "green", "blue", "dark"].indexOf(state.color) === -1) state.color = "red";
    if (["ko", "en"].indexOf(state.target) === -1) state.target = "ko";
    if (["mask", "sheet"].indexOf(state.mode) === -1) state.mode = "mask";

    function getTargetCells() {
      return scope.querySelectorAll(state.target === "en" ? ".cello-en" : ".cello-ko");
    }

    function clearCellStates() {
      scope.querySelectorAll(".cello-en, .cello-ko").forEach(function (el) {
        el.classList.remove("is-peek", "is-under-sheet");
      });
    }

    function syncSheetMask() {
      scope.querySelectorAll(".is-under-sheet").forEach(function (el) {
        el.classList.remove("is-under-sheet");
      });
      if (!state.on || state.mode !== "sheet" || !sheet || sheet.hidden) return;
      var sRect = sheet.getBoundingClientRect();
      getTargetCells().forEach(function (cell) {
        var r = cell.getBoundingClientRect();
        var cy = (r.top + r.bottom) / 2;
        if (cy >= sRect.top && cy <= sRect.bottom) {
          cell.classList.add("is-under-sheet");
        }
      });
    }

    function render() {
      scope.classList.toggle("cello-active", state.on);
      scope.classList.remove("cello-color-red", "cello-color-green", "cello-color-blue", "cello-color-dark");
      scope.classList.add("cello-color-" + state.color);
      scope.classList.remove("cello-target-ko", "cello-target-en");
      scope.classList.add("cello-target-" + state.target);
      scope.classList.remove("cello-mode-mask", "cello-mode-sheet");
      scope.classList.add("cello-mode-" + state.mode);

      if (toggleBtn) {
        var colorEmoji = { red: "🟥", green: "🟩", blue: "🟦", dark: "⬛" }[state.color] || "🟥";
        toggleBtn.textContent = state.on ? (colorEmoji + " 셀로판지 끄기") : (colorEmoji + " 셀로판지 켜기");
        toggleBtn.classList.toggle("is-active", state.on);
        toggleBtn.setAttribute("aria-pressed", state.on ? "true" : "false");
      }
      colorBtns.forEach(function (btn) {
        var active = btn.dataset.celloColor === state.color;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      targetBtns.forEach(function (btn) {
        var active = btn.dataset.celloTarget === state.target;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      modeBtns.forEach(function (btn) {
        var active = btn.dataset.celloMode === state.mode;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      sizeBtns.forEach(function (btn) {
        btn.classList.toggle("is-active", Number(btn.dataset.celloHeight) === state.sheetHeight);
      });

      if (sheet) {
        var showSheet = state.on && state.mode === "sheet";
        sheet.hidden = !showSheet;
        if (showSheet) {
          var maxTop = Math.max(0, stage.clientHeight - state.sheetHeight);
          if (state.sheetTop > maxTop) state.sheetTop = maxTop;
          sheet.style.top = state.sheetTop + "px";
          sheet.style.height = state.sheetHeight + "px";
        }
      }
      syncSheetMask();
    }

    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        state.on = !state.on;
        setStored(KEYS.celloOn, state.on ? "on" : "off");
        clearCellStates();
        render();
      });
    }
    colorBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.color = btn.dataset.celloColor || "red";
        setStored(KEYS.celloColor, state.color);
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    });
    targetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.target = btn.dataset.celloTarget || "ko";
        setStored(KEYS.celloTarget, state.target);
        clearCellStates();
        render();
      });
    });
    modeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.mode = btn.dataset.celloMode || "mask";
        setStored(KEYS.celloMode, state.mode);
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        clearCellStates();
        render();
      });
    });
    sizeBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.sheetHeight = Number(btn.dataset.celloHeight) || 200;
        render();
      });
    });

    stage.addEventListener("click", function (e) {
      if (!state.on || state.mode !== "mask") return;
      var cell = e.target.closest(".cello-ko, .cello-en");
      if (!cell) return;
      var isTarget = (state.target === "en" && cell.classList.contains("cello-en")) ||
        (state.target === "ko" && cell.classList.contains("cello-ko"));
      if (isTarget) cell.classList.toggle("is-peek");
    });

    if (handle && sheet) {
      var dragging = false;
      var startY = 0;
      var startTop = 0;
      handle.addEventListener("pointerdown", function (e) {
        if (e.target.closest("button")) return;
        dragging = true;
        startY = e.clientY;
        startTop = state.sheetTop;
        if (handle.setPointerCapture) handle.setPointerCapture(e.pointerId);
        e.preventDefault();
      });
      handle.addEventListener("pointermove", function (e) {
        if (!dragging) return;
        var maxTop = Math.max(0, stage.clientHeight - state.sheetHeight);
        var nextTop = Math.max(0, Math.min(maxTop, startTop + (e.clientY - startY)));
        state.sheetTop = nextTop;
        sheet.style.top = nextTop + "px";
        syncSheetMask();
      });
      function stopDrag() { dragging = false; }
      handle.addEventListener("pointerup", stopDrag);
      handle.addEventListener("pointercancel", stopDrag);
    }

    window.addEventListener("resize", syncSheetMask);
    var tableWrap = stage.querySelector(".table-wrap");
    if (tableWrap) tableWrap.addEventListener("scroll", syncSheetMask);

    scope._celloSync = render;
    render();
  }

  function initAllCellophanes() {
    document.querySelectorAll("[data-cellophane-scope]").forEach(initCellophaneScope);
  }

  window.SmartVocaUI = {
    getTheme: function () { return getStored(KEYS.theme, "system"); },
    getSystemTheme: function () {
      return (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) ? "dark" : "light";
    },
    setTheme: applyTheme,
    getAccent: function () { return getStored(KEYS.accent, "blue"); },
    setAccent: applyAccent,
    isSoundOn: isSoundOn,
    setSound: setSound,
    isAutoTtsOn: isAutoTtsOn,
    setAutoTts: setAutoTts,
    playSound: playSound,
    speak: speak,
    refreshCellophane: function () {
      document.querySelectorAll("[data-cellophane-scope]").forEach(function (s) {
        if (s._celloSync) s._celloSync();
      });
    }
  };

  document.addEventListener("DOMContentLoaded", function () {
    updateQuickThemeBtn();
    initAllCellophanes();
    var btn = document.getElementById("quick-theme-btn");
    if (btn) {
      btn.addEventListener("click", function () {
        applyTheme(isDarkActive() ? "light" : "dark");
      });
    }
    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      if (mq.addEventListener) {
        mq.addEventListener("change", updateQuickThemeBtn);
      }
    }
  });
})();

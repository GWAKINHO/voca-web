/* SmartVoca Offline UI Utilities (Theme, Accent, Sound FX, Web Speech TTS) */
(function () {
  "use strict";

  var KEYS = {
    theme: "sv_theme",
    accent: "sv_accent",
    sound: "sv_sound",
    soundVol: "sv_sound_vol",
    autoTts: "sv_auto_tts",
    celloOn: "sv_cello_on",
    celloColor: "sv_cello_color",
    celloTarget: "sv_cello_target",
    celloOpacity: "sv_cello_opacity"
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

  function getSoundVolume() {
    var v = parseInt(getStored(KEYS.soundVol, "80"), 10);
    return isNaN(v) ? 80 : Math.max(0, Math.min(100, v));
  }

  function setSoundVolume(v) {
    var n = Math.max(0, Math.min(100, parseInt(v, 10) || 0));
    setStored(KEYS.soundVol, String(n));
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

      var vol = getSoundVolume() / 100;
      if (vol <= 0) return;
      var now = audioCtx.currentTime;
      if (type === "ok") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(523.25, now);
        osc.frequency.setValueAtTime(659.25, now + 0.08);
        gain.gain.setValueAtTime(0.1 * vol, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
        osc.start(now);
        osc.stop(now + 0.22);
      } else if (type === "err") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(220, now);
        osc.frequency.setValueAtTime(175, now + 0.1);
        gain.gain.setValueAtTime(0.11 * vol, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
        osc.start(now);
        osc.stop(now + 0.24);
      } else {
        osc.type = "sine";
        osc.frequency.setValueAtTime(440, now);
        gain.gain.setValueAtTime(0.07 * vol, now);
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
    var dock = scope.querySelector(".cello-dock");
    var dockTab = scope.querySelector("[data-cello-dock-tab]");
    var opacityBtn = scope.querySelector("[data-cello-opacity-toggle]");
    var colorBtns = scope.querySelectorAll("[data-cello-color]");
    var targetToggleBtn = scope.querySelector("[data-cello-target-toggle]");
    var sizeBtns = scope.querySelectorAll("[data-cello-size]");
    if (!stage) return;

    var state = {
      on: getStored(KEYS.celloOn, "off") === "on",
      color: getStored(KEYS.celloColor, "red"),
      target: getStored(KEYS.celloTarget, "ko"),
      opacity: getStored(KEYS.celloOpacity, "deep"),
      dockOpen: getStored(KEYS.celloOn, "off") === "on",
      sheetTop: 44,
      dragOffset: 0,
      sheetSize: "s"
    };
    if (["red", "green", "blue"].indexOf(state.color) === -1) state.color = "red";
    if (["ko", "en"].indexOf(state.target) === -1) state.target = "ko";
    if (["deep", "light"].indexOf(state.opacity) === -1) state.opacity = "deep";

    function getTargetCells() {
      return scope.querySelectorAll(state.target === "en" ? ".cello-en" : ".cello-ko");
    }

    function getTableBodyTop() {
      var cells = getTargetCells();
      if (!cells.length) return 44;
      var stageRect = stage.getBoundingClientRect();
      var firstRect = cells[0].getBoundingClientRect();
      return Math.max(0, Math.round(firstRect.top - stageRect.top));
    }

    function getSheetMetrics() {
      var cells = getTargetCells();
      var minTop = getTableBodyTop();
      var h;
      if (state.sheetSize === "l" && cells.length) {
        var firstRect = cells[0].getBoundingClientRect();
        var endCell = cells[Math.min(16, cells.length) - 1];
        var endRect = endCell.getBoundingClientRect();
        h = Math.max(320, Math.round(endRect.bottom - firstRect.top));
      } else {
        h = state.sheetSize === "m" ? 540 : 320;
      }
      var maxTop = Math.max(minTop, stage.clientHeight - h);
      var ratio = 0;
      if (scrollEl && scrollEl.scrollHeight > scrollEl.clientHeight) {
        var sTop = scrollEl.scrollTop;
        var maxScroll = scrollEl.scrollHeight - scrollEl.clientHeight;
        var stageRect = stage.getBoundingClientRect();
        var viewTop = scrollEl.getBoundingClientRect().top;
        var startScroll = Math.max(0, sTop + (stageRect.top - viewTop));
        if (maxScroll > startScroll) {
          ratio = Math.max(0, Math.min(1, (sTop - startScroll) / (maxScroll - startScroll)));
        } else if (maxScroll > 0) {
          ratio = Math.max(0, Math.min(1, sTop / maxScroll));
        }
      } else {
        var winMax = (document.documentElement.scrollHeight || 0) - (window.innerHeight || 0);
        if (winMax > 0) ratio = Math.max(0, Math.min(1, (window.scrollY || 0) / winMax));
      }
      var baseTop = Math.round(minTop + ratio * (maxTop - minTop));
      var clampedTop = Math.max(minTop, Math.min(maxTop, baseTop + state.dragOffset));
      return { top: clampedTop, height: h, baseTop: baseTop };
    }

    function alignSheetToColumn() {
      if (!sheet || !state.on) return;
      var cells = getTargetCells();
      var ref = cells.length ? cells[0] : scope.querySelector(state.target === "en" ? ".cello-th-en" : ".cello-th-ko");
      if (!ref) return;
      var stageRect = stage.getBoundingClientRect();
      var refRect = ref.getBoundingClientRect();
      if (!stageRect.width || !refRect.width) return;
      var left = Math.max(0, refRect.left - stageRect.left - 4);
      var width = Math.min(stageRect.width - left, refRect.width + 8);
      sheet.style.left = left + "px";
      sheet.style.width = Math.max(90, width) + "px";
    }

    var scrollEl = scope.closest(".main-scroll") || document.querySelector(".main-scroll");

    function syncDockToScroll() {
      if (!dock) return;
      var dockH = dock.offsetHeight || 150;
      var nextTop, sbWidth = 0;
      var bottomPad = (window.innerWidth && window.innerWidth <= 640) ? 74 : 4;
      if (scrollEl && scrollEl.scrollHeight > scrollEl.clientHeight) {
        var rect = scrollEl.getBoundingClientRect();
        var maxScroll = scrollEl.scrollHeight - scrollEl.clientHeight;
        var ratio = maxScroll > 0 ? Math.max(0, Math.min(1, scrollEl.scrollTop / maxScroll)) : 0;
        var thumbH = Math.max(36, (scrollEl.clientHeight / scrollEl.scrollHeight) * rect.height);
        var thumbCenter = rect.top + ratio * (rect.height - thumbH) + (thumbH / 2);
        var minTop = rect.top + 4;
        var maxTop = Math.max(minTop, rect.bottom - dockH - bottomPad);
        nextTop = Math.round(Math.max(minTop, Math.min(maxTop, thumbCenter - (dockH / 2))));
        sbWidth = Math.max(0, scrollEl.offsetWidth - scrollEl.clientWidth);
      } else {
        var winH = window.innerHeight || 800;
        var docH = document.documentElement.scrollHeight || winH;
        var winMaxScroll = docH - winH;
        var minT = 84;
        var maxT = Math.max(minT, winH - dockH - Math.max(12, bottomPad));
        if (winMaxScroll <= 0) {
          nextTop = Math.round((minT + maxT) / 2);
        } else {
          var wRatio = Math.max(0, Math.min(1, (window.scrollY || 0) / winMaxScroll));
          var wThumbH = Math.max(36, (winH / docH) * winH);
          var wThumbCenter = wRatio * (winH - wThumbH) + (wThumbH / 2);
          nextTop = Math.round(Math.max(minT, Math.min(maxT, wThumbCenter - (dockH / 2))));
        }
      }
      dock.style.top = nextTop + "px";
      dock.style.right = sbWidth + "px";
    }

    function syncSheetMask() {
      var active = state.on && sheet && sheet.classList.contains("is-visible");
      if (!active) {
        scope.querySelectorAll(".is-under-sheet").forEach(function (el) {
          el.classList.remove("is-under-sheet");
        });
        return;
      }
      var otherSel = state.target === "en" ? ".cello-ko.is-under-sheet" : ".cello-en.is-under-sheet";
      scope.querySelectorAll(otherSel).forEach(function (el) {
        el.classList.remove("is-under-sheet");
      });
      var sRect = sheet.getBoundingClientRect();
      var topEdge = sRect.top + 4;
      var botEdge = sRect.bottom - 4;
      getTargetCells().forEach(function (cell) {
        var r = cell.getBoundingClientRect();
        var cy = (r.top + r.bottom) / 2;
        var covered = (cy >= topEdge && cy <= botEdge);
        cell.classList.toggle("is-under-sheet", covered);
      });
    }

    function render() {
      scope.classList.toggle("cello-active", state.on);
      scope.classList.remove("cello-color-red", "cello-color-green", "cello-color-blue");
      scope.classList.add("cello-color-" + state.color);
      scope.classList.remove("cello-target-ko", "cello-target-en");
      scope.classList.add("cello-target-" + state.target);
      scope.classList.toggle("cello-opacity-light", state.opacity === "light");

      if (dock) {
        dock.classList.toggle("is-open", state.on && state.dockOpen);
        dock.classList.toggle("is-on", state.on);
      }
      if (dockTab) {
        dockTab.setAttribute("aria-expanded", (state.on && state.dockOpen) ? "true" : "false");
        var tabState = dockTab.querySelector(".cello-tab-state");
        if (tabState) tabState.textContent = state.on ? "OFF" : "ON";
      }
      if (opacityBtn) {
        opacityBtn.textContent = state.opacity === "light" ? "SOFT" : "DEEP";
        opacityBtn.classList.toggle("is-active", state.opacity === "deep");
        opacityBtn.setAttribute("aria-pressed", state.opacity === "deep" ? "true" : "false");
      }
      colorBtns.forEach(function (btn) {
        var active = btn.dataset.celloColor === state.color;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      if (targetToggleBtn) {
        targetToggleBtn.textContent = state.target === "en" ? "WORD" : "MEAN";
        targetToggleBtn.setAttribute("aria-label", state.target === "en" ? "WORD 가리기" : "MEAN 가리기");
      }
      sizeBtns.forEach(function (btn) {
        btn.classList.toggle("is-active", btn.dataset.celloSize === state.sheetSize);
      });

      if (sheet) {
        var hasCells = getTargetCells().length > 0;
        var showSheet = state.on && hasCells;
        sheet.classList.toggle("is-visible", showSheet);
        sheet.setAttribute("aria-hidden", showSheet ? "false" : "true");
        if (showSheet) {
          var metrics = getSheetMetrics();
          state.sheetTop = metrics.top;
          sheet.style.top = metrics.top + "px";
          sheet.style.height = metrics.height + "px";
          alignSheetToColumn();
        }
      }
      syncSheetMask();
      syncDockToScroll();
    }

    if (dockTab) {
      dockTab.addEventListener("click", function () {
        if (state.on) {
          state.on = false;
          state.dockOpen = false;
          setStored(KEYS.celloOn, "off");
        } else {
          state.on = true;
          state.dockOpen = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    }
    if (opacityBtn) {
      opacityBtn.addEventListener("click", function () {
        state.opacity = state.opacity === "deep" ? "light" : "deep";
        setStored(KEYS.celloOpacity, state.opacity);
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
    if (targetToggleBtn) {
      targetToggleBtn.addEventListener("click", function () {
        state.target = state.target === "ko" ? "en" : "ko";
        setStored(KEYS.celloTarget, state.target);
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    }
    sizeBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.sheetSize = btn.dataset.celloSize || "s";
        state.dragOffset = 0;
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    });

    if (sheet) {
      var dragging = false;
      var startY = 0;
      var startTop = 0;
      sheet.addEventListener("pointerdown", function (e) {
        if (e.target.closest("button")) return;
        dragging = true;
        sheet.classList.add("is-dragging");
        startY = e.clientY;
        startTop = state.sheetTop;
        if (sheet.setPointerCapture) sheet.setPointerCapture(e.pointerId);
        e.preventDefault();
      });
      sheet.addEventListener("pointermove", function (e) {
        if (!dragging) return;
        var metrics = getSheetMetrics();
        var minTop = getTableBodyTop();
        var maxTop = Math.max(minTop, stage.clientHeight - metrics.height);
        var nextTop = Math.max(minTop, Math.min(maxTop, startTop + (e.clientY - startY)));
        state.sheetTop = nextTop;
        state.dragOffset = nextTop - metrics.baseTop;
        sheet.style.top = nextTop + "px";
        syncSheetMask();
      });
      function stopDrag() {
        dragging = false;
        sheet.classList.remove("is-dragging");
      }
      sheet.addEventListener("pointerup", stopDrag);
      sheet.addEventListener("pointercancel", stopDrag);
    }

    function syncSheetToScroll() {
      if (!state.on || !sheet || !sheet.classList.contains("is-visible")) return;
      var metrics = getSheetMetrics();
      state.sheetTop = metrics.top;
      sheet.style.top = metrics.top + "px";
      sheet.style.height = metrics.height + "px";
      syncSheetMask();
    }

    function onLayoutChange() {
      alignSheetToColumn();
      syncSheetToScroll();
      syncDockToScroll();
    }
    function onAnyScroll() {
      syncSheetToScroll();
      syncDockToScroll();
    }
    if (scrollEl) scrollEl.addEventListener("scroll", onAnyScroll, { passive: true });
    window.addEventListener("scroll", onAnyScroll, { passive: true });
    window.addEventListener("resize", onLayoutChange);
    var tableWrap = stage.querySelector(".table-wrap");
    if (tableWrap) tableWrap.addEventListener("scroll", onLayoutChange);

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
    getSoundVolume: getSoundVolume,
    setSoundVolume: setSoundVolume,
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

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
    celloOpacity: "sv_cello_opacity",
    celloSize: "sv_cello_size",
    celloRows: "sv_cello_rows"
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

  function syncTopNavIndicator(immediate) {
    var nav = document.querySelector(".top-nav");
    if (!nav) return;
    var indicator = nav.querySelector(".top-nav-indicator");
    var active = nav.querySelector("a.active");
    if (!indicator || !active) return;
    var w = active.offsetWidth;
    var h = active.offsetHeight;
    if (!w || !h) return;
    var x = active.offsetLeft;
    var y = active.offsetTop;
    if (immediate) {
      indicator.style.transition = "none";
      indicator.style.width = w + "px";
      indicator.style.height = h + "px";
      indicator.style.transform = "translate3d(" + x + "px, " + y + "px, 0)";
      nav.classList.add("has-indicator");
      void indicator.offsetWidth;
      indicator.style.transition = "";
    } else {
      nav.classList.add("has-indicator");
      indicator.style.width = w + "px";
      indicator.style.height = h + "px";
      indicator.style.transform = "translate3d(" + x + "px, " + y + "px, 0)";
    }
  }

  function initTopNavIndicator() {
    syncTopNavIndicator(true);
    window.addEventListener("resize", function () {
      syncTopNavIndicator(true);
    });
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        syncTopNavIndicator(true);
      });
    }
  }

  function initCollapsibleSections() {
    var sections = document.querySelectorAll("[data-collapsible-section]");
    if (!sections.length) return;
    var scrollEl = document.querySelector(".main-scroll");

    function getCollapsedHeight() {
      var vh = window.innerHeight || 820;
      if (window.innerWidth && window.innerWidth <= 640) {
        return Math.max(440, Math.round(vh * 0.72));
      }
      return Math.max(480, vh - 165);
    }

    function syncAll() {
      var limitH = getCollapsedHeight();
      sections.forEach(function (sec) {
        var body = sec.querySelector(".collapsible-body");
        if (!body) return;
        if (sec.classList.contains("is-expanded")) {
          body.style.maxHeight = "none";
          sec.classList.add("is-overflow-visible");
          sec.classList.remove("no-overflow");
          return;
        }
        sec.classList.remove("is-overflow-visible");
        body.style.maxHeight = limitH + "px";
        var overflows = body.scrollHeight > limitH + 14;
        sec.classList.toggle("no-overflow", !overflows);
      });
    }

    sections.forEach(function (sec) {
      var body = sec.querySelector(".collapsible-body");
      var btn = sec.querySelector("[data-expand-toggle]");
      if (!body || !btn) return;
      var expandLabel = btn.getAttribute("aria-label") || "전체 보기";

      function expandSec() {
        if (sec.classList.contains("is-expanded")) return;
        body.style.transition = "none";
        body.style.maxHeight = body.getBoundingClientRect().height + "px";
        void body.offsetHeight;
        body.style.transition = "";
        window.requestAnimationFrame(function () {
          sec.classList.add("is-expanded");
          body.style.maxHeight = body.scrollHeight + "px";
        });
        btn.setAttribute("aria-expanded", "true");
        btn.setAttribute("aria-label", "접기");
        btn.title = "접기";
        var finishExpand = function () {
          if (sec.classList.contains("is-expanded")) {
            body.style.maxHeight = "none";
            sec.classList.add("is-overflow-visible");
          }
          if (window.SmartVocaUI && window.SmartVocaUI.refreshCellophane) {
            window.SmartVocaUI.refreshCellophane();
          }
        };
        var onOpenEnd = function (e) {
          if (e.propertyName !== "max-height") return;
          body.removeEventListener("transitionend", onOpenEnd);
          finishExpand();
        };
        body.addEventListener("transitionend", onOpenEnd);
        setTimeout(finishExpand, 520);
      }

      function collapseSec() {
        if (!sec.classList.contains("is-expanded")) return;
        var limitH = getCollapsedHeight();
        var currentH = body.scrollHeight;
        sec.classList.remove("is-overflow-visible");
        body.style.transition = "none";
        body.style.maxHeight = currentH + "px";
        void body.offsetHeight;
        body.style.transition = "";
        btn.setAttribute("aria-expanded", "false");
        btn.setAttribute("aria-label", expandLabel);
        btn.title = expandLabel;
        window.requestAnimationFrame(function () {
          window.requestAnimationFrame(function () {
            sec.classList.remove("is-expanded");
            body.style.maxHeight = limitH + "px";
          });
        });
        if (scrollEl) {
          var cRect = scrollEl.getBoundingClientRect();
          var sRect = sec.getBoundingClientRect();
          if (sRect.top < cRect.top - 10) {
            var nextTop = Math.max(0, scrollEl.scrollTop + (sRect.top - cRect.top) - 14);
            scrollEl.scrollTo({ top: nextTop, behavior: "smooth" });
          }
        }
        setTimeout(function () {
          if (window.SmartVocaUI && window.SmartVocaUI.refreshCellophane) {
            window.SmartVocaUI.refreshCellophane();
          }
        }, 480);
      }

      sec._expandCollapsible = expandSec;
      btn.addEventListener("click", function () {
        if (!sec.classList.contains("is-expanded")) {
          expandSec();
        } else {
          collapseSec();
        }
      });
    });

    syncAll();
    window.addEventListener("resize", syncAll);
  }

  function initHomeScrollSpy() {
    var root = document.querySelector("[data-home-scrollspy]");
    if (!root) return;
    var sections = Array.prototype.slice.call(root.querySelectorAll("[data-nav-section]"));
    if (!sections.length) return;

    var scrollEl = document.querySelector(".main-scroll");
    var navLinks = Array.prototype.slice.call(document.querySelectorAll("[data-nav-target]"));
    var sectionMap = {};
    sections.forEach(function (sec) {
      sectionMap[sec.dataset.navSection] = sec;
    });

    var currentActive = "";
    var lockUntil = 0;
    var rafId = null;

    function setActiveTab(targetKey, immediate) {
      if (!targetKey || targetKey === currentActive) return;
      currentActive = targetKey;
      navLinks.forEach(function (link) {
        var on = link.dataset.navTarget === targetKey;
        link.classList.toggle("active", on);
        if (on && link.closest(".top-nav") && link.scrollIntoView) {
          try {
            link.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
          } catch (e) {}
        }
      });
      syncTopNavIndicator(!!immediate);
    }

    function scrollToSection(targetKey) {
      var target = sectionMap[targetKey];
      if (!target) return;
      lockUntil = Date.now() + 700;
      setActiveTab(targetKey, false);
      if (scrollEl) {
        var cRect = scrollEl.getBoundingClientRect();
        var tRect = target.getBoundingClientRect();
        var nextTop = Math.max(0, scrollEl.scrollTop + (tRect.top - cRect.top) - 14);
        scrollEl.scrollTo({ top: nextTop, behavior: "smooth" });
      } else {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      if (window.history && window.history.replaceState) {
        window.history.replaceState(null, "", "#sec-" + targetKey);
      }
    }

    function updateFromScroll(immediate) {
      rafId = null;
      if (!immediate && Date.now() < lockUntil) return;
      if (scrollEl) {
        var maxScroll = scrollEl.scrollHeight - scrollEl.clientHeight;
        if (maxScroll > 20 && scrollEl.scrollTop >= maxScroll - 24) {
          setActiveTab(sections[sections.length - 1].dataset.navSection, immediate);
          return;
        }
        var cTop = scrollEl.getBoundingClientRect().top;
        var anchorY = cTop + Math.min(180, scrollEl.clientHeight * 0.28);
        var activeKey = sections[0].dataset.navSection;
        for (var i = 0; i < sections.length; i++) {
          if (sections[i].getBoundingClientRect().top <= anchorY) {
            activeKey = sections[i].dataset.navSection;
          } else {
            break;
          }
        }
        setActiveTab(activeKey, immediate);
      } else {
        var activeWinKey = sections[0].dataset.navSection;
        for (var j = 0; j < sections.length; j++) {
          if (sections[j].getBoundingClientRect().top <= 160) {
            activeWinKey = sections[j].dataset.navSection;
          } else {
            break;
          }
        }
        setActiveTab(activeWinKey, immediate);
      }
    }

    function onScroll() {
      if (rafId !== null) return;
      rafId = window.requestAnimationFrame(function () {
        updateFromScroll(false);
      });
    }

    navLinks.forEach(function (link) {
      var key = link.dataset.navTarget;
      if (!sectionMap[key]) return;
      link.addEventListener("click", function (e) {
        e.preventDefault();
        scrollToSection(key);
      });
    });

    root.querySelectorAll('a[href^="#sec-"]').forEach(function (a) {
      a.addEventListener("click", function (e) {
        var key = (a.getAttribute("href") || "").replace(/^#sec-/, "");
        if (!sectionMap[key]) return;
        e.preventDefault();
        scrollToSection(key);
      });
    });

    if (scrollEl) scrollEl.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);

    var hashKey = (window.location.hash || "").replace(/^#sec-/, "");
    if (hashKey && sectionMap[hashKey]) {
      setTimeout(function () { scrollToSection(hashKey); }, 30);
    } else {
      updateFromScroll(true);
    }
  }

  function initCellophaneScope(scope) {
    var stage = scope.querySelector(".cello-stage");
    var sheet = scope.querySelector(".cello-sheet");
    var toggleBtn = scope.querySelector("[data-cello-dock-tab]");
    var dotEl = scope.querySelector("[data-cello-dot]");
    var rowBadge = scope.querySelector("[data-cello-row-badge]");
    var stepBtns = scope.querySelectorAll("[data-cello-step]");
    var radialAnchor = scope.querySelector("[data-cello-radial-anchor]");
    var radialToggle = scope.querySelector("[data-cello-radial-toggle]");
    var opacityBtn = scope.querySelector("[data-cello-opacity-toggle]");
    var opacityIco = scope.querySelector("[data-cello-opacity-ico]");
    var opacityLbl = scope.querySelector("[data-cello-opacity-lbl]");
    var targetBtn = scope.querySelector("[data-cello-target-toggle]");
    var targetLbl = scope.querySelector("[data-cello-target-lbl]");
    var peekBtn = scope.querySelector("[data-cello-peek-toggle]");
    var colorBtns = scope.querySelectorAll("[data-cello-color]");
    var sizeBtns = scope.querySelectorAll("[data-cello-size]");
    if (!stage) return;

    var scrollEl = scope.closest(".main-scroll") || document.querySelector(".main-scroll");
    var savedSize = getStored(KEYS.celloSize, "s");
    if (["s", "m", "l", "custom"].indexOf(savedSize) === -1) savedSize = "s";
    var savedRows = parseInt(getStored(KEYS.celloRows, "0"), 10) || 0;

    var state = {
      on: getStored(KEYS.celloOn, "off") === "on",
      color: getStored(KEYS.celloColor, "red"),
      target: getStored(KEYS.celloTarget, "ko"),
      opacity: getStored(KEYS.celloOpacity, "deep"),
      sheetSize: savedSize,
      rowCount: savedRows,
      radialOpen: false,
      peek: false,
      sheetTop: 44,
      dragOffset: 0
    };
    if (["red", "green", "blue"].indexOf(state.color) === -1) state.color = "red";
    if (["ko", "en"].indexOf(state.target) === -1) state.target = "ko";
    if (["deep", "light"].indexOf(state.opacity) === -1) state.opacity = "deep";

    function getTargetCells() {
      return scope.querySelectorAll(state.target === "en" ? ".cello-en" : ".cello-ko");
    }

    function getEffectiveRowCount(totalRows) {
      if (totalRows <= 0) return 0;
      if (state.sheetSize === "s") return Math.min(4, totalRows);
      if (state.sheetSize === "m") return Math.min(9, totalRows);
      if (state.sheetSize === "l") return Math.min(16, totalRows);
      return Math.max(1, Math.min(totalRows, state.rowCount || 4));
    }

    function getTableBodyBounds() {
      var cells = getTargetCells();
      if (!cells.length) return { top: 44, bottom: 200 };
      var stageRect = stage.getBoundingClientRect();
      var firstRect = cells[0].getBoundingClientRect();
      var lastRect = cells[cells.length - 1].getBoundingClientRect();
      return {
        top: Math.max(0, Math.round(firstRect.top - stageRect.top)),
        bottom: Math.max(44, Math.round(lastRect.bottom - stageRect.top))
      };
    }

    function getSheetMetrics() {
      var cells = getTargetCells();
      var bounds = getTableBodyBounds();
      var minTop = bounds.top;
      var cnt = getEffectiveRowCount(cells.length);
      var h = 220;
      if (cells.length && cnt > 0) {
        var firstRect = cells[0].getBoundingClientRect();
        var endRect = cells[cnt - 1].getBoundingClientRect();
        h = Math.max(40, Math.round(endRect.bottom - firstRect.top));
      }
      var maxTop = Math.max(minTop, bounds.bottom - h);
      var stageRect = stage.getBoundingClientRect();
      var viewTop = scrollEl ? scrollEl.getBoundingClientRect().top : 0;
      var topPad = 68;
      var baseTop = minTop;
      if (stageRect.top < viewTop + topPad) {
        baseTop = Math.max(minTop, Math.min(maxTop, Math.round((viewTop + topPad) - stageRect.top)));
      }
      var clampedTop = Math.max(minTop, Math.min(maxTop, baseTop + state.dragOffset));
      return {
        top: clampedTop,
        height: h,
        baseTop: baseTop,
        minTop: minTop,
        maxTop: maxTop,
        rowCount: cnt,
        totalRows: cells.length
      };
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
      var finalW = Math.max(90, width);
      sheet.style.left = left + "px";
      sheet.style.width = finalW + "px";
      if (radialAnchor) {
        var rightSpace = stageRect.width - (left + finalW);
        radialAnchor.classList.toggle("open-left", rightSpace < 210);
      }
    }

    function syncSheetMask() {
      var active = state.on && !state.peek && sheet && sheet.classList.contains("is-visible");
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
      scope.classList.toggle("cello-peek", state.on && state.peek);
      scope.classList.remove("cello-color-red", "cello-color-green", "cello-color-blue");
      scope.classList.add("cello-color-" + state.color);
      scope.classList.remove("cello-target-ko", "cello-target-en");
      scope.classList.add("cello-target-" + state.target);
      scope.classList.toggle("cello-opacity-light", state.opacity === "light");

      if (dotEl) {
        dotEl.classList.remove("is-red", "is-green", "is-blue");
        dotEl.classList.add("is-" + state.color);
      }
      if (toggleBtn) {
        toggleBtn.classList.toggle("is-on", state.on);
        toggleBtn.setAttribute("aria-expanded", state.on ? "true" : "false");
        var tabState = toggleBtn.querySelector(".cello-tab-state");
        if (tabState) tabState.textContent = state.on ? "접기" : "열기";
      }
      if (radialAnchor) {
        radialAnchor.classList.toggle("is-open", state.on && state.radialOpen);
      }
      if (radialToggle) {
        var menuOpen = state.on && state.radialOpen;
        radialToggle.setAttribute("aria-expanded", menuOpen ? "true" : "false");
        radialToggle.textContent = menuOpen ? "✕" : "🎛️";
      }
      if (opacityBtn) {
        var isLight = state.opacity === "light";
        if (opacityIco) opacityIco.textContent = isLight ? "🌫️" : "🕶️";
        if (opacityLbl) opacityLbl.textContent = isLight ? "연하게" : "진하게";
        opacityBtn.classList.toggle("is-active", !isLight);
        opacityBtn.setAttribute("aria-pressed", !isLight ? "true" : "false");
        opacityBtn.setAttribute("aria-label", isLight ? "연하게" : "진하게");
      }
      if (targetBtn) {
        var isEn = state.target === "en";
        if (targetLbl) targetLbl.textContent = isEn ? "단어" : "뜻";
        targetBtn.classList.toggle("is-active", isEn);
        targetBtn.setAttribute("aria-label", isEn ? "단어 가리기" : "뜻 가리기");
      }
      if (peekBtn) {
        peekBtn.classList.toggle("is-active", state.peek);
        peekBtn.setAttribute("aria-pressed", state.peek ? "true" : "false");
      }
      colorBtns.forEach(function (btn) {
        var active = btn.dataset.celloColor === state.color;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      sizeBtns.forEach(function (btn) {
        btn.classList.toggle("is-active", btn.dataset.celloSize === state.sheetSize);
      });

      if (sheet) {
        var cells = getTargetCells();
        var showSheet = state.on && cells.length > 0;
        sheet.classList.toggle("is-visible", showSheet);
        sheet.setAttribute("aria-hidden", showSheet ? "false" : "true");
        if (showSheet) {
          var metrics = getSheetMetrics();
          state.sheetTop = metrics.top;
          sheet.style.top = metrics.top + "px";
          sheet.style.height = metrics.height + "px";
          alignSheetToColumn();
          if (rowBadge) {
            rowBadge.textContent = metrics.rowCount + "행";
          }
          stepBtns.forEach(function (btn) {
            if (btn.dataset.celloStep === "shrink") {
              btn.disabled = metrics.rowCount <= 1;
            } else if (btn.dataset.celloStep === "grow") {
              btn.disabled = metrics.rowCount >= metrics.totalRows;
            }
          });
        }
      }
      syncSheetMask();
    }

    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        state.on = !state.on;
        state.peek = false;
        state.radialOpen = false;
        state.dragOffset = 0;
        setStored(KEYS.celloOn, state.on ? "on" : "off");
        if (state.on) {
          var colSec = scope.closest("[data-collapsible-section]");
          if (colSec && !colSec.classList.contains("is-expanded") && colSec._expandCollapsible) {
            colSec._expandCollapsible();
          }
        }
        render();
      });
    }

    stepBtns.forEach(function (btn) {
      btn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var total = getTargetCells().length;
        if (!total) return;
        var cur = getEffectiveRowCount(total);
        var next = btn.dataset.celloStep === "grow"
          ? Math.min(total, cur + 1)
          : Math.max(1, cur - 1);
        state.sheetSize = "custom";
        state.rowCount = next;
        setStored(KEYS.celloSize, "custom");
        setStored(KEYS.celloRows, String(next));
        render();
      });
    });

    if (radialToggle) {
      radialToggle.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      radialToggle.addEventListener("click", function (e) {
        e.stopPropagation();
        state.radialOpen = !state.radialOpen;
        render();
      });
    }

    document.addEventListener("click", function (e) {
      if (!state.radialOpen || !radialAnchor) return;
      if (!radialAnchor.contains(e.target)) {
        state.radialOpen = false;
        render();
      }
    });

    if (opacityBtn) {
      opacityBtn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      opacityBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.opacity = state.opacity === "deep" ? "light" : "deep";
        state.peek = false;
        setStored(KEYS.celloOpacity, state.opacity);
        render();
      });
    }
    colorBtns.forEach(function (btn) {
      btn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.color = btn.dataset.celloColor || "red";
        state.peek = false;
        setStored(KEYS.celloColor, state.color);
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    });
    if (targetBtn) {
      targetBtn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      targetBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.target = state.target === "ko" ? "en" : "ko";
        setStored(KEYS.celloTarget, state.target);
        if (!state.on) {
          state.on = true;
          setStored(KEYS.celloOn, "on");
        }
        render();
      });
    }
    if (peekBtn) {
      peekBtn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      peekBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.peek = !state.peek;
        render();
      });
    }
    sizeBtns.forEach(function (btn) {
      btn.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        state.sheetSize = btn.dataset.celloSize || "s";
        state.dragOffset = 0;
        setStored(KEYS.celloSize, state.sheetSize);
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
        if (e.target.closest("button, [data-cello-radial-anchor]")) return;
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
        var nextTop = Math.max(metrics.minTop, Math.min(metrics.maxTop, startTop + (e.clientY - startY)));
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
    }

    if (scrollEl) scrollEl.addEventListener("scroll", syncSheetToScroll, { passive: true });
    window.addEventListener("scroll", syncSheetToScroll, { passive: true });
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
    initTopNavIndicator();
    initCollapsibleSections();
    initHomeScrollSpy();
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

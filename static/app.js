/* SmartVoca Offline UI Utilities (Theme, Accent, Sound FX, Web Speech TTS) */
(function () {
  "use strict";

  var KEYS = {
    theme: "sv_theme",
    accent: "sv_accent",
    sound: "sv_sound",
    soundVol: "sv_sound_vol",
    autoTts: "sv_auto_tts"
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
          sec.classList.remove("no-overflow");
          return;
        }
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

      btn.addEventListener("click", function () {
        var isExpanded = sec.classList.contains("is-expanded");
        var limitH = getCollapsedHeight();

        if (!isExpanded) {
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
          var onOpenEnd = function (e) {
            if (e.propertyName !== "max-height") return;
            if (sec.classList.contains("is-expanded")) {
              body.style.maxHeight = "none";
            }
            body.removeEventListener("transitionend", onOpenEnd);
          };
          body.addEventListener("transitionend", onOpenEnd);
        } else {
          var currentH = body.scrollHeight;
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
    refreshCellophane: function () {}
  };

  document.addEventListener("DOMContentLoaded", function () {
    updateQuickThemeBtn();
    initTopNavIndicator();
    initCollapsibleSections();
    initHomeScrollSpy();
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

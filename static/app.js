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

    function setActiveTab(targetKey) {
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
    }

    function scrollToSection(targetKey) {
      var target = sectionMap[targetKey];
      if (!target) return;
      lockUntil = Date.now() + 700;
      setActiveTab(targetKey);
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

    function updateFromScroll() {
      rafId = null;
      if (Date.now() < lockUntil) return;
      if (scrollEl) {
        var maxScroll = scrollEl.scrollHeight - scrollEl.clientHeight;
        if (maxScroll > 20 && scrollEl.scrollTop >= maxScroll - 24) {
          setActiveTab(sections[sections.length - 1].dataset.navSection);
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
        setActiveTab(activeKey);
      } else {
        var activeWinKey = sections[0].dataset.navSection;
        for (var j = 0; j < sections.length; j++) {
          if (sections[j].getBoundingClientRect().top <= 160) {
            activeWinKey = sections[j].dataset.navSection;
          } else {
            break;
          }
        }
        setActiveTab(activeWinKey);
      }
    }

    function onScroll() {
      if (rafId !== null) return;
      rafId = window.requestAnimationFrame(updateFromScroll);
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
      updateFromScroll();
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

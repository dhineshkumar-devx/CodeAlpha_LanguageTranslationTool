(() => {
  const HISTORY_KEY = "codealpha_translation_history_v1";
  const THEME_KEY = "codealpha_theme_v1";

  const sourceLangSelect = document.getElementById("sourceLang");
  const targetLangSelect = document.getElementById("targetLang");
  const providerSelect = document.getElementById("providerSelect");
  const swapBtn = document.getElementById("swapBtn");
  const sourceText = document.getElementById("sourceText");
  const translatedTextEl = document.getElementById("translatedText");
  const charCount = document.getElementById("charCount");
  const translateBtn = document.getElementById("translateBtn");
  const clearBtn = document.getElementById("clearBtn");
  const copyBtn = document.getElementById("copyBtn");
  const copyBtnLabel = document.getElementById("copyBtnLabel");
  const speakSourceBtn = document.getElementById("speakSourceBtn");
  const speakTargetBtn = document.getElementById("speakTargetBtn");
  const liveTranslateToggle = document.getElementById("liveTranslateToggle");
  const loadingOverlay = document.getElementById("loadingOverlay");
  const errorBanner = document.getElementById("errorBanner");
  const metaBadge = document.getElementById("metaBadge");
  const providerUsed = document.getElementById("providerUsed");
  const historyList = document.getElementById("historyList");
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");
  const themeToggle = document.getElementById("themeToggle");
  const themeIconSun = document.getElementById("themeIconSun");
  const themeIconMoon = document.getElementById("themeIconMoon");

  let languages = [];
  let lastTranslation = "";
  let lastDetectedSource = "en";
  let debounceTimer = null;
  let activeTranslateController = null;
  let activeAudio = null;
  let activeAudioUrl = null;
  let activeSpeakBtn = null;

  function initTheme() {
    const saved = localStorage.getItem(THEME_KEY) || "dark";
    applyTheme(saved);
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    const isDark = theme === "dark";
    themeIconSun.hidden = !isDark;
    themeIconMoon.hidden = isDark;
  }

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    applyTheme(current === "dark" ? "light" : "dark");
  });

  async function loadLanguages() {
    try {
      const res = await fetch("/api/languages");
      if (!res.ok) throw new Error("Failed to load languages.");
      const data = await res.json();
      languages = data.languages || [];

      sourceLangSelect.innerHTML = '<option value="auto">Auto-Detect</option>';
      targetLangSelect.innerHTML = "";

      for (const lang of languages) {
        const label = `${lang.name} (${lang.native})`;
        const optSrc = new Option(label, lang.code);
        const optTgt = new Option(label, lang.code);
        sourceLangSelect.add(optSrc);
        targetLangSelect.add(optTgt);
      }

      sourceLangSelect.value = "auto";
      targetLangSelect.value = "es";

      if (Array.isArray(data.providers)) {
        for (const p of data.providers) {
          const opt = providerSelect.querySelector(`option[value="${p.id}"]`);
          if (opt && !p.configured) {
            opt.textContent = `${p.name} (Needs API Key)`;
          }
        }
      }
    } catch (err) {
      showError(err.message || "Could not initialize language list.");
    }
  }

  function updateSourceControls() {
    const text = sourceText.value;
    charCount.textContent = `${text.length.toLocaleString()} / 5,000`;
    const hasText = text.trim().length > 0;
    clearBtn.disabled = !hasText;
    speakSourceBtn.disabled = !hasText;
  }

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.hidden = false;
  }

  function clearError() {
    errorBanner.hidden = true;
    errorBanner.textContent = "";
  }

  function setOutputPlaceholder(text = "Your translated text will appear here...") {
    lastTranslation = "";
    translatedTextEl.textContent = text;
    translatedTextEl.classList.add("placeholder");
    copyBtn.disabled = true;
    speakTargetBtn.disabled = true;
    metaBadge.hidden = true;
    providerUsed.textContent = "Ready";
  }

  async function performTranslation({ saveHistory = true } = {}) {
    const text = sourceText.value.trim();
    clearError();

    if (!text) {
      setOutputPlaceholder();
      return;
    }

    if (activeTranslateController) {
      activeTranslateController.abort();
    }
    activeTranslateController = new AbortController();
    const { signal } = activeTranslateController;

    loadingOverlay.hidden = false;
    try {
      const res = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal,
        body: JSON.stringify({
          text,
          source_lang: sourceLangSelect.value,
          target_lang: targetLangSelect.value,
          provider: providerSelect.value,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Translation request failed.");
      }

      lastTranslation = data.translated_text || "";
      lastDetectedSource = data.detected_source_lang || "en";

      translatedTextEl.textContent = lastTranslation;
      translatedTextEl.classList.remove("placeholder");
      copyBtn.disabled = !lastTranslation;
      speakTargetBtn.disabled = !lastTranslation;

      metaBadge.textContent = `Detected: ${data.detected_source_name} → ${data.target_name}`;
      metaBadge.hidden = false;
      providerUsed.textContent = `Engine: ${data.provider_used}`;

      if (saveHistory && lastTranslation) {
        addHistoryItem({
          sourceText: text,
          translatedText: lastTranslation,
          sourceLang: sourceLangSelect.value === "auto" ? lastDetectedSource : sourceLangSelect.value,
          sourceName: data.detected_source_name,
          targetLang: data.target_lang,
          targetName: data.target_name,
        });
      }
    } catch (err) {
      if (err.name === "AbortError") return;
      showError(err.message || "Translation failed. Please try again.");
    } finally {
      if (activeTranslateController && activeTranslateController.signal === signal) {
        loadingOverlay.hidden = true;
      }
    }
  }

  function scheduleLiveTranslate() {
    if (!liveTranslateToggle.checked) return;
    clearTimeout(debounceTimer);
    if (!sourceText.value.trim()) {
      setOutputPlaceholder();
      return;
    }
    debounceTimer = setTimeout(() => {
      performTranslation({ saveHistory: false });
    }, 950);
  }

  sourceText.addEventListener("input", () => {
    updateSourceControls();
    scheduleLiveTranslate();
  });

  sourceText.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      performTranslation({ saveHistory: true });
    }
  });

  translateBtn.addEventListener("click", () => {
    performTranslation({ saveHistory: true });
  });

  sourceLangSelect.addEventListener("change", () => {
    if (sourceText.value.trim()) performTranslation({ saveHistory: false });
  });

  targetLangSelect.addEventListener("change", () => {
    if (sourceText.value.trim()) performTranslation({ saveHistory: false });
  });

  providerSelect.addEventListener("change", () => {
    if (sourceText.value.trim()) performTranslation({ saveHistory: false });
  });

  swapBtn.addEventListener("click", () => {
    const currentSource = sourceLangSelect.value === "auto" ? lastDetectedSource : sourceLangSelect.value;
    const currentTarget = targetLangSelect.value;

    sourceLangSelect.value = currentTarget;
    targetLangSelect.value = currentSource;

    if (lastTranslation) {
      sourceText.value = lastTranslation;
      updateSourceControls();
      performTranslation({ saveHistory: false });
    }
  });

  clearBtn.addEventListener("click", () => {
    stopActiveSpeech();
    sourceText.value = "";
    updateSourceControls();
    clearError();
    setOutputPlaceholder();
    sourceText.focus();
  });

  copyBtn.addEventListener("click", async () => {
    if (!lastTranslation) return;
    try {
      await navigator.clipboard.writeText(lastTranslation);
      copyBtn.classList.add("copied");
      copyBtnLabel.textContent = "Copied!";
      setTimeout(() => {
        copyBtn.classList.remove("copied");
        copyBtnLabel.textContent = "Copy";
      }, 1600);
    } catch {
      showError("Clipboard copy permission was denied by the browser.");
    }
  });

  document.querySelectorAll(".chip[data-sample]").forEach((chip) => {
    chip.addEventListener("click", () => {
      sourceText.value = chip.getAttribute("data-sample") || "";
      updateSourceControls();
      performTranslation({ saveHistory: true });
    });
  });

  function stopActiveSpeech() {
    if (activeAudio) {
      activeAudio.pause();
      activeAudio = null;
    }
    if (activeAudioUrl) {
      URL.revokeObjectURL(activeAudioUrl);
      activeAudioUrl = null;
    }
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    if (activeSpeakBtn) {
      activeSpeakBtn.classList.remove("speaking");
      activeSpeakBtn.querySelector("span").textContent = "Listen";
      activeSpeakBtn = null;
    }
  }

  async function speakText(text, langCode, buttonEl) {
    if (!text) return;

    if (activeSpeakBtn === buttonEl) {
      stopActiveSpeech();
      return;
    }

    stopActiveSpeech();
    activeSpeakBtn = buttonEl;
    buttonEl.classList.add("speaking");
    buttonEl.querySelector("span").textContent = "Loading...";

    try {
      const res = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, lang: langCode }),
      });

      if (!res.ok) throw new Error("Server TTS unavailable");

      const blob = await res.blob();
      activeAudioUrl = URL.createObjectURL(blob);
      activeAudio = new Audio(activeAudioUrl);
      buttonEl.querySelector("span").textContent = "Stop";

      activeAudio.onended = () => stopActiveSpeech();
      activeAudio.onerror = () => stopActiveSpeech();
      await activeAudio.play();
    } catch {
      // Fallback to browser Web Speech API if backend neural TTS fails
      if ("speechSynthesis" in window) {
        const utterance = new SpeechSynthesisUtterance(text);
        const match = languages.find((l) => l.code === langCode);
        utterance.lang = match ? match.bcp47 : langCode;
        buttonEl.querySelector("span").textContent = "Stop";
        utterance.onend = () => stopActiveSpeech();
        utterance.onerror = () => stopActiveSpeech();
        window.speechSynthesis.speak(utterance);
      } else {
        stopActiveSpeech();
        showError("Text-to-speech playback is not supported in this browser.");
      }
    }
  }

  speakSourceBtn.addEventListener("click", () => {
    const lang = sourceLangSelect.value === "auto" ? lastDetectedSource : sourceLangSelect.value;
    speakText(sourceText.value.trim(), lang, speakSourceBtn);
  });

  speakTargetBtn.addEventListener("click", () => {
    speakText(lastTranslation, targetLangSelect.value, speakTargetBtn);
  });

  function loadHistory() {
    try {
      return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function addHistoryItem(entry) {
    const items = loadHistory().filter(
      (item) => !(item.sourceText === entry.sourceText && item.targetLang === entry.targetLang)
    );
    items.unshift(entry);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, 8)));
    renderHistory();
  }

  function renderHistory() {
    const items = loadHistory();
    historyList.innerHTML = "";
    clearHistoryBtn.hidden = items.length === 0;

    if (items.length === 0) {
      historyList.innerHTML =
        '<p class="history-empty">No recent translations yet. Translate something to see it saved here.</p>';
      return;
    }

    for (const item of items) {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "history-card";

      const langsDiv = document.createElement("div");
      langsDiv.className = "history-langs";
      langsDiv.textContent = `${item.sourceName} → ${item.targetName}`;

      const srcDiv = document.createElement("div");
      srcDiv.className = "history-snippet";
      srcDiv.textContent = item.sourceText;

      const tgtDiv = document.createElement("div");
      tgtDiv.className = "history-target";
      tgtDiv.textContent = item.translatedText;

      card.append(langsDiv, srcDiv, tgtDiv);
      card.addEventListener("click", () => {
        sourceLangSelect.value = item.sourceLang;
        targetLangSelect.value = item.targetLang;
        sourceText.value = item.sourceText;
        updateSourceControls();
        performTranslation({ saveHistory: false });
      });

      historyList.appendChild(card);
    }
  }

  clearHistoryBtn.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  initTheme();
  loadLanguages();
  updateSourceControls();
  renderHistory();
})();

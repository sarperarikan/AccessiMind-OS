/* Opendive first-run onboarding (context-isolated; talks over preload bridge). */
(() => {
  const $ = (id) => document.getElementById(id);
  const el = {
    subLine: $("subLine"),
    close: $("close"),
    providerChip: $("providerChip"),
    presets: $("presets"),
    presetDetail: $("presetDetail"),
    presetDescription: $("presetDescription"),
    presetFields: $("presetFields"),
    presetCodex: $("presetCodex"),
    offlineBox: $("offlineBox"),
    offlineSamples: $("offlineSamples"),
    presetError: $("presetError"),
    summaryChip: $("summaryChip"),
    checks: $("checks"),
    chromeBox: $("chromeBox"),
    chromeNote: $("chromeNote"),
    chromeFlag: $("chromeFlag"),
    chromeEnable: $("chromeEnable"),
    refreshChecks: $("refreshChecks"),
    saveNote: $("saveNote"),
    keyStorageNote: $("keyStorageNote"),
    discoveryNote: $("discoveryNote"),
    skip: $("skip"),
    continue: $("continue"),
  };

  const tr = /^tr(?:-|$)/i.test(navigator.language);
  const t = (en, turkish) => tr ? turkish : en;
  const translations = {
    "Paste key": "Anahtarı yapıştırın",
    "GNOME portal (ScreenCast + RemoteDesktop)": "GNOME portalı (ScreenCast + RemoteDesktop)",
    "Permission is requested before sharing the X11 desktop.": "X11 masaüstü paylaşılmadan önce izin istenir.",
    "Install zenity and xdotool.": "zenity ve xdotool paketlerini kurun.",
    "Accessibility tree lookup available for find and show_numbers.": "Bulma ve numara gösterme için erişilebilirlik ağacı kullanılabilir.",
    "Optional. Install python3-gi and gir1.2-atspi-2.0 for accessibility targeting. Screen frames and OCR fallbacks still work.": "Erişilebilirlik ağacını kullanmak için python3-gi ve gir1.2-atspi-2.0 paketlerini kurabilirsiniz. Ekran görüntüsü ve OCR kullanılabilir.",
    "PipeWire screen capture element is installed.": "PipeWire ekran yakalama bileşeni kurulu.",
    "Install gstreamer1.0-pipewire and gstreamer1.0-tools so screens can be captured on GNOME Wayland.": "GNOME Wayland ekran yakalama desteği için gstreamer1.0-pipewire ve gstreamer1.0-tools paketlerini kurun.",
    "Microphone capture and local speech processing are available.": "Mikrofon kaydı ve yerel konuşma işleme kullanılabilir.",
    "Install ffmpeg for microphone capture and speech-to-text.": "Mikrofon kaydı ve konuşmayı yazıya dönüştürme için ffmpeg kurun.",
    "Local whisper-server and model detected for offline speech-to-text.": "Çevrimdışı konuşma tanıma için whisper-server ve yerel model bulundu.",
    "Optional. Add whisper-server and a ggml model under ~/.local/share/opendive/whisper or use a live provider.": "~/.local/share/opendive/whisper dizinine whisper-server ve bir ggml modeli ekleyebilir veya canlı bağlantı sağlayıcısı kullanabilirsiniz.",
    "OCR fallback available for unlabelled screen text.": "Etiketsiz ekran metinlerinde OCR kullanılabilir.",
    "Optional. Install tesseract-ocr to improve find and click review on unlabelled controls.": "Etiketsiz denetimleri bulma ve tıklama doğruluğunu artırmak için tesseract-ocr kurabilirsiniz.",
    "Portal capabilities detected. Grant screen and input access in the GNOME dialog when prompted.": "Portal özellikleri algılandı. GNOME sorduğunda ekran ve giriş erişimine izin verin.",
    "Portal not reachable. Linux GNOME Wayland live control needs xdg-desktop-portal with ScreenCast v5 and RemoteDesktop v2.": "Portala erişilemiyor. GNOME Wayland denetimi için ScreenCast v5 ve RemoteDesktop v2 destekli xdg-desktop-portal gerekir.",
    "Chrome is exposing accessibility controls.": "Chrome erişilebilirlik denetimleri kullanılabilir.",
    "Chrome is not running. It will be checked when launched.": "Chrome açıldığında denetlenecek.",
    "Chrome is running without AT-SPI accessibility. Use Enable Chrome accessibility to restart it with the flag.": "Chrome AT-SPI olmadan çalışıyor. Chrome erişilebilirliğini etkinleştir düğmesiyle yeniden başlatın.",
    "Detected Chrome process flag: --force-renderer-accessibility is set.": "Chrome için --force-renderer-accessibility etkin.",
    "Detected Chrome process flag: --force-renderer-accessibility is not set.": "Chrome için --force-renderer-accessibility etkin değil.",
    "Chrome restarted with accessibility enabled.": "Chrome erişilebilirlik etkinleştirilerek yeniden başlatıldı.",
    "Chrome restarted, accessibility is still not detected.": "Chrome yeniden başlatıldı ancak erişilebilirlik algılanamadı.",
    "Chrome restart is already in progress.": "Chrome zaten yeniden başlatılıyor.",
    "Chrome did not exit after SIGTERM. Close Chrome manually and try again.": "Chrome kapanmadı. Elle kapatıp tekrar deneyin.",
    "Chrome is running but does not expose Linux accessibility (AT-SPI). Start Chrome with --force-renderer-accessibility or enable accessibility at chrome://accessibility; Opendive will not restart Chrome automatically.": "Chrome çalışıyor ancak AT-SPI kullanılamıyor. --force-renderer-accessibility ile başlatın veya chrome://accessibility üzerinden etkinleştirin. OpenDive kendiliğinden yeniden başlatmaz.",
    "Chrome is running, but the Linux AT-SPI helper could not run, so accessibility could not be verified. Install python3-gi and gir1.2-atspi-2.0, then check Settings again; Opendive will not restart Chrome automatically.": "Chrome erişilebilirliği doğrulanamadı. python3-gi ve gir1.2-atspi-2.0 paketlerini kurup Ayarlar bölümünden yeniden denetleyin. Chrome kendiliğinden yeniden başlatılmaz.",
    "Chrome is running with --force-renderer-accessibility, but it has not exposed Linux accessibility (AT-SPI) yet. If controls stay missing, use Enable Chrome accessibility in Settings to restart it, or check chrome://accessibility.": "Chrome --force-renderer-accessibility ile çalışıyor ancak AT-SPI henüz kullanılamıyor. Sorun sürerse Ayarlar bölümünden Chrome erişilebilirliğini etkinleştirin veya chrome://accessibility adresini denetleyin.",
    "Ollama (localhost)": "Ollama (yerel)",
    "Custom OpenAI-compatible": "OpenAI uyumlu özel sağlayıcı",
    "ChatGPT via Codex CLI": "Codex CLI üzerinden ChatGPT",
    "Skip for now": "Şimdilik atla",
    "Realtime voice + screen": "Canlı ses ve ekran",
    "Live realtime + planner": "Canlı bağlantı ve planlayıcı",
    "Local background planner": "Yerel planlayıcı",
    "Planner gateway": "Planlayıcı ağ geçidi",
    "Not available in-app": "Uygulamada kullanılamıyor",
    "Offline local demo": "Çevrimdışı deneme",
    "Gemini API key": "Gemini API anahtarı",
    "OpenAI API key": "OpenAI API anahtarı",
    "OpenRouter API key": "OpenRouter API anahtarı",
    "Gateway API key (optional on loopback)": "Ağ geçidi API anahtarı (yerelde isteğe bağlı)",
    "Ollama base URL": "Ollama sunucu adresi",
    "Ollama model": "Ollama modeli",
    "Base URL": "Sunucu adresi",
    "API key is required.": "API anahtarını girin.",
    "API key length looks invalid.": "API anahtarının uzunluğu geçersiz.",
    "API key cannot contain whitespace or control characters.": "API anahtarında boşluk veya kontrol karakteri kullanmayın.",
    "API key is required for a non-loopback custom gateway.": "Yerel olmayan ağ geçidi için API anahtarını girin.",
    "Base URL is required.": "Sunucu adresini girin.",
    "Base URL must not include credentials.": "Sunucu adresine kullanıcı bilgisi eklemeyin.",
    "Base URL must be a valid http or https URL.": "Geçerli bir HTTP veya HTTPS adresi girin.",
    "Base URL must use http or https.": "HTTP veya HTTPS kullanın.",
    "Ollama must use a localhost/127.0.0.1 base URL.": "Ollama için localhost veya 127.0.0.1 adresini kullanın.",
    "Model name is required.": "Model adını girin.",
    "Model name is too long.": "Model adı çok uzun.",
    "fail": "Hata", "Model": "Model adı",
    "ok": "Hazır", "missing": "Eksik", "warning": "Uyarı", "warn": "Uyarı", "error": "Hata",
    "Chrome accessibility": "Chrome erişilebilirliği", "Local Whisper": "Yerel Whisper",
  };
  const local = (text) => tr && Object.hasOwn(translations, text) ? translations[text] : text;
  function codexHint(codex) {
    return codex?.installed
      ? "Codex CLI algılandı. Bu sürümde yalnızca terminal üzerinden kullanılabilir."
      : "Codex CLI algılanamadı. Terminalde kullanmak için npm install -g @openai/codex komutuyla kurabilirsiniz. Uygulama üzerinden kullanılamıyor.";
  }
  const descriptions = {
    gemini: "Gemini Live, oturum sırasında mikrofon sesini ve değişen ekran görüntülerini Google’a iletir. Google AI Studio anahtarını girin.",
    openai: "OpenAI Realtime, oturum sırasında mikrofon sesini ve değişen ekran görüntülerini OpenAI’a iletir.",
    openrouter: "Canlı ses, ekran görüntüleri, arka plan planlayıcısı ve Jev kararları için aynı OpenRouter anahtarı kullanılır.",
    ollama: "Yerel Ollama sunucusunda görsel girdi ve araç çağrılarını destekleyen bir model seçin. API anahtarı gerekmez.",
    compatible: "OpenAI uyumlu bir sunucu seçin. Yerel sunucu için anahtar gerekmez.",
    codex: "Bu sürüm Codex CLI üzerinden komut gönderemiyor.",
    skip: "Model veya anahtar kullanmadan yerel komutları deneyin.",
  };
  if (tr) {
    document.documentElement.lang = "tr";
    document.title = "Opendive kurulumu";
    document.querySelector("h1").textContent = "Opendive uygulamasına hoş geldiniz";
    el.close.title = "Kapat (Esc)";
    el.close.setAttribute("aria-label", "Kapat");
    el.subLine.textContent = "Sağlayıcıyı oklarla seçin, Tab ile ilerleyin.";
    const headings = document.querySelectorAll("h2");
    headings[0].textContent = "1. Sağlayıcı seçin";
    headings[1].textContent = "2. İzinler ve sistem";
    el.presets.setAttribute("aria-label", "Sağlayıcılar");
    el.providerChip.textContent = "Seçilmedi";
    el.keyStorageNote.textContent = "Anahtarlar bu cihazda saklanır.";
    el.summaryChip.textContent = "Denetleniyor…";
    el.chromeEnable.textContent = "Chrome erişilebilirliğini etkinleştir";
    el.chromeBox.querySelector("#chromeWarning").textContent = "Chrome yeniden başlatılacak ve sekmeleriniz tekrar açılacak. Önce çalışmalarınızı kaydedin.";
    el.offlineBox.querySelector(".offline-title").textContent = "Anahtar olmadan yerel komutları deneyin";
    el.offlineBox.querySelector(".note").textContent = "Kurulumu kapatıp komut alanına örneklerden birini yazın. Uygulama veya adres açamazsınız.";
    el.skip.textContent = "Çevrimdışı dene";
    el.refreshChecks.textContent = "Yeniden denetle";
    el.continue.textContent = "Kaydet ve devam et";
  }

  let payload = null;
  let selectedId = "gemini";
  let saving = false;


  function showNote(text) {
    el.saveNote.textContent = local(text);
    el.saveNote.classList.add("show");

  }

  function setError(text) {
    for (const input of el.presetFields.querySelectorAll("[aria-invalid]")) {
      input.removeAttribute("aria-invalid");
      input.setAttribute("aria-describedby", input.getAttribute("aria-describedby").replace("presetError ", ""));
    }
    if (!text) {
      el.presetError.hidden = true;
      el.presetError.textContent = "";
      return;
    }
    el.presetError.hidden = false;
    el.presetError.textContent = local(text);
    const key = /api key/i.test(text) ? "apiKey" : /model/i.test(text) ? "model" : /url/i.test(text) ? "baseURL" : null;
    const input = key && el.presetFields.querySelector('input[data-field="' + key + '"]');
    if (input) {
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", "presetError " + input.getAttribute("aria-describedby"));
      input.focus();
    } else if (!el.presetDetail.hidden) el.presetError.focus();
    else el.summaryChip.textContent = local(text);
  }

  function hasExistingKey(preset) {
    if (!preset || !payload || !payload.settings) return false;
    const map = {
      gemini: "geminiKeySet",
      openai: "openaiKeySet",
      openrouter: "openrouterKeySet",
      compatible: "compatibleKeySet",
    };
    return Boolean(payload.settings[map[preset.id]]);
  }

  function presetById(id) {
    return (payload?.presets || []).find((p) => p.id === id) || null;
  }

  function renderDiscovery(settings) {
    if (el.keyStorageNote && settings?.keyStorage) {
      el.keyStorageNote.textContent = settings.keyStorage.encrypted
        ? "Keys are stored on this device and encrypted at rest with Electron safeStorage."
        : settings.keyStorage.weakBackend
          ? "Keys are stored on this device. safeStorage selected the weak basic_text backend, so keys stay in a permission-restricted (0600) local file instead."
          : "Keys are stored on this device in a permission-restricted (0600) local file because safeStorage is unavailable.";
    }
    if (tr && settings?.keyStorage) {
      el.keyStorageNote.textContent = settings.keyStorage.encrypted
        ? "Anahtarlar bu cihazda Electron safeStorage ile şifrelenir."
        : "Anahtarlar bu cihazda yalnızca kullanıcınızın erişebildiği dosyada şifrelenmeden saklanır.";
    }
    if (settings?.keyStorage?.sessionOnly) {
      el.keyStorageNote.textContent = t("Encrypted storage is unavailable. Keys stay in memory only until Opendive exits.",
        "Şifreli depolama kullanılamıyor. Anahtarlar yalnızca Opendive kapanana kadar bellekte tutulur.");
    }
    if (!el.discoveryNote) return;
    const parts = [];
    const ollama = settings?.discovery?.ollama;
    if (ollama?.detected) {
      const models = (ollama.models || []).slice(0, 3).join(", ");
      parts.push(
        t("Ollama detected on localhost", "Yerel Ollama algılandı") + (models ? ": " + models : "") +
          (ollama.suggestedModel ? t(" (suggested model: ", " (önerilen model: ") + ollama.suggestedModel + ")" : ""),
      );
    }
    const hints = (settings?.discovery?.envHints || []).filter((h) => h.configured).map((h) => h.label);
    if (hints.length) parts.push(t("Environment provides: ", "Ortamda bulunanlar: ") + hints.join(", "));
    el.discoveryNote.hidden = parts.length === 0;
    el.discoveryNote.textContent = parts.join(". ");
  }

  function renderPresets() {
    el.presets.replaceChildren();
    const presets = payload?.presets || [];
    for (const preset of presets) {
      const button = document.createElement("label");
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "provider";
      radio.value = preset.id;
      radio.checked = preset.id === selectedId;
      radio.setAttribute("aria-controls", "presetDetail");
      button.appendChild(radio);
      button.className = "preset" + (preset.id === selectedId ? " selected" : "") + (preset.kind === "unavailable" ? " unavailable" : "");
      const label = document.createElement("span");
      label.className = "preset-label";
      label.textContent = local(preset.label);
      const meta = document.createElement("span");
      meta.className = "preset-meta";
      meta.textContent = local(preset.meta);
      button.appendChild(label);
      button.appendChild(meta);
      radio.addEventListener("change", () => selectPreset(preset.id));
      el.presets.appendChild(button);
    }
  }

  function renderPresetDetail() {
    const preset = presetById(selectedId);
    setError("");
    el.presetFields.replaceChildren();
    el.presetCodex.hidden = true;
    el.offlineBox.hidden = true;
    if (!preset) {
      el.presetDetail.hidden = true;
      el.continue.disabled = true;
      return;
    }
    el.presetDetail.hidden = false;
    el.providerChip.textContent = local(preset.label);
    el.providerChip.classList.toggle("off", preset.kind === "unavailable");
    el.presetDescription.textContent = (tr && descriptions[preset.id]) || preset.description;

    const existing = hasExistingKey(preset);
    if (preset.fields && preset.fields.length) {
      for (const field of preset.fields) {
        const label = document.createElement("label");
        label.className = "field";
        const title = document.createElement("span");
        title.textContent = local(field.label) + (field.required || field.name === "apiKey" ? "" : t(" (optional)", " (isteğe bağlı)"));
        label.appendChild(title);
        const input = document.createElement("input");
        input.type = field.kind === "password" ? "password" : "text";
        input.dataset.field = field.name;
        input.required = field.required && !(existing && field.name === "apiKey");
        const hint = field.name === "apiKey" ? "presetDescription keyStorageNote" + (existing ? " savedKeyHint" : "") : "presetDescription";
        input.setAttribute("aria-describedby", hint);
        input.addEventListener("input", () => {
          if (input.hasAttribute("aria-invalid")) setError("");
        });
        input.autocomplete = "off";
        input.spellcheck = false;
        const discoveredOllama =
          preset.id === "ollama" && payload?.settings?.discovery?.ollama?.detected
            ? payload.settings.discovery.ollama.suggestedModel || payload.settings.discovery.ollama.models?.[0] || ""
            : "";
        const defaultValue =
          field.name === "baseURL"
            ? preset.defaults?.baseURL || ""
            : field.name === "model"
              ? discoveredOllama || preset.defaults?.model || ""
              : "";
        input.value = defaultValue;
        if (field.name === "apiKey" && existing) {
          input.placeholder = t("Saved key present. Leave blank to keep it, or paste a new key", "Kayıtlı anahtarı korumak için boş bırakın veya yenisini yapıştırın.");
        } else {
          input.placeholder = local(field.placeholder) || "";
        }
        label.appendChild(input);
        el.presetFields.appendChild(label);
        if (field.name === "apiKey" && existing) {
          const savedHint = document.createElement("p");
          savedHint.id = "savedKeyHint";
          savedHint.className = "note";
          savedHint.textContent = input.placeholder;
          input.placeholder = "";
          el.presetFields.appendChild(savedHint);
        }
      }
    }

    if (preset.id === "codex") {
      const codex = payload?.codex;
      el.presetCodex.hidden = false;
      el.presetCodex.textContent = tr ? codexHint(codex) : codex?.hint || "Codex CLI detection unavailable.";
      if (codex?.installed) {
        el.providerChip.textContent = t("Codex CLI detected", "Codex CLI algılandı");
      }
      el.continue.disabled = true;
      el.continue.textContent = local("Not available in-app");
      return;
    }

    if (preset.id === "skip") {
      el.offlineBox.hidden = false;
      el.offlineSamples.replaceChildren();
      for (const sample of payload?.offlineSamples || []) {
        const li = document.createElement("li");
        const code = document.createElement("code");
        code.textContent = sample.command;
        li.appendChild(code);
        li.appendChild(document.createTextNode(" - " + sample.note));
        el.offlineSamples.appendChild(li);
      }
      el.continue.disabled = false;
      el.continue.textContent = t("Start offline demo", "Çevrimdışı denemeyi başlat");
      return;
    }

    el.continue.disabled = false;
    el.continue.textContent = t("Save and continue", "Kaydet ve devam et");
  }

  function selectPreset(id) {
    selectedId = id;
    for (const radio of el.presets.querySelectorAll("input")) {
      radio.checked = radio.value === id;
      radio.parentElement.classList.toggle("selected", radio.checked);
    }
    renderPresetDetail();
  }

  function collectPresetPatch() {
    const preset = presetById(selectedId);
    const patch = { preset: selectedId, firstRunCompleted: true };
    for (const input of el.presetFields.querySelectorAll("input[data-field]")) {
      const name = input.dataset.field;
      const value = String(input.value || "").trim();
      if (name === "apiKey") {
        if (value) patch.apiKey = value;
      } else if (value) {
        patch[name] = value;
      }
    }
    if (preset && preset.defaults) {
      if (preset.defaults.baseURL && !patch.baseURL) patch.baseURL = preset.defaults.baseURL;
      if (preset.defaults.model && !patch.model) patch.model = preset.defaults.model;
    }
    return patch;
  }

  async function savePreset(presetId) {
    if (saving) return;
    if (presetId) selectPreset(presetId);
    const preset = presetById(selectedId);
    if (!preset) return;
    if (preset.id === "codex") {
      setError(payload?.codex?.hint || "Codex CLI routing is not available in this build.");
      return;
    }
    let patch;
    if (preset.id === "skip") {
      patch = { preset: "skip", firstRunCompleted: true };
    } else {
      patch = collectPresetPatch();
    }
    for (const input of el.presetFields.querySelectorAll("input:required")) {
      if (!input.value.trim()) {
        const messages = { apiKey: "API key is required.", baseURL: "Base URL is required.", model: "Model name is required." };
        setError(messages[input.dataset.field]);
        return;
      }
    }
    saving = true;
    el.continue.disabled = true;
    el.skip.disabled = true;
    try {
      const res = await window.opendive.saveSettings(patch);
      if (!res || res.ok === false) {
        setError(res?.error || t("Could not save provider settings.", "Sağlayıcı ayarları kaydedilemedi."));
        return;
      }
      showNote(preset.id === "skip" ? t("Offline demo enabled", "Çevrimdışı deneme açık") : t("Saved. You can start using Opendive.", "Kaydedildi. Opendive hazır."));
      setTimeout(() => window.opendive.closeOnboarding(), 350);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Could not save provider settings.", "Sağlayıcı ayarları kaydedilemedi."));
    } finally {
      saving = false;
      el.continue.disabled = false;
      el.skip.disabled = false;
    }
  }

  function renderChecks(checks, summary) {
    if (el.checks.contains(document.activeElement)) el.refreshChecks.focus();
    el.checks.replaceChildren();
    for (const check of checks || []) {
      const row = document.createElement("div");
      row.setAttribute("role", "listitem");
      row.className = "check-row " + check.status;
      const dot = document.createElement("span");
      dot.className = "check-dot";
      const body = document.createElement("div");
      body.className = "check-body";
      const head = document.createElement("div");
      head.className = "check-head";
      const label = document.createElement("span");
      label.textContent = local(check.label);
      const status = document.createElement("span");
      status.className = "check-status";
      status.textContent = local(check.status);
      head.appendChild(label);
      head.appendChild(status);
      const detail = document.createElement("div");
      detail.className = "check-detail";
      detail.textContent = local(check.detail);
      body.appendChild(head);
      body.appendChild(detail);
      if (check.status !== "ok" && check.install && check.install.command) {
        const actions = document.createElement("div");
        actions.className = "check-actions";
        const note = document.createElement("span");
        note.className = "install-note";
        note.textContent = t("Install for this system", "Sisteme kur") + " (" + check.install.label + ")";
        actions.appendChild(note);
        const cmd = document.createElement("code");
        cmd.className = "install-cmd";
        cmd.textContent = check.install.command;
        actions.appendChild(cmd);
        const copyIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><rect x="9" y="9" width="10" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15 5H7a2 2 0 0 0-2 2v9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
        const checkIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>';
        const downIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M12 4v11m0 0l-4-4m4 4l4-4M5 19h14" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>';
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "btn ghost small icon-only";
        copyBtn.title = t("Copy install command", "Kurulum komutunu kopyala");
        copyBtn.setAttribute("aria-label", t("Copy install command for ", "Kurulum komutunu kopyala, ") + local(check.label));
        copyBtn.innerHTML = copyIcon;
        copyBtn.addEventListener("click", async () => {
          try {
            await window.opendive.copyText(check.install.command);
            copyBtn.innerHTML = checkIcon;
            copyBtn.title = t("Copied", "Kopyalandı");
            showNote(local(check.label) + t(" install command copied.", " kurulum komutu kopyalandı."));
            setTimeout(() => {
              copyBtn.innerHTML = copyIcon;
              copyBtn.title = t("Copy install command", "Kurulum komutunu kopyala");
            }, 1600);
          } catch {
            showNote(t("Could not copy to clipboard", "Panoya kopyalanamadı."));
          }
        });
        actions.appendChild(copyBtn);
        if (check.install.canAutoInstall) {
          const installBtn = document.createElement("button");
          installBtn.type = "button";
          installBtn.className = "btn small icon-only";
          installBtn.title = t("Install with " + check.install.label, check.install.label + " ile yükle");
          installBtn.setAttribute("aria-label", t("Install ", "Yükle, ") + local(check.label));
          installBtn.innerHTML = downIcon;
          installBtn.addEventListener("click", async () => {
            if (installBtn.ariaDisabled === "true") return;
            installBtn.ariaDisabled = "true";
            showNote(local(check.label) + t(" installation started.", " yükleniyor."));
            copyBtn.disabled = true;
            installBtn.textContent = "...";
            try {
              const res = await window.opendive.installDependency(check.id);
              if (res && res.ok) {
                showNote(local(check.label) + t(" installed.", " yüklendi."));
                if (res.checks) applyChecks({ checks: res.checks, summary: res.summary });
                else await refreshChecks();
                return;
              }
              showNote((res && res.error) || t("Install did not complete.", "Kurulum tamamlanamadı."));
              if (res && res.command) {
                try {
                  await window.opendive.copyText(res.command);
                } catch {
                  /* ignore */
                }
              }
            } catch (err) {
              showNote(err instanceof Error ? err.message : t("Install did not complete.", "Kurulum tamamlanamadı."));
            } finally {
              installBtn.ariaDisabled = "false";
              copyBtn.disabled = false;
              installBtn.innerHTML = downIcon;
            }
          });
          actions.appendChild(installBtn);
        }
        body.appendChild(actions);
      }
      row.appendChild(dot);
      row.appendChild(body);
      el.checks.appendChild(row);
    }
    if (el.summaryChip) {
      el.summaryChip.textContent = tr && summary
        ? [summary.ok + " hazır", summary.warn + " uyarı", summary.fail + " hata"].join(", ")
        : summary?.label || t("Checks complete", "Denetim tamamlandı");
      el.summaryChip.classList.toggle("off", !summary?.ready);
    }
    const chrome = (checks || []).find((c) => c.id === "chrome");
    const chromeStatus = payload?.settings?.chromeAccessibility || {};
    const showChrome = chrome && (chrome.status !== "ok" || chromeStatus.warning);
    if (document.activeElement === el.chromeEnable && (!showChrome || !chromeStatus.running || chromeStatus.exposed || chromeStatus.helperAvailable === false)) {
      el.refreshChecks.focus();
    }
    el.chromeBox.hidden = !showChrome;
    if (showChrome) {
      el.chromeNote.textContent = local(chromeStatus.warning || chrome.detail);
      const running = Boolean(chromeStatus.running);
      const exposed = Boolean(chromeStatus.exposed);
      const forceFlag = Boolean(chromeStatus.forceRendererAccessibility);
      el.chromeFlag.hidden = !running;
      el.chromeFlag.textContent = running
        ? forceFlag
          ? local("Detected Chrome process flag: --force-renderer-accessibility is set.")
          : local("Detected Chrome process flag: --force-renderer-accessibility is not set.")
        : "";
      el.chromeEnable.hidden = !running || exposed || chromeStatus.helperAvailable === false;
    }
  }

  function applyChecks(data) {
    if (!data) return;
    if (data.chromeAccessibility && payload?.settings) {
      payload.settings.chromeAccessibility = data.chromeAccessibility;
    }
    if (data.checks) {
      if (payload) payload.checks = data.checks;
      renderChecks(data.checks, data.summary);
    }
  }

  async function refreshChecks() {
    if (el.refreshChecks.ariaDisabled === "true") return;
    el.refreshChecks.ariaDisabled = "true";
    el.summaryChip.textContent = t("Checking...", "Denetleniyor…");
    el.refreshChecks.textContent = t("Checking...", "Denetleniyor…");
    try {
      applyChecks(await window.opendive.onboardingChecks());
    } catch {
      if (el.summaryChip) el.summaryChip.textContent = t("Checks unavailable", "Denetlenemedi");
    } finally {
      el.refreshChecks.ariaDisabled = "false";
      el.refreshChecks.textContent = t("Refresh checks", "Yeniden denetle");
    }
  }

  async function enableChrome() {
    if (el.chromeEnable.ariaDisabled === "true") return;
    el.chromeEnable.ariaDisabled = "true";
    const original = el.chromeEnable.textContent;
    el.chromeEnable.textContent = t("Restarting Chrome...", "Chrome yeniden başlatılıyor…");
    try {
      const res = await window.opendive.enableChromeAccessibility();
      if (res && res.chromeAccessibility && payload?.settings) {
        payload.settings.chromeAccessibility = res.chromeAccessibility;
      }
      if (res && res.message) showNote(res.message);
      await refreshChecks();
    } catch (err) {
      showNote(err instanceof Error ? err.message : "Could not restart Chrome");
    } finally {
      el.chromeEnable.ariaDisabled = "false";
      el.chromeEnable.textContent = original;
    }
  }

  const checksOnly = new URLSearchParams(location.search).get("section") === "checks";

  async function init() {
    try {
      if (checksOnly) {
        document.body.classList.add("checks-only");
        document.title = t("Permissions and environment", "İzinler ve sistem");
        const heading = document.querySelector(".head h1");
        if (heading) heading.textContent = t("Permissions and environment", "İzinler ve sistem");
        const sub = document.querySelector(".head .sub");
        if (sub) sub.textContent = t("Desktop tools, Chrome accessibility, and system packages", "Masaüstü araçları, Chrome erişilebilirliği ve sistem paketleri");
        const cards = document.querySelectorAll(".scroll .card");
        if (cards[0]) cards[0].style.display = "none";
        for (const h2 of document.querySelectorAll(".scroll .card h2")) {
          h2.textContent = h2.textContent.replace(/^\d+\.\s*/, "").trim();
        }
        const footer = document.querySelector(".onboarding-actions");
        if (footer) footer.style.display = "none";
      }
      payload = await window.opendive.onboarding();
      if (!payload) throw new Error("No onboarding data");
      if (checksOnly) {
        if (el.subLine) el.subLine.textContent = t("Desktop tools, Chrome accessibility, and system packages", "Masaüstü araçları, Chrome erişilebilirliği ve sistem paketleri");
      } else if (payload.codex?.installed) {
        el.subLine.textContent = t("Codex CLI detected at ", "Codex CLI algılandı, ") + payload.codex.path;
      } else if (payload.settings?.firstRunCompleted) {
        el.subLine.textContent = t("Update providers and re-check your environment", "Sağlayıcıları güncelleyin ve sistemi yeniden denetleyin");
      }
      renderDiscovery(payload.settings);
      renderPresets();
      selectPreset("gemini");
      if (!checksOnly && document.activeElement === document.body) el.presets.querySelector(":checked")?.focus();
      renderChecks(payload.checks, payload.summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load setup checks.");
      el.continue.disabled = true;
    }
  }

  el.continue.addEventListener("click", () => void savePreset());
  el.skip.addEventListener("click", () => void savePreset("skip"));
  el.refreshChecks.addEventListener("click", () => void refreshChecks());
  el.chromeEnable.addEventListener("click", () => void enableChrome());
  el.close.addEventListener("click", () => window.opendive.closeOnboarding());
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") window.opendive.closeOnboarding();
  });
  window.opendive.onEvent((ev) => {
    if (ev && ev.type === "chrome-accessibility" && ev.chromeAccessibility && payload?.settings) {
      payload.settings.chromeAccessibility = { ...payload.settings.chromeAccessibility, ...ev.chromeAccessibility };
    }
  });
  void init();
})();

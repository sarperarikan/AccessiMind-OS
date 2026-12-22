/* Opendive settings panel (context-isolated; talks over preload bridge). */
(() => {
  const tr = /^tr(?:-|$)/i.test(navigator.language);
  const t = (en, turkish) => tr ? turkish : en;
  const translations = {
    "Settings": "Ayarlar",
    "Loading...": "Yükleniyor…",
    "Provider": "Sağlayıcı",
    "Pick one provider here or in the setup guide. The fields below change with the provider you select.": "Sağlayıcıyı buradan veya kurulum sihirbazından seçin. Aşağıdaki alanlar seçiminize göre değişir.",
    "Apply provider": "Sağlayıcıyı uygula",
    "Keys stay on this device.": "Anahtarlar bu cihazda saklanır.",
    "Control mode": "Denetim kipi",
    "Whole-computer control level enforced locally before any action or system tool runs.": "Her işlem ve sistem aracı çalıştırılmadan önce bu bilgisayarda seçilen denetim düzeyi uygulanır.",
    "Appearance": "Görünüm",
    "Balanced": "Dengeli",
    "Soft": "Yumuşak",
    "Solid": "Opak",
    "Liquid glass": "Sıvı cam",
    "Applies to the island and settings panel together.": "Görev ve ayarlar panellerine birlikte uygulanır.",
    "Voice and capture": "Ses ve ekran yakalama",
    "Always listen on launch": "Açılışta her zaman dinle",
    "Start the live session automatically when Opendive opens.": "OpenDive açıldığında canlı oturumu otomatik başlat.",
    "Microphone source": "Mikrofon kaynağı",
    "Speech-to-text": "Konuşmayı yazıya dönüştürme",
    "Capture": "Ekran yakalama",
    "Action needed": "İşlem gerekiyor",
    "Enabling accessibility restarts Chrome and reopens your tabs. Save anything important in Chrome first.": "Erişilebilirlik etkinleştirildiğinde Chrome yeniden başlatılır ve sekmeleriniz tekrar açılır. Önce çalışmalarınızı kaydedin.",
    "Enable Chrome accessibility": "Chrome erişilebilirliğini etkinleştir",
    "Today's session": "Bugünkü oturum",
    "0 entries": "0 kayıt",
    "Clear session": "Oturumu temizle",
    "Permissions and environment": "İzinler ve sistem",
    "Checking...": "Denetleniyor…",
    "Refresh checks": "Yeniden denetle",
    "Updates": "Güncellemeler",
    "Idle": "Beklemede",
    "Check for a newer release from GitHub.": "GitHub üzerinden güncellemeleri denetleyin.",
    "Check": "Denetle",
    "Download": "İndir",
    "Install and restart": "Kur ve yeniden başlat",
    "Your keys, preferences, and today's session stay on this device across updates.": "Güncelleme sırasında anahtarlarınız, tercihleriniz ve bugünkü oturumunuz bu cihazda korunur.",
    "Keys never leave this machine except to their provider.": "Anahtarlar yalnızca ilgili sağlayıcıya iletilir.",
    "Save changes": "Değişiklikleri kaydet",
    "Close (Esc)": "Kapat (Esc)",
    "Close": "Kapat",
    "Provider presets": "Sağlayıcı seçenekleri",
    "Surface style from solid to liquid glass": "Opaktan sıvı cama yüzey görünümü",
    "Always listen": "Her zaman dinle",
    "Dry run": "Deneme",
    "Guide": "Rehber",
    "Background": "Arka plan",
    "Drive": "Tam denetim",
    "Preview and explain actions without executing anything.": "İşlemleri gerçekleştirmeden önizle ve açıkla.",
    "Point and label on screen; never clicks, types, or runs tools.": "Ekranda işaretle ve etiketle. Tıklama, yazma ve araç çalıştırma kapalıdır.",
    "Use files, terminal, settings, and app tools; blocks pointer and keyboard input.": "Dosyaları, terminali, ayarları ve uygulama araçlarını kullan. İşaretçi ve klavye girişi engellenir.",
    "Full visible pointer and keyboard control with confirmations.": "Onaylarla tam işaretçi ve klavye denetimi.",
    "Update available": "Güncelleme var",
    "Ready to install": "Kuruluma hazır",
    "Checking": "Denetleniyor",
    "Up to date": "Güncel",
    "Error": "Hata",
    "Source build": "Kaynak derlemesi",
    "Live off": "Canlı bağlantı kapalı",
    "Helper missing": "Yardımcı araç eksik",
    "Accessibility pending": "Erişilebilirlik bekleniyor",
    "Restart needed": "Yeniden başlatma gerekiyor",
    "Ready": "Hazır",
    " (optional)": " (isteğe bağlı)",
    " · saved": " · kaydedildi",
    "Show key": "Anahtarı göster",
    "Hide key": "Anahtarı gizle",
    "Copy key": "Anahtarı kopyala",
    "Remove saved key": "Kayıtlı anahtarı sil",
    "Clear field": "Alanı temizle",
    "No saved key found": "Kayıtlı anahtar bulunamadı",
    "Could not read the saved key": "Kayıtlı anahtar okunamadı",
    "No key to copy": "Kopyalanacak anahtar yok",
    "Key copied": "Anahtar kopyalandı",
    "Copied": "Kopyalandı",
    "Could not copy to clipboard": "Panoya kopyalanamadı",
    "Key removed": "Anahtar silindi",
    "Could not remove key": "Anahtar silinemedi",
    "Use local Ollama": "Yerel Ollama kullan",
    "Use Gemini Live": "Gemini Live kullan",
    "Use OpenAI Realtime": "OpenAI Realtime kullan",
    "Use OpenRouter": "OpenRouter kullan",
    "Use custom gateway": "Özel ağ geçidi kullan",
    "Detected, routing unavailable": "Algılandı, yönlendirme kullanılamıyor",
    "Could not apply provider preset.": "Sağlayıcı ayarları uygulanamadı.",
    "Checks complete": "Denetim tamamlandı",
    "Copy install command": "Kurulum komutunu kopyala",
    "Command copied": "Komut kopyalandı",
    "Install did not complete.": "Kurulum tamamlanamadı.",
    "Checks unavailable": "Denetlenemedi",
    "No live provider configured · add an API key": "Canlı bağlantı sağlayıcısı seçilmedi. API anahtarı ekleyin.",
    "Off": "Kapalı",
    "GigaAM v4 local": "Yerel GigaAM v4",
    "clean": "boş",
    "Focus bar": "Görev alanına git",
    "Voice pause/start": "Sesli komutu duraklat veya başlat",
    "Emergency stop": "Acil durdurma",
    "Settings unavailable": "Ayarlar kullanılamıyor",
    "Could not save": "Kaydedilemedi",
    "Saved": "Kaydedildi",
    "Save failed": "Kaydedilemedi",
    "Stop the live session before installing": "Kurulumdan önce canlı oturumu durdurun",
    "Restarting Chrome...": "Chrome yeniden başlatılıyor…",
    "Could not restart Chrome": "Chrome yeniden başlatılamadı",
    "Session cleared": "Oturum temizlendi",
    "Could not clear": "Oturum temizlenemedi",
    "Not checked yet.": "Henüz denetlenmedi.",
    "Update OpenDive through AccessiMind OS.": "OpenDive uygulamasını AccessiMind OS üzerinden güncelleyin.",
    "Running from source. Packaged builds check GitHub Releases automatically.": "Uygulama kaynak koddan çalışıyor. Paketlenmiş sürümler GitHub güncellemelerini otomatik denetler.",
    "Checking for updates...": "Güncellemeler denetleniyor…",
    "You are on the latest version.": "En güncel sürümü kullanıyorsunuz.",
    "Update downloaded. Install and restart to apply.": "Güncelleme indirildi. Uygulamak için kurup yeniden başlatın.",
    "Starting download...": "İndirme başlıyor…",
    "Keys are encrypted at rest with Electron safeStorage.": "Anahtarlar Electron safeStorage ile şifrelenerek saklanır.",
    "safeStorage selected the weak basic_text backend on Linux; keys are stored in a permission-restricted (0600) local file instead.": "Linux üzerinde safeStorage zayıf basic_text yöntemini seçti. Anahtarlar erişimi kısıtlı (0600) yerel bir dosyada tutulur.",
    "safeStorage is unavailable on this system; keys are stored in a permission-restricted (0600) local file.": "safeStorage kullanılamıyor. Anahtarlar erişimi kısıtlı (0600) yerel bir dosyada tutulur.",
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

  // Translate static labels before rendering any user values or provider data.
  if (tr) {
    document.documentElement.lang = "tr";
    document.title = "OpenDive Ayarları";
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const label = node.data.trim().replace(/\s+/g, " ");
      if (label && Object.hasOwn(translations, label)) {
        node.data = node.data.replace(node.data.trim(), local(label));
      }
    }
    for (const attr of ["title", "aria-label", "placeholder"]) {
      for (const element of document.querySelectorAll("[" + attr + "]")) {
        element.setAttribute(attr, local(element.getAttribute(attr)));
      }
    }
  }

  const $ = (id) => document.getElementById(id);
  const el = {
    activeLine: $("activeLine"),
    liveChip: $("liveChip"),
    glassRange: $("glassRange"),
    glassLabel: $("glassLabel"),
    voiceChip: $("voiceChip"),
    alwaysListen: $("alwaysListen"),
    voiceInput: $("voiceInput"),
    voiceAsr: $("voiceAsr"),
    captureInfo: $("captureInfo"),
    chromeA11yCard: $("chromeA11yCard"),
    chromeA11yChip: $("chromeA11yChip"),
    chromeA11yNote: $("chromeA11yNote"),
    chromeA11yFlag: $("chromeA11yFlag"),
    chromeA11yConfirm: $("chromeA11yConfirm"),
    chromeA11yEnable: $("chromeA11yEnable"),
    sessionMeta: $("sessionMeta"),
    historyCount: $("historyCount"),
    clearHistory: $("clearHistory"),
    shortcuts: $("shortcuts"),
    version: $("version"),
    versionFooter: $("versionFooter"),
    updateChip: $("updateChip"),
    updateMessage: $("updateMessage"),
    updateCheck: $("updateCheck"),
    updateDownload: $("updateDownload"),
    updateInstall: $("updateInstall"),
    updateProgress: $("updateProgress"),
    updateBar: $("updateBar"),
    saveNote: $("saveNote"),
    save: $("save"),
    close: $("close"),
    openOnboarding: $("openOnboarding"),
    actorProviderLabel: $("actorProviderLabel"),
    keyStorageNote: $("keyStorageNote"),
    discoveryNote: $("discoveryNote"),
    settingsPresets: $("settingsPresets"),
    settingsPresetDetail: $("settingsPresetDetail"),
    settingsPresetFields: $("settingsPresetFields"),
    settingsPresetCodex: $("settingsPresetCodex"),
    settingsPresetDesc: $("settingsPresetDesc"),
    settingsPresetError: $("settingsPresetError"),
    applyPreset: $("applyPreset"),
    controlModes: $("controlModes"),
    controlModeChip: $("controlModeChip"),
    controlModeNote: $("controlModeNote"),
    permChecks: $("permChecks"),
    permChip: $("permChip"),
    permRefresh: $("permRefresh"),
  };

  let alwaysListen = false;
  let saving = false;
  let currentSettings = null;
  let selectedPresetId = "gemini";
  let presetInitialized = false;
  let selectedControlMode = "drive";
  let controlModeEnvLocked = false;
  let controlModeEnv = "";

  function renderControlModes(modes) {
    if (!el.controlModes) return;
    const list = Array.isArray(modes) && modes.length
      ? modes
      : [
          { id: "dry-run", label: "Dry run", description: "Preview and explain actions without executing anything." },
          { id: "guide", label: "Guide", description: "Point and label on screen; never clicks, types, or runs tools." },
          { id: "background", label: "Background", description: "Use files, terminal, settings, and app tools; blocks pointer and keyboard input." },
          { id: "drive", label: "Drive", description: "Full visible pointer and keyboard control with confirmations." },
        ];
    const restore = el.controlModes.contains(document.activeElement);
    el.controlModes.replaceChildren();
    for (const mode of list) {
      const button = document.createElement("label");
      button.className = "mode-card";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "controlMode";
      radio.value = mode.id;
      radio.checked = mode.id === selectedControlMode;
      radio.disabled = controlModeEnvLocked;
      button.appendChild(radio);
      const name = document.createElement("span");
      name.className = "mode-name";
      name.textContent = local(mode.label);
      const desc = document.createElement("span");
      desc.className = "mode-desc";
      desc.textContent = local(mode.description);
      button.appendChild(name);
      button.appendChild(desc);
      radio.addEventListener("change", () => {
        if (controlModeEnvLocked || selectedControlMode === mode.id) return;
        selectedControlMode = mode.id;

        updateControlModeLabels(list);
      });
      el.controlModes.appendChild(button);
    }
    if (restore) el.controlModes.querySelector(":checked")?.focus();
    updateControlModeLabels(list);
  }

  function updateControlModeLabels(modes) {
    const active = modes.find((m) => m.id === selectedControlMode) || modes[modes.length - 1];
    if (el.controlModeChip) {
      el.controlModeChip.textContent = controlModeEnvLocked ? `${local(active.label)} ${t("(locked)", "(kilitli)")}` : local(active.label);
      el.controlModeChip.classList.toggle("off", !controlModeEnvLocked && selectedControlMode !== "drive");
    }
    if (el.controlModeNote) {
      if (controlModeEnvLocked) {
        el.controlModeNote.hidden = false;
        el.controlModeNote.textContent = tr ? "OPENDIVE_CONTROL_MODE veya OPENDIVE_DRY_RUN ortam değişkeniyle kilitlenen kip, " + local(active.label) : `Locked to ${local(active.label)} by OPENDIVE_CONTROL_MODE or OPENDIVE_DRY_RUN in the environment.`;
      } else {
        el.controlModeNote.hidden = true;
        el.controlModeNote.textContent = "";
      }
    }
  }

  function applyUpdateState(u) {
    if (!u) return;
    if (u.currentVersion) {
      el.version.textContent = u.currentVersion;
      if (el.versionFooter) el.versionFooter.textContent = u.currentVersion;
    }
    const status = u.status || "idle";
    el.updateChip.textContent =
      status === "available"
        ? local("Update available")
        : status === "downloading"
          ? `${u.percent || 0}%`
          : status === "downloaded"
            ? local("Ready to install")
            : status === "checking"
              ? local("Checking")
              : status === "not-available"
                ? local("Up to date")
                : status === "error"
                  ? local("Error")
                  : status === "unsupported"
                    ? local("Source build")
                    : local("Idle");
    el.updateChip.classList.toggle("off", !["available", "downloaded"].includes(status));
    el.updateMessage.textContent = local(u.message) || local("Check for a newer release from GitHub.");
    el.updateCheck.hidden = status === "downloading" || status === "downloaded";
    el.updateCheck.disabled = status === "checking" || status === "downloading";
    el.updateDownload.hidden = status !== "available";
    el.updateInstall.hidden = status !== "downloaded";
    const showProgress = status === "downloading" || status === "downloaded";
    el.updateProgress.hidden = !showProgress;
    el.updateBar.style.width = `${Math.max(0, Math.min(100, Number(u.percent) || 0))}%`;
  }

  function glassWord(level) {
    if (level <= 8) return local("Solid");
    if (level <= 35) return local("Soft");
    if (level <= 68) return local("Balanced");
    return local("Liquid glass");
  }

  function applyGlassLevel(level) {
    const n = Math.max(0, Math.min(100, Math.round(Number(level) || 0)));
    const t = n / 100;
    document.documentElement.style.setProperty("--surface-alpha", (0.97 - 0.43 * t).toFixed(3));
    document.documentElement.style.setProperty("--surface-blur", Math.round(t * 26) + "px");
    document.documentElement.style.setProperty("--surface-border", `rgba(255,255,255,${(0.14 + 0.12 * t).toFixed(2)})`);
    if (el.glassRange) el.glassRange.value = String(n);
    if (el.glassLabel) el.glassLabel.textContent = glassWord(n);
    el.glassRange.setAttribute("aria-valuetext", n + "% " + glassWord(n));
  }

  const providerLabel = (p) => {
    switch (p) {
      case "gemini":
        return "Gemini Live";
      case "openai":
        return "OpenAI Realtime";
      case "openrouter":
        return "OpenRouter realtime";
      default:
        return local("Live off");
    }
  };

  function applyChromeAccessibility(chrome) {
    if (!el.chromeA11yCard) return;
    const warning = chrome && chrome.warning ? String(chrome.warning) : "";
    const running = !!(chrome && chrome.running);
    const exposed = !!(chrome && chrome.exposed);
    const helperAvailable = !chrome || chrome.helperAvailable !== false;
    const forceFlag = !!(chrome && chrome.forceRendererAccessibility);
    el.chromeA11yCard.hidden = !warning;
    if (el.chromeA11yNote) el.chromeA11yNote.textContent = local(warning);
    if (el.chromeA11yChip) {
      el.chromeA11yChip.textContent = !helperAvailable
        ? local("Helper missing")
        : !exposed
          ? forceFlag
            ? local("Accessibility pending")
            : local("Restart needed")
          : local("Ready");
    }
    if (el.chromeA11yFlag) {
      el.chromeA11yFlag.textContent = running
        ? forceFlag
          ? local("Detected Chrome process flag: --force-renderer-accessibility is set.")
          : local("Detected Chrome process flag: --force-renderer-accessibility is not set.")
        : "";
    }
    if (el.chromeA11yConfirm) el.chromeA11yConfirm.hidden = !running || exposed || !helperAvailable;
    if (el.chromeA11yEnable) {
      el.chromeA11yEnable.hidden = !warning || !running || exposed || !helperAvailable;
    }
  }

  function settingsPreset(id) {
    return (currentSettings?.presets || []).find((p) => p.id === id) || null;
  }

  function presetHasExistingKey(preset) {
    if (!preset || !currentSettings) return false;
    const map = {
      gemini: "geminiKeySet",
      openai: "openaiKeySet",
      openrouter: "openrouterKeySet",
      compatible: "compatibleKeySet",
    };
    return Boolean(currentSettings[map[preset.id]]);
  }

  function setPresetError(text) {
    if (!el.settingsPresetError) return;
    el.settingsPresetError.hidden = !text;
    el.settingsPresetError.textContent = local(text) || "";
  }

  function renderSettingsPresetDetail() {
    if (!el.settingsPresetFields) return;
    const preset = settingsPreset(selectedPresetId);
    setPresetError("");
    el.settingsPresetFields.replaceChildren();
    el.settingsPresetCodex.hidden = true;
    if (!preset) {
      el.settingsPresetDetail.hidden = true;
      return;
    }
    el.settingsPresetDetail.hidden = false;
    const keyFieldMap = {
      gemini: "geminiApiKey",
      openai: "openaiApiKey",
      openrouter: "openrouterApiKey",
      compatible: "compatibleApiKey",
    };
    const keyField = keyFieldMap[preset.id] || "";
    const hasSavedKey = presetHasExistingKey(preset);
    const eyeIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z" fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="12" cy="12" r="2.6" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>';
    const eyeOffIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M3 3l18 18M10.6 6.1A9.6 9.6 0 0 1 12 6c6 0 9.5 6 9.5 6a16 16 0 0 1-3.1 3.7M6.2 7.8A16 16 0 0 0 2.5 12s3.5 6 9.5 6c1.2 0 2.3-.2 3.3-.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
    const copyIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><rect x="9" y="9" width="10" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15 5H7a2 2 0 0 0-2 2v9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
    const checkIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    const trashIcon = '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M4 7h16M9 7V5h6v2M7 7l1 12h8l1-12M10 11v5M14 11v5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    for (const field of preset.fields || []) {
      const label = document.createElement("div");
      label.className = "field";
      const title = document.createElement("label");
      title.textContent =
        local(field.label) +
        (field.required ? "" : local(" (optional)")) +
        (field.name === "apiKey" && hasSavedKey ? local(" · saved") : "");
      label.appendChild(title);
      const input = document.createElement("input");
      input.type = field.kind === "password" ? "password" : "text";
      input.id = title.htmlFor = "provider-" + field.name;
      input.required = !!field.required && !(field.name === "apiKey" && hasSavedKey);
      if (field.name === "apiKey") input.setAttribute("aria-describedby", "keyStorageNote");
      if (preset.id === "openai" && field.name === "apiKey") {
        input.setAttribute("aria-keyshortcuts","Control+S");
        input.setAttribute("aria-description", navigator.language.startsWith("tr")
          ? "Yeni anahtarı girin ve OpenAI Realtime kullanmak için Ctrl+S tuşlarına basın."
          : "Enter a new key and press Control S to use OpenAI Realtime.");
      }
      input.dataset.field = field.name;
      input.autocomplete = "off";
      input.spellcheck = false;
      let value = "";
      if (field.name === "baseURL") {
        value =
          currentSettings.actorProvider === preset.id && currentSettings.actorBaseURL
            ? currentSettings.actorBaseURL
            : preset.defaults?.baseURL || "";
      } else if (field.name === "model") {
        const discoveredOllama =
          preset.id === "ollama" && currentSettings?.discovery?.ollama?.detected
            ? currentSettings.discovery.ollama.suggestedModel || currentSettings.discovery.ollama.models?.[0] || ""
            : "";
        value =
          currentSettings.actorProvider === preset.id && currentSettings.actorModel
            ? currentSettings.actorModel
            : discoveredOllama || preset.defaults?.model || "";
      }
      input.value = value;
      if (field.name === "apiKey" && hasSavedKey) {
        input.placeholder = "••••••••••••";
      } else {
        input.placeholder = local(field.placeholder) || "";
      }
      if (field.name === "apiKey" && keyField) {
        const row = document.createElement("div");
        row.className = "key-row";
        row.appendChild(input);
        const tools = document.createElement("div");
        tools.className = "key-tools";
        const revealBtn = document.createElement("button");
        revealBtn.type = "button";
        revealBtn.className = "key-tool";
        revealBtn.title = local("Show key");
        revealBtn.setAttribute("aria-label", local("Show key"));
        revealBtn.innerHTML = eyeIcon;
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "key-tool";
        copyBtn.title = local("Copy key");
        copyBtn.setAttribute("aria-label", local("Copy key"));
        copyBtn.innerHTML = copyIcon;
        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "key-tool danger";
        removeBtn.title = hasSavedKey ? local("Remove saved key") : local("Clear field");
        removeBtn.setAttribute("aria-label", hasSavedKey ? local("Remove saved key") : local("Clear field"));
        removeBtn.innerHTML = trashIcon;
        revealBtn.addEventListener("click", async (e) => {
          e.preventDefault();
          if (input.type === "password") {
            if (!input.value.trim() && hasSavedKey) {
              try {
                const res = await window.opendive.keyReveal(keyField);
                if (!res || !res.ok) {
                  showNote(res?.error || local("No saved key found"));
                  return;
                }
                input.value = res.key;
                input.dataset.fromVault = "1";
              } catch {
                showNote(local("Could not read the saved key"));
                return;
              }
            }
            input.type = "text";
            revealBtn.innerHTML = eyeOffIcon;
            revealBtn.title = local("Hide key");
            revealBtn.setAttribute("aria-label", local("Hide key"));
          } else {
            if (input.dataset.fromVault === "1") {
              input.value = "";
              delete input.dataset.fromVault;
            }
            input.type = "password";
            input.placeholder = hasSavedKey ? "••••••••••••" : local(field.placeholder) || "";
            revealBtn.innerHTML = eyeIcon;
            revealBtn.title = local("Show key");
            revealBtn.setAttribute("aria-label", local("Show key"));
          }
        });
        input.addEventListener("input", () => {
          delete input.dataset.fromVault;
          if (input.type === "text") {
            revealBtn.innerHTML = eyeIcon;
            revealBtn.title = local("Show key");
            revealBtn.setAttribute("aria-label", local("Show key"));
            input.type = "password";
          }
        });
        copyBtn.addEventListener("click", async (e) => {
          e.preventDefault();
          let key = input.value.trim();
          if (!key && hasSavedKey) {
            try {
              const res = await window.opendive.keyReveal(keyField);
              if (res && res.ok) key = res.key;
            } catch {
              /* ignore */
            }
          }
          if (!key) {
            showNote(local("No key to copy"));
            return;
          }
          try {
            await window.opendive.copyText(key);
            showNote(local("Key copied"));
            copyBtn.innerHTML = checkIcon;
            copyBtn.title = local("Copied");
            setTimeout(() => {
              copyBtn.innerHTML = copyIcon;
              copyBtn.title = local("Copy key");
            }, 1500);
          } catch {
            showNote(local("Could not copy to clipboard"));
          }
        });
        removeBtn.addEventListener("click", async (e) => {
          e.preventDefault();
          if (!hasSavedKey) {
            input.value = "";
            delete input.dataset.fromVault;
            input.type = "password";
            revealBtn.innerHTML = eyeIcon;
            revealBtn.title = local("Show key");
            revealBtn.setAttribute("aria-label", local("Show key"));
            input.focus();
            return;
          }
          removeBtn.disabled = true;
          try {
            const res = await window.opendive.keyClear(keyField);
            if (res && res.ok) {
              currentSettings = res.settings;
              applyState(res.settings);
              el.settingsPresetFields.querySelector("input[data-field=apiKey]")?.focus();
              showNote(local("Key removed"));
            } else if (res && !res.cancelled) {
              showNote(res.error || local("Could not remove key"));
            }
          } catch {
            showNote(local("Could not remove key"));
          } finally {
            removeBtn.disabled = false;
          }
        });
        tools.appendChild(revealBtn);
        tools.appendChild(copyBtn);
        tools.appendChild(removeBtn);
        row.appendChild(tools);
        label.appendChild(row);
      } else {
        label.appendChild(input);
      }
      el.settingsPresetFields.appendChild(label);
    }
    if (el.settingsPresetDesc) el.settingsPresetDesc.textContent = (tr && descriptions[preset.id]) || preset.description || "";
    if (preset.id === "codex") {
      el.settingsPresetCodex.hidden = false;
      el.settingsPresetCodex.textContent = tr ? codexHint(currentSettings?.codex) : currentSettings?.codex?.hint || "Codex CLI detection unavailable.";
      el.applyPreset.disabled = true;
      el.applyPreset.textContent = local("Not available in-app");
    } else {
      el.applyPreset.disabled = false;
      el.applyPreset.textContent =
        preset.id === "ollama"
          ? local("Use local Ollama")
          : preset.id === "gemini"
            ? local("Use Gemini Live")
            : preset.id === "openai"
              ? local("Use OpenAI Realtime")
              : preset.id === "openrouter"
                ? local("Use OpenRouter")
                : local("Use custom gateway");
    }
  }

  function renderSettingsPresets() {
    if (!el.settingsPresets) return;
    el.settingsPresets.replaceChildren();
    const ids = ["gemini", "openai", "openrouter", "ollama", "compatible", "codex"];
    for (const id of ids) {
      const preset = settingsPreset(id);
      if (!preset) continue;
      const button = document.createElement("label");
      button.className = "preset" + (preset.kind === "unavailable" ? " unavailable" : "");
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "provider";
      radio.value = id;
      radio.checked = id === selectedPresetId;
      button.appendChild(radio);
      const label = document.createElement("span");
      label.className = "preset-label";
      label.textContent = local(preset.label);
      const meta = document.createElement("span");
      meta.className = "preset-meta";
      meta.textContent =
        preset.id === "codex" && currentSettings?.codex?.installed ? local("Detected, routing unavailable") : local(preset.meta);
      button.appendChild(label);
      button.appendChild(meta);
      radio.addEventListener("change", () => {
        selectedPresetId = id;
        renderSettingsPresetDetail();
      });
      el.settingsPresets.appendChild(button);
    }
  }

  async function applySettingsPreset(general = {}) {
    const preset = settingsPreset(selectedPresetId);
    if (!preset || preset.id === "codex") {
      setPresetError(tr ? codexHint(currentSettings?.codex) : currentSettings?.codex?.hint || "Codex CLI routing is not available in this build.");
      return;
    }
    const patch = { ...general, preset: preset.id };
    for (const input of el.settingsPresetFields.querySelectorAll("input[data-field]")) {
      if (input.required && !input.value.trim()) {
        setPresetError(tr ? input.labels[0].textContent + " alanını doldurun." : "Enter " + input.labels[0].textContent + " before applying this provider.");
        input.setAttribute("aria-invalid", "true");
        input.setAttribute("aria-describedby", "settingsPresetError");
        input.addEventListener("input", () => {
          input.removeAttribute("aria-invalid");
          input.removeAttribute("aria-describedby");
          if (input.dataset.field === "apiKey") input.setAttribute("aria-describedby", "keyStorageNote");
          setPresetError("");
        }, { once: true });
        input.focus();
        return;
      }
      const name = input.dataset.field;
      const value = String(input.value || "").trim();
      if (name === "apiKey") {
        if (value) patch.apiKey = value;
      } else if (value) {
        patch[name] = value;
      }
    }
    if (preset.defaults?.baseURL && !patch.baseURL) patch.baseURL = preset.defaults.baseURL;
    if (preset.defaults?.model && !patch.model) patch.model = preset.defaults.model;
    if (el.applyPreset.hasAttribute("aria-disabled")) return;
    el.applyPreset.setAttribute("aria-disabled", "true");
    try {
      const res = await window.opendive.saveSettings(patch);
      if (!res || res.ok === false) {
        setPresetError(res?.error || local("Could not apply provider preset."));
        return;
      }
      currentSettings = res.settings;
      applyState(res.settings);
      renderSettingsPresets();
      renderSettingsPresetDetail();
      const turkish = navigator.language.startsWith("tr");
      const note = preset.id === "openai" && res.settings.liveProvider === "openai"
        ? (turkish ? "OpenAI Realtime seçildi. Escape ile görev alanına dönün." : "OpenAI Realtime selected. Press Escape to return to the task.")
        : (turkish ? "Sağlayıcı kaydedildi." : "Provider saved");
      if (document.activeElement === document.body) el.applyPreset.focus();
      showNote(note);
      return true;
    } catch (err) {
      setPresetError(err instanceof Error ? err.message : local("Could not apply provider preset."));
    } finally {
      el.applyPreset.removeAttribute("aria-disabled");
      if (!el.settingsPresetError.hidden) el.settingsPresetError.focus();
    }
  }

  const ICONS = {
    copy: '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><rect x="9" y="9" width="10" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15 5H7a2 2 0 0 0-2 2v9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    check: '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    install: '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M12 4v11m0 0l-4-4m4 4l4-4M5 19h14" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  function renderPermChecks(data) {
    if (!el.permChecks) return;
    const checks = data?.checks || [];
    if (el.permChip) {
      const summary = data?.summary;
      el.permChip.textContent = tr && summary
        ? [summary.ok + " hazır", summary.warn + " uyarı", summary.fail + " hata"].join(", ")
        : summary?.label || local("Checks complete");
      el.permChip.classList.toggle("off", !data?.summary?.ready);
    }
    el.permChecks.replaceChildren();
    for (const check of checks) {
      const row = document.createElement("div");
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
        note.textContent = tr ? "Sisteme kur (" + check.install.label + ") " : `Install for this system (${check.install.label}): `;
        actions.appendChild(note);
        const cmd = document.createElement("code");
        cmd.className = "install-cmd";
        cmd.textContent = check.install.command;
        actions.appendChild(cmd);
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "btn ghost small icon-only";
        copyBtn.title = local("Copy install command");
        copyBtn.setAttribute("aria-label", local("Copy install command"));
        copyBtn.innerHTML = ICONS.copy;
        copyBtn.addEventListener("click", async () => {
          try {
            await window.opendive.copyText(check.install.command);
            showNote(local("Command copied"));
            copyBtn.innerHTML = ICONS.check;
            copyBtn.title = local("Copied");
            setTimeout(() => {
              copyBtn.innerHTML = ICONS.copy;
              copyBtn.title = local("Copy install command");
            }, 1500);
          } catch {
            showNote(local("Could not copy to clipboard"));
          }
        });
        actions.appendChild(copyBtn);
        if (check.install.canAutoInstall) {
          const installBtn = document.createElement("button");
          installBtn.type = "button";
          installBtn.className = "btn small icon-only";
          installBtn.title = tr ? check.install.label + " ile yükle" : `Install with ${check.install.label}`;
          installBtn.setAttribute("aria-label", tr ? check.install.label + " ile yükle" : `Install with ${check.install.label}`);
          installBtn.innerHTML = ICONS.install;
          installBtn.addEventListener("click", async () => {
            if (installBtn.disabled) return;
            installBtn.disabled = true;
            copyBtn.disabled = true;
            installBtn.textContent = "...";
            try {
              const res = await window.opendive.installDependency(check.id);
              if (res && res.ok) {
                showNote(local(check.label) + t(" installed.", " yüklendi."));
                if (res.checks) renderPermChecks({ checks: res.checks, summary: res.summary });
                else await loadPermChecks();
                return;
              }
              showNote((res && res.error) || local("Install did not complete."));
              if (res && res.command) {
                try {
                  await window.opendive.copyText(res.command);
                } catch {
                  /* ignore */
                }
              }
            } catch (err) {
              showNote(err instanceof Error ? err.message : local("Install did not complete."));
            } finally {
              installBtn.disabled = false;
              copyBtn.disabled = false;
              installBtn.innerHTML = ICONS.install;
            }
          });
          actions.appendChild(installBtn);
        }
        body.appendChild(actions);
      }
      row.appendChild(dot);
      row.appendChild(body);
      el.permChecks.appendChild(row);
    }
  }

  async function loadPermChecks() {
    if (!el.permChecks) return;
    if (el.permRefresh) {
      if (el.permRefresh.hasAttribute("aria-disabled")) return;
      el.permRefresh.setAttribute("aria-disabled", "true");
      el.permRefresh.textContent = local("Checking...");
    }
    try {
      renderPermChecks(await window.opendive.onboardingChecks());
    } catch {
      if (el.permChip) el.permChip.textContent = local("Checks unavailable");
    } finally {
      if (el.permRefresh) {
        el.permRefresh.removeAttribute("aria-disabled");
        el.permRefresh.textContent = local("Refresh checks");
      }
    }
  }

  function applyState(s) {
    if (!s) return;
    currentSettings = s;
    if (!presetInitialized) {
      presetInitialized = true;
      const livePref = s.liveConfigured ? s.liveProvider : "";
      if (["gemini", "openai", "openrouter"].includes(livePref)) selectedPresetId = livePref;
      else if (s.actorProvider === "ollama" || s.actorProvider === "compatible") selectedPresetId = s.actorProvider;
      else if (s.offlineDemo) selectedPresetId = "gemini";
      else selectedPresetId = s.liveProviderPreference && ["gemini", "openai", "openrouter"].includes(s.liveProviderPreference) ? s.liveProviderPreference : "gemini";
    }
    renderSettingsPresets();
    renderSettingsPresetDetail();
    selectedControlMode = s.controlMode || "drive";
    controlModeEnvLocked = !!s.controlModeEnvLocked;
    controlModeEnv = s.controlModeEnv || "";
    renderControlModes(s.controlModes);
    if (el.actorProviderLabel) {
      el.actorProviderLabel.textContent = tr
        ? "Planlayıcı, " + (s.actorProvider || "yok") + (s.actorConfigured ? "" : " (yapılandırılmadı)") + (s.offlineDemo ? " · çevrimdışı deneme" : "")
        : `planner: ${s.actorProvider || "none"}${s.actorConfigured ? "" : " (not configured)"}${s.offlineDemo ? " · offline demo" : ""}`;
    }
    if (el.keyStorageNote) {
      el.keyStorageNote.textContent = s.keyStorage?.sessionOnly
        ? (navigator.language.startsWith("tr") ? "API anahtarları yalnızca bu oturumda tutulur." : "Keys are kept in memory for this session only.")
        : s.keyStorage?.encrypted
        ? local("Keys are encrypted at rest with Electron safeStorage.")
        : s.keyStorage?.weakBackend
          ? local("safeStorage selected the weak basic_text backend on Linux; keys are stored in a permission-restricted (0600) local file instead.")
          : local("safeStorage is unavailable on this system; keys are stored in a permission-restricted (0600) local file.");
    }
    if (el.discoveryNote) {
      const parts = [];
      const ollama = s.discovery?.ollama;
      if (ollama?.detected) {
        const models = (ollama.models || []).slice(0, 3).join(", ");
        parts.push(
          `${t("Ollama detected on localhost", "Yerel Ollama algılandı")}${models ? ": " + models : ""}${ollama.suggestedModel ? t(" (suggested model: ", " (önerilen model, ") + ollama.suggestedModel + ")" : ""}`,
        );
      }
      const hints = (s.discovery?.envHints || []).filter((h) => h.configured).map((h) => h.label);
      if (hints.length) parts.push(`${t("Environment provides: ", "Ortam değişkenleri, ")}${hints.join(", ")}`);
      el.discoveryNote.hidden = parts.length === 0;
      el.discoveryNote.textContent = parts.join(". ");
    }
    el.version.textContent = s.version || "0.2.1";
    if (el.versionFooter) el.versionFooter.textContent = s.version || "0.2.1";
    if (s.update) applyUpdateState(s.update);
    applyGlassLevel(s.glassLevel ?? 35);
    el.activeLine.textContent = s.liveConfigured
      ? `${providerLabel(s.liveProvider)} · ${s.liveModel}`
      : local("No live provider configured · add an API key");
    el.liveChip.textContent = s.liveConfigured ? providerLabel(s.liveProvider) : local("Off");
    el.liveChip.classList.toggle("off", !s.liveConfigured);
    el.voiceChip.textContent = s.voiceConfigured ? local("Ready") : local("Off");
    el.voiceChip.classList.toggle("off", !s.voiceConfigured);
    const whisperShort = String(s.whisperModel || "")
      .replace(/^ggml-/, "")
      .replace(/\.bin$/, "");
    const asr =
      s.voiceAsrProvider === "gigaam"
        ? local("GigaAM v4 local")
        : s.voiceAsrProvider === "whisper"
        ? `${t("Local Whisper", "Yerel Whisper")}${whisperShort ? " - " + whisperShort : ""}`
        : s.voiceAsrProvider === "deepseek"
          ? "DeepSeek ASR"
          : s.voiceAsrProvider === "nim"
            ? "NVIDIA NIM"
            : local("Off");
    el.voiceAsr.textContent = asr;
    el.voiceAsr.title = asr;
    el.captureInfo.textContent = `${s.capture.width}x${s.capture.height} @ ${s.capture.fps} ${t("fps · exact desktop resolution", "kare/sn · masaüstünün özgün çözünürlüğü")}`;
    el.voiceInput.value = s.voiceInput || "default";
    alwaysListen = !!s.alwaysListen;
    el.alwaysListen.setAttribute("aria-checked", alwaysListen ? "true" : "false");
    el.historyCount.textContent = `${s.historyCount || 0} ${tr ? "kayıt" : Number(s.historyCount) === 1 ? "entry" : "entries"}`;
    if (s.historySince) {
      try {
        el.sessionMeta.textContent = t("since ", "Başlangıç ") + new Date(Number(s.historySince)).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      } catch {
        el.sessionMeta.textContent = "";
      }
    } else {
      el.sessionMeta.textContent = local("clean");
    }
    applyChromeAccessibility(s.chromeAccessibility);
    el.shortcuts.replaceChildren();
    const entries = [
      [local("Focus bar"), s.shortcuts?.focus],
      [local("Voice pause/start"), s.shortcuts?.voice],
      [local("Emergency stop"), s.shortcuts?.stop],
    ];
    for (const [label, key] of entries) {
      const span = document.createElement("span");
      const b = document.createElement("b");
      b.textContent = label + ": ";
      span.appendChild(b);
      span.appendChild(document.createTextNode(key || ""));
      el.shortcuts.appendChild(span);
    }
  }

  async function refresh() {
    try {
      const s = await window.opendive.settings();
      applyState(s);
    } catch {
      el.activeLine.textContent = local("Settings unavailable");
    }
  }

  function showNote(text) {
    el.saveNote.textContent = local(text);
    el.saveNote.classList.add("show");

  }

  function hasPendingKeys() {
    const field = el.settingsPresetFields.querySelector("input[data-field=apiKey]");
    return Boolean(field && field.value.trim() && !field.dataset.fromVault);
  }

  async function save() {
    if (saving) return false;
    const patch = {
      alwaysListen,
      voiceInput: el.voiceInput.value.trim() || "default",
      glassLevel: Number(el.glassRange.value) || 0,
      controlMode: selectedControlMode,
    };
    saving = true;
    el.save.setAttribute("aria-disabled", "true");
    try {
      if (hasPendingKeys()) return Boolean(await applySettingsPreset(patch));
      const res = await window.opendive.saveSettings(patch);
      if (!res || res.ok === false) throw new Error(res?.error || local("Could not save"));
      applyState(res.settings);
      showNote(local("Saved"));
      return true;
    } catch (err) {
      showNote(err instanceof Error ? err.message : local("Save failed"));
      return false;
    } finally {
      saving = false;
      el.save.removeAttribute("aria-disabled");
    }
  }

  async function closePanel() {
    if (hasPendingKeys() && !window.confirm(navigator.language.startsWith("tr")
        ? "Girilen anahtar henüz uygulanmadı. Kaydetmeden çıkılsın mı? Kaydetmek için İptal ve ardından Ctrl+S tuşlarına basın."
        : "The key has not been applied. Discard it? To save it, cancel and press Control S.")) return;
    window.opendive.closeSettings();
  }

  el.glassRange.addEventListener("input", () => {
    const level = Number(el.glassRange.value) || 0;
    document.documentElement.style.setProperty("--surface-alpha", (0.97 - 0.43 * (level / 100)).toFixed(3));
    document.documentElement.style.setProperty("--surface-blur", Math.round((level / 100) * 26) + "px");
    document.documentElement.style.setProperty("--surface-border", `rgba(255,255,255,${(0.14 + 0.12 * (level / 100)).toFixed(2)})`);
    el.glassLabel.textContent = glassWord(level);
    el.glassRange.setAttribute("aria-valuetext", level + "% " + glassWord(level));
    window.opendive.saveSettings({ glassLevel: level }).catch(() => {});
  });
  window.opendive.onEvent((ev) => {
    if (!ev) return;
    if (ev.type === "appearance" && typeof ev.glassLevel === "number") applyGlassLevel(ev.glassLevel);
    if (ev.type === "update") applyUpdateState(ev);
    if (ev.type === "chrome-accessibility") applyChromeAccessibility(ev.chromeAccessibility);
    if (ev.type === "control-mode" && ev.mode) {
      selectedControlMode = ev.mode;
      renderControlModes(currentSettings?.controlModes);
    }
  });
  el.save.addEventListener("click", () => void save());
  el.updateCheck.addEventListener("click", async () => {
    el.updateCheck.disabled = true;
    try {
      applyUpdateState(await window.opendive.checkForUpdates());
    } catch (err) {
      applyUpdateState({ status: "error", message: String(err instanceof Error ? err.message : err) });
    }
  });
  el.updateDownload.addEventListener("click", async () => {
    el.updateDownload.disabled = true;
    try {
      applyUpdateState(await window.opendive.downloadUpdate());
    } finally {
      el.updateDownload.disabled = false;
    }
  });
  el.updateInstall.addEventListener("click", async () => {
    const ok = await window.opendive.installUpdate();
    if (ok === false) showNote(local("Stop the live session before installing"));
  });
  el.alwaysListen.addEventListener("click", () => {
    alwaysListen = !alwaysListen;
    el.alwaysListen.setAttribute("aria-checked", alwaysListen ? "true" : "false");
  });
  el.permRefresh?.addEventListener("click", () => void loadPermChecks());
  el.applyPreset?.addEventListener("click", () => void applySettingsPreset());
  el.chromeA11yEnable?.addEventListener("click", async () => {
    if (!el.chromeA11yEnable || el.chromeA11yEnable.disabled) return;
    el.chromeA11yEnable.disabled = true;
    el.chromeA11yEnable.textContent = local("Restarting Chrome...");
    try {
      const res = await window.opendive.enableChromeAccessibility();
      if (res && res.chromeAccessibility) applyChromeAccessibility(res.chromeAccessibility);
      if (res && res.message) showNote(res.message);
    } catch (err) {
      showNote(err instanceof Error ? err.message : local("Could not restart Chrome"));
    } finally {
      el.chromeA11yEnable.disabled = false;
      el.chromeA11yEnable.textContent = local("Enable Chrome accessibility");
    }
  });
  el.clearHistory.addEventListener("click", async () => {
    try {
      const res = await window.opendive.clearHistory();
      if (res?.settings) applyState(res.settings);
      showNote(local("Session cleared"));
    } catch {
      showNote(local("Could not clear"));
    }
  });
  el.close.addEventListener("click", () => void closePanel());
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") void closePanel();
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      void save();
    }
  });
  if (el.voiceInput) {
    el.voiceInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        void save();
      }
    });
  }
  void refresh();
  void loadPermChecks();
  void window.opendive
    .updateState()
    .then((u) => applyUpdateState(u))
    .catch(() => {});
})();

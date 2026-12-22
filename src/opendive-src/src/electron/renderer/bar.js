/* Opendive dynamic-island control bar (no Node access; uses preload bridge). */
(() => {
  const $ = (id) => document.getElementById(id);
  const tr = navigator.language.startsWith("tr");
  const report = $("taskReport");
  let taskFailed = false;
  let lastSummary = "";
  const copyResult = $("copyResult");
  const copyFeedback = $("copyFeedback");
  let resultText = "";
  let copying = false;

  function setCopyTarget(text) {
    resultText = text;
    copyResult.setAttribute("aria-disabled", String(!text || copying));
    copyFeedback.textContent = "";
  }

  async function copyLatestResult() {
    if (copying || confirmBox.open) return;
    if (!resultText) {
      copyFeedback.textContent = tr ? "Kopyalanacak sonuç yok." : "No result to copy.";
      return;
    }
    const text = resultText;
    copying = true;
    copyResult.setAttribute("aria-disabled", "true");
    copyFeedback.textContent = tr ? "Kopyalanıyor…" : "Copying…";
    let verified = false;
    try {
      verified = (await window.opendive.copyText(text))?.ok === true;
    } catch {
      // Clipboard failures must not expose IPC details or clipboard contents.
    } finally {
      copying = false;
      copyResult.setAttribute("aria-disabled", String(!resultText));
      if (text === resultText) {
        copyFeedback.textContent = verified
          ? (tr ? "Sonuç Linux panosuna kopyalandı ve doğrulandı." : "Result copied to the Linux clipboard and verified.")
          : (tr ? "Linux panosuna kopyalama doğrulanamadı. Yeniden deneyin." : "OpenDive could not verify the Linux clipboard. Try again.");
      }
    }
  }
  copyResult.addEventListener("click", copyLatestResult);

  function reportTask(text, final = false) {
    setCopyTarget(final ? text : "");
    report.textContent = text;
    report.setAttribute("aria-label", text);
    scheduleLayout();
  }
  // Report the validation category without repeating model text in speech or the clipboard.
  function failureMessage(reason) {
    const field = /"(x|y|from_x|from_y|to_x|to_y)" (?:is required|must be a finite number)/i.exec(reason);
    if (field) {
      const [nameTr, nameEn] = {
        x: ["yatay konumu", "horizontal position"],
        y: ["dikey konumu", "vertical position"],
        from_x: ["sürükleme başlangıcını", "drag start"],
        from_y: ["sürükleme başlangıcını", "drag start"],
        to_x: ["sürükleme bitişini", "drag end"],
        to_y: ["sürükleme bitişini", "drag end"],
      }[field[1].toLowerCase()];
      return tr ? "Model " + nameTr + " belirleyemedi. Hedefi daha açık tarif edin."
                : "The model could not specify the " + nameEn + ". Describe the target more precisely.";
    }
    if (/needs both x and y/i.test(reason))
      return tr ? "Model kaydırma konumunu eksik verdi." : "The model provided an incomplete scroll position.";
    if (/missing (?:required field )?"?action/i.test(reason))
      return tr ? "Model işlem türünü belirtmedi." : "The model did not specify an action type.";
    if (/"(?:text|target|keys|summary|button)" (?:must|is required|entries)/i.test(reason))
      return tr ? "Modelin verdiği işlem bilgileri eksik veya geçersiz." : "The model supplied incomplete or invalid action details.";
    if (/no usable computer_action/i.test(reason))
      return tr ? "Model uygulanabilir bir komut üretmedi." : "The model returned no usable command.";
    if (/not valid JSON|failed validation/i.test(reason))
      return tr ? "Modelin komutu okunamadı." : "The model returned an unreadable command.";
    if (/timeout|timed out/i.test(reason))
      return tr ? "Model yanıtı zaman aşımına uğradı." : "Model response timed out.";
    if (/connection|ECONN/i.test(reason))
      return tr ? "Model bağlantısını kontrol edin." : "Check the model connection.";
    return tr ? "Ayrıntılar durum satırında." : "See the status line for details.";
  }
  function reportFailure(reason, steps) {
    taskFailed = true;
    const message = failureMessage(reason);
    const count = Number.isInteger(steps) ? (tr ? " Adım sayısı " : " Steps ") + steps + "." : "";
    reportTask((tr ? "Görev başarısız. " : "Task failed. ") + message + count, true);
  }
  const taskError = $("taskError");
  const shell = $("shell");
  const island = $("island");
  const prompt = $("prompt");
  const startBtn = $("start");
  const stopBtn = $("stop");
  const micBtn = $("mic");
  const quitBtn = $("quit");
  const settingsBtn = $("settings");
  const statusEl = $("status");
  const metaEl = $("meta");
  const dot = $("dot");
  const orb = $("orb");
  const confirmBox = $("confirm");
  const tools = $("toolsDialog");
  const filter = $("toolFilter");
  const toolList = $("toolList");
  const toolStatus = $("toolsStatus");
  const openTool = $("openTool");
  let toolsVersion = 0;
  let toolsOrigin = null;
  let catalog = [];
  let opening = false;

  if (tr) {
    $("systemTools").textContent = "Sistem araçları (F7)";
    $("toolsTitle").textContent = "Sistem araçları";
    $("toolFilterLabel").textContent = "Araç ara";
    $("toolListLabel").textContent = "Araçlar";
    $("toolsHelp").textContent = "Tab ile listeye geçin. Oklarla seçin, Enter ile açın. F7 veya Escape ile geri dönün.";
    openTool.textContent = "Aç";
    $("closeTools").textContent = "Kapat";
  }

  function searchKey(text) {
    return text.toLocaleLowerCase(tr ? "tr" : "en").normalize("NFD").replace(/\p{M}/gu, "").replace(/ı/g, "i");
  }

  function listTools() {
    const words = searchKey(filter.value).trim().split(/\s+/);
    const options = catalog.filter(item => words.every(word => item.key.includes(word)))
      .map(item => new Option(item.label, item.id));
    toolList.replaceChildren(...options);
    toolList.selectedIndex = options.length ? 0 : -1;
    toolList.scrollTop = 0;
    openTool.disabled = !options.length || opening;
    toolStatus.textContent = options.length
      ? (tr ? "Sonuç sayısı " : "Results ") + options.length + ". " + options[0].text
      : (tr ? "Araç bulunamadı." : "No tools found.");
  }

  async function showTools() {
    if (tools.open || confirmBox.open) return;
    const version = ++toolsVersion;
    catalog = [];
    filter.value = "";
    toolList.replaceChildren();
    openTool.disabled = true;
    toolStatus.textContent = tr ? "Araçlar yükleniyor." : "Loading tools.";
    toolsOrigin = document.activeElement;
    tools.showModal();
    filter.focus();
    applyExpanded();
    try {
      const items = await window.opendive.systemTools();
      if (!tools.open || version !== toolsVersion) return;
      catalog = items.map(({id, name, group}) => {
        const label = group ? name + " — " + group : name;
        return {id, label, key:searchKey(label)};
      });
      listTools();
    } catch {
      if (tools.open && version === toolsVersion) toolStatus.textContent = tr
        ? "Liste yüklenemedi. Kapatıp F7 ile yeniden deneyin."
        : "Could not load tools. Close and press F7 to try again.";
    }
  }

  async function launchTool() {
    if (opening || openTool.disabled || toolList.selectedIndex < 0) return;
    const version = toolsVersion;
    opening = true;
    openTool.disabled = true;
    toolStatus.textContent = tr ? "Açılıyor." : "Opening.";
    const failure = tr ? "Araç açılamadı. Yeniden deneyin." : "Could not open tool. Try again.";
    try {
      const result = await window.opendive.openTool(toolList.value);
      if (!tools.open || version !== toolsVersion) return;
      if (!result.ok) {
        toolStatus.textContent = result.message || failure;
        toolList.focus();
        return;
      }
      tools.close();
      reportTask(result.message || (tr ? "Açma isteği gönderildi." : "Launch requested."), true);
    } catch {
      if (tools.open && version === toolsVersion) {
        toolStatus.textContent = failure;
        toolList.focus();
      }
    } finally {
      opening = false;
      openTool.disabled = toolList.selectedIndex < 0;
    }
  }

  $("systemTools").addEventListener("click", showTools);
  $("closeTools").addEventListener("click", () => tools.close());
  tools.addEventListener("close", applyExpanded);
  filter.addEventListener("input", listTools);
  toolList.addEventListener("dblclick", launchTool);
  openTool.addEventListener("click", launchTool);
  tools.addEventListener("keydown", event => {
    if ((event.key === "Escape" || (event.key === "F7" && !event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey)) && !event.isComposing && !event.repeat) {
      event.preventDefault();
      event.stopPropagation();
      tools.close();
      if (toolsOrigin instanceof HTMLElement && toolsOrigin !== document.body && !toolsOrigin.disabled) toolsOrigin.focus();
      else focusTask();
      return;
    }
    if (event.key === "Enter" && !event.isComposing && (event.target === filter || event.target === toolList)) {
      event.preventDefault();
      if (!event.repeat) void launchTool();
    }
  });
  const confirmQ = $("confirmQ");
  const confirmPreview = $("confirmPreview");
  const confirmPreviewImg = $("confirmPreviewImg");
  const confirmPreviewHighlight = $("confirmPreviewHighlight");
  const confirmPreviewLabel = $("confirmPreviewLabel");
  const approveBtn = $("approve");
  const denyBtn = $("deny");
  const toast = $("toast");
  const historyPanel = $("historyPanel");
  const historyList = $("historyList");
  const historyEmpty = $("historyEmpty");

  const COLLAPSED_WIDTH = 214;
  const EXPANDED_WIDTH = 620;
  const SHELL_PAD = 10;

  let running = false;
  let info = null;
  let chromeAccessibility = null;
  let confirmId = null;

  let layoutTimer = null;
  let hovered = false;
  let focusInside = false;
  let collapseTimer = 0;
  let resizeGuardUntil = 0;
  let rendererMicStream = null;
  let rendererAudioCtx = null;
  let rendererProcessor = null;
  let rendererWorkletNode = null;
  let rendererSource = null;
  let rendererGain = null;

  function postResampled(buffer) {
    const input = new Int16Array(buffer);
    if (rendererAudioCtx && Math.abs(rendererAudioCtx.sampleRate - 16000) < 1) {
      window.opendive.audioChunk(input.buffer);
      return;
    }
    const ratio = (rendererAudioCtx ? rendererAudioCtx.sampleRate : 16000) / 16000;
    const outLen = Math.max(1, Math.round(input.length / ratio));
    const out = new Int16Array(outLen);
    for (let i = 0; i < outLen; i += 1) {
      out[i] = input[Math.min(input.length - 1, Math.round(i * ratio))];
    }
    window.opendive.audioChunk(out.buffer);
  }

  async function startRendererMic() {
    if (rendererAudioCtx || !navigator.mediaDevices?.getUserMedia) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
      let ctx;
      try {
        ctx = new AudioContext({ sampleRate: 16000 });
      } catch {
        ctx = new AudioContext();
      }
      const source = ctx.createMediaStreamSource(stream);
      const gain = ctx.createGain();
      gain.gain.value = 0;
      let processor = null;
      let workletNode = null;
      let usedWorklet = false;
      if (ctx.audioWorklet && typeof AudioWorkletNode !== "undefined") {
        try {
          await ctx.audioWorklet.addModule("mic-worklet.js");
          workletNode = new AudioWorkletNode(ctx, "opendive-mic");
          workletNode.port.onmessage = (event) => {
            if (rendererAudioCtx) postResampled(event.data);
          };
          source.connect(workletNode);
          workletNode.connect(gain);
          usedWorklet = true;
        } catch {
          usedWorklet = false;
        }
      }
      if (!usedWorklet) {
        processor = ctx.createScriptProcessor(1024, 1, 1);
        const ratio = ctx.sampleRate / 16000;
        processor.onaudioprocess = (event) => {
          if (!rendererAudioCtx) return;
          const input = event.inputBuffer.getChannelData(0);
          const outLen = Math.max(1, Math.round(input.length / ratio));
          const pcm = new Int16Array(outLen);
          for (let i = 0; i < outLen; i += 1) {
            const idx = Math.min(input.length - 1, Math.round(i * ratio));
            const s = Math.max(-1, Math.min(1, input[idx]));
            pcm[i] = s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff);
          }
          window.opendive.audioChunk(pcm.buffer);
        };
        source.connect(processor);
        processor.connect(gain);
      }
      gain.connect(ctx.destination);
      await ctx.resume();
      rendererMicStream = stream;
      rendererAudioCtx = ctx;
      rendererProcessor = processor;
      rendererWorkletNode = workletNode;
      rendererSource = source;
      rendererGain = gain;
    } catch (err) {
      const name = err && typeof err === "object" && "name" in err ? String(err.name) : "";
      const message =
        name === "NotAllowedError" || name === "PermissionDeniedError" || name === "NotFoundError"
          ? "Microphone permission denied or no microphone found. Allow microphone access in system privacy settings and restart Opendive."
          : err instanceof Error
            ? err.message
            : String(err);
      console.error("[bar] mic", message);
      window.opendive.audioError?.(message);
    }
  }

  function stopRendererMic() {
    try {
      if (rendererWorkletNode) rendererWorkletNode.port.onmessage = null;
      rendererProcessor?.disconnect();
      rendererWorkletNode?.disconnect();
      rendererSource?.disconnect();
      rendererGain?.disconnect();
      rendererAudioCtx?.close();
      rendererMicStream?.getTracks().forEach((track) => track.stop());
    } catch {
      /* ignore */
    }
    rendererMicStream = null;
    rendererAudioCtx = null;
    rendererProcessor = null;
    rendererWorkletNode = null;
    rendererSource = null;
    rendererGain = null;
  }

  const statusTranslations = {
    "Chrome is running but does not expose Linux accessibility (AT-SPI). Start Chrome with --force-renderer-accessibility or enable accessibility at chrome://accessibility; Opendive will not restart Chrome automatically.": "Chrome çalışıyor ancak AT-SPI kullanılamıyor. --force-renderer-accessibility ile başlatın veya chrome://accessibility üzerinden etkinleştirin. OpenDive kendiliğinden yeniden başlatmaz.",
    "Chrome is running, but the Linux AT-SPI helper could not run, so accessibility could not be verified. Install python3-gi and gir1.2-atspi-2.0, then check Settings again; Opendive will not restart Chrome automatically.": "Chrome erişilebilirliği doğrulanamadı. python3-gi ve gir1.2-atspi-2.0 paketlerini kurup Ayarlar bölümünden yeniden denetleyin. Chrome kendiliğinden yeniden başlatılmaz.",
    "Chrome is running with --force-renderer-accessibility, but it has not exposed Linux accessibility (AT-SPI) yet. If controls stay missing, use Enable Chrome accessibility in Settings to restart it, or check chrome://accessibility.": "Chrome --force-renderer-accessibility ile çalışıyor ancak AT-SPI henüz kullanılamıyor. Sorun sürerse Ayarlar bölümünden Chrome erişilebilirliğini etkinleştirin veya chrome://accessibility adresini denetleyin.",
    "Ready": "Hazır",
    "Could not start": "Başlatılamadı",
    "Starting...": "Başlatılıyor…",
    "Dry run": "Deneme", Guide: "Rehber", Background: "Arka plan", Drive: "Tam denetim",
    "Did not catch a command.": "Komut anlaşılamadı.",
    "Esc pressed once. Press Esc again within 1 s to stop everything.": "Tüm işlemleri durdurmak için bir saniye içinde tekrar Escape tuşuna basın.",
    "Kill switch: stopping everything.": "Tüm işlemler durduruluyor.",
    "No live or actor API key in .env - add GEMINI_API_KEY or OPENAI_API_KEY for live voice + screen, or tick Simulate for a dry run.": "Canlı ses ve ekran için Ayarlar bölümünde bir sağlayıcı seçip API anahtarınızı girin.",
  };
  const translateStatus = text => tr && Object.hasOwn(statusTranslations, text) ? statusTranslations[text] : text;
  const actions = {
    click: "Tıkla", double_click: "Çift tıkla", right_click: "Sağ tıkla", move: "Taşı",
    type: "Yaz", key: "Tuşa bas", scroll: "Kaydır", wait: "Bekle", find: "Bul", drag: "Sürükle",
    annotate: "Etiketle", launch: "Başlat", done: "Tamamlandı", show_numbers: "Numaraları göster",
  };

  const STATE_TEXT = tr ? {
    idle: "Hazır", listening: "Dinliyor", working: "Çalışıyor",
    waiting_for_user: "Yanıtınız bekleniyor", stopped: "Durduruldu", error: "Hata",
  } : {
    idle: "Ready",
    listening: "Listening",
    working: "Working",
    waiting_for_user: "Waiting for you",
    stopped: "Stopped",
    error: "Error",
  };

  function scheduleLayout() {
    clearTimeout(layoutTimer);
    layoutTimer = setTimeout(() => {
      const expanded = island.classList.contains("expanded");
      const width = (expanded ? EXPANDED_WIDTH : COLLAPSED_WIDTH) + SHELL_PAD;
      const height = tools.open || confirmBox.open ? 460 : Math.ceil(island.getBoundingClientRect().height) + SHELL_PAD;
      resizeGuardUntil = Date.now() + 160;
      window.opendive.resize(width, Math.max(48, Math.min(480, height)));
    }, 20);
  }

  new ResizeObserver(scheduleLayout).observe(island);
  window.addEventListener("resize", scheduleLayout);

  function applyGlassLevel(level) {
    const n = Math.max(0, Math.min(100, Math.round(Number(level) || 0)));
    const t = n / 100;
    document.documentElement.style.setProperty("--surface-alpha", (0.97 - 0.43 * t).toFixed(3));
    document.documentElement.style.setProperty("--surface-blur", Math.round(t * 26) + "px");
    document.documentElement.style.setProperty("--surface-border", `rgba(255,255,255,${(0.14 + 0.12 * t).toFixed(2)})`);
  }

  function scheduleCollapse() {
    clearTimeout(collapseTimer);
    collapseTimer = setTimeout(() => {
      if (Date.now() < resizeGuardUntil) {
        scheduleCollapse();
        return;
      }
      if (shell.matches(":hover") || focusInside || confirmId !== null || document.activeElement === prompt) return;
      hovered = false;
      applyExpanded();
    }, 220);
  }

  function expandedWanted() {
    return tools.open || hovered || focusInside || confirmId !== null || document.activeElement === prompt;
  }

  function applyExpanded() {
    const wasExpanded = island.classList.contains("expanded");
    const want = expandedWanted();
    island.classList.toggle("expanded", want);
    if (want && !wasExpanded) void refreshHistory();
    requestAnimationFrame(scheduleLayout);
  }

  function formatTime(ts) {
    if (!ts) return "";
    try {
      return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    } catch {
      return "";
    }
  }

  function renderHistory(entries) {
    if (!historyList || !historyEmpty) return;
    historyList.replaceChildren();
    if (!entries || entries.length === 0) {
      historyEmpty.hidden = false;
      return;
    }
    historyEmpty.hidden = true;
    for (const entry of entries.slice(-12)) {
      const row = document.createElement("div");
      row.setAttribute("role", "listitem");
      row.className = "hist-item " + (entry.role || "action");
      const who = document.createElement("span");
      who.className = "hist-who";
      who.textContent = entry.role === "user" ? (tr ? "Siz" : "You") : entry.role === "agent" ? "Opendive" : (tr ? "İşlem" : "Action");
      const text = document.createElement("span");
      text.className = "hist-text";
      text.textContent = String(entry.text || "");
      const time = document.createElement("span");
      time.className = "hist-time";
      time.textContent = formatTime(entry.ts);
      row.appendChild(who);
      row.appendChild(text);
      row.appendChild(time);
      historyList.appendChild(row);
    }
    if (!historyPanel.matches(":focus-within")) historyPanel.scrollTop = historyPanel.scrollHeight;
  }

  async function refreshHistory() {
    try {
      const entries = await window.opendive.history();
      renderHistory(Array.isArray(entries) ? entries : []);
      scheduleLayout();
    } catch {
      /* older preload or IPC unavailable */
    }
  }

  function showToast(text) {
    if (!text) return;
    if (text === statusEl.textContent) return;
    toast.hidden = false;
    toast.textContent = text;
    scheduleLayout();
  }

  function setState(state, detail) {
    toast.hidden = true;
    dot.className = "dot " + state;
    orb.className = "orb " + state;
    let text = STATE_TEXT[state] || state;
    if (detail && (state === "waiting_for_user" || state === "error" || state === "stopped")) {
      text = detail;
    } else if (state === "idle" && detail) {
      text = detail;
    }
    statusEl.textContent = translateStatus(text);
    statusEl.title = statusEl.textContent;
  }

  function resetMic() {
    micBtn.classList.remove("listening");
    micBtn.setAttribute("aria-pressed", "false");
  }

  function updateMicTitle() {
    if (info?.liveConfigured) {
      micBtn.title = `Live voice + screen: ${info.liveLabel || info.liveProvider} (${info.shortcuts?.voice || "Ctrl+Shift+M"} to pause or start)`;
    } else if (info?.voiceConfigured) {
      micBtn.title = `Voice: pause or start (${info.shortcuts?.voice || "Ctrl+Shift+M"})`;
    } else {
      micBtn.title = "Voice unavailable";
    }
    if (tr) micBtn.title = micBtn.disabled || (!info.voiceConfigured && !info.liveConfigured)
      ? "Sesli komut kullanılamıyor" : "Sesli komutu başlat veya duraklat (Ctrl+Shift+M)";
    micBtn.setAttribute("aria-label", micBtn.title);
  }

  function clearConfirmPreview() {
    if (!confirmPreview) return;
    if (confirmPreviewImg) confirmPreviewImg.removeAttribute("src");
    if (confirmPreviewHighlight) {
      confirmPreviewHighlight.style.left = "";
      confirmPreviewHighlight.style.top = "";
      confirmPreviewHighlight.style.width = "";
      confirmPreviewHighlight.style.height = "";
    }
    if (confirmPreviewLabel) {
      confirmPreviewLabel.textContent = "";
      confirmPreviewLabel.hidden = true;
    }
    confirmPreview.hidden = true;
  }

  function applyConfirmPreview(preview) {
    if (!confirmPreview || !confirmPreviewImg || !confirmPreviewHighlight) return;
    const dataUrl = preview && typeof preview.dataUrl === "string" ? preview.dataUrl : "";
    if (!/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(dataUrl)) {
      clearConfirmPreview();
      return;
    }
    const width = Math.max(1, Number(preview.width) || 1);
    const height = Math.max(1, Number(preview.height) || 1);
    const hl = preview.highlight && typeof preview.highlight === "object" ? preview.highlight : {};
    const pctX = (value) => Math.max(0, Math.min(100, ((Number(value) || 0) / width) * 100));
    const pctY = (value) => Math.max(0, Math.min(100, ((Number(value) || 0) / height) * 100));
    confirmPreviewHighlight.style.left = pctX(hl.x).toFixed(2) + "%";
    confirmPreviewHighlight.style.top = pctY(hl.y).toFixed(2) + "%";
    confirmPreviewHighlight.style.width = pctX(hl.w).toFixed(2) + "%";
    confirmPreviewHighlight.style.height = pctY(hl.h).toFixed(2) + "%";
    confirmPreviewImg.src = dataUrl;
    const label = typeof preview.label === "string" ? preview.label.trim().slice(0, 48) : "";
    if (confirmPreviewLabel) {
      confirmPreviewLabel.textContent = label;
      confirmPreviewLabel.hidden = !label;
    }
    confirmPreview.hidden = false;
  }

  function setRunning(value) {
    running = value;
    const stoppedHere = !value && document.activeElement === stopBtn;
    prompt.disabled = value;
    startBtn.hidden = value;
    stopBtn.hidden = !value;
    stopBtn.removeAttribute("aria-disabled");
    if (stoppedHere && document.hasFocus()) prompt.focus();
    if (!value) {
      if (confirmBox.open) confirmBox.close();
      confirmId = null;
      clearConfirmPreview();
      applyExpanded();
    }
    scheduleLayout();
  }

  function describe(a) {
    if (!a) return "";
    const bits = [tr && Object.hasOwn(actions, a.type) ? actions[a.type] : a.type];
    if (typeof a.x === "number" && typeof a.y === "number") bits.push(`(${Math.round(a.x)},${Math.round(a.y)})`);
    if (a.text) bits.push(`"${String(a.text).slice(0, 36)}${String(a.text).length > 36 ? "..." : ""}"`);
    if (a.keys) bits.push(a.keys.join("+"));
    if (a.target) bits.push(String(a.target));
    if (a.type === "done" && a.summary) bits.pop();
    return bits.join(" ");
  }

  function clearError() {
    prompt.removeAttribute("aria-invalid");
    taskError.textContent = "";
    scheduleLayout();
  }
  prompt.addEventListener("input", clearError);

  function startTask() {
    if (running) return;
    const task = prompt.value.trim();
    if (!task) {
      hovered = true;
      applyExpanded();
      prompt.focus();
      prompt.setAttribute("aria-invalid", "true");
      taskError.textContent = tr ? "Bir görev yazın. Örneğin, type Merhaba." : "Enter a task, for example type Hello.";
      return;
    }
    clearError();
    setRunning(true);
    setState("working", "Starting...");
    metaEl.textContent = "";
    if (confirmBox.open) confirmBox.close();
    clearConfirmPreview();
    prompt.blur();
    window.opendive.start({ task, virtual: false }).catch(() => ({ok:false, error: tr ? "Görev başlatılamadı." : "Could not start task."})).then((res) => {
      if (res && res.ok === false) {
        running = false;
        setRunning(false);
        setState("error", res.error || "Could not start");
        reportFailure(res.error, 0);
        window.opendive.barInteractive?.(true);
        focusTask();
      }
    });
  }

  window.addEventListener("mouseenter", () => {
    clearTimeout(collapseTimer);
    hovered = true;
    applyExpanded();
  });
  shell.addEventListener("mouseenter", () => {
    clearTimeout(collapseTimer);
    hovered = true;
    applyExpanded();
  });
  window.addEventListener("mouseleave", scheduleCollapse);
  shell.addEventListener("mouseleave", scheduleCollapse);
  window.addEventListener("mousemove", () => {
    if (!hovered) {
      hovered = true;
      applyExpanded();
    }
    clearTimeout(collapseTimer);
  });
  shell.addEventListener("focusin", () => {
    focusInside = true;
    applyExpanded();
  });
  shell.addEventListener("focusout", () => {
    setTimeout(() => {
      focusInside = shell.contains(document.activeElement) && document.activeElement !== document.body;
      if (focusInside) applyExpanded();
      else scheduleCollapse();
    }, 0);
  });

  startBtn.addEventListener("click", startTask);
  // Activation and pointing are distinct. Hover must not take focus from the target.
  prompt.addEventListener("mousedown", () => {
    if (!document.hasFocus()) window.opendive.barInteractive?.(true);
  });

  function focusTask() {
    if (tools.open) return;
    clearTimeout(collapseTimer);
    hovered = true;
    applyExpanded();
    if (confirmId !== null) denyBtn.focus();
    else if (prompt.disabled) stopBtn.focus();
    else {
      prompt.focus();
      prompt.scrollIntoView({block: "nearest"});
    }
  }
  window.addEventListener("keydown", (event) => {
    if (tools.open) return;
    if (event.key === "F7" && !event.ctrlKey && !event.shiftKey && !event.altKey && !event.metaKey) {
      event.preventDefault();
      if (!event.repeat) void showTools();
      return;
    }
    if (event.ctrlKey && event.shiftKey && !event.altKey && !event.metaKey &&
        event.key.toLowerCase() === "c" && !event.isComposing && !confirmBox.open) {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (!event.repeat) void copyLatestResult();
      return;
    }
    if (event.key === "F8" && !event.altKey && !event.ctrlKey && !event.metaKey && !confirmBox.open) {
      event.preventDefault();
      hovered = true;
      applyExpanded();
      report.focus();
      report.scrollIntoView({block: "nearest"});
    }
    if (event.key === "F6" && !event.altKey && !event.ctrlKey && !event.metaKey && !confirmBox.open) {
      event.preventDefault();
      focusTask();
    }
  });
  prompt.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.isComposing) {
      e.preventDefault();
      startTask();
    }
  });
  // Forward observed keys so the double-Esc kill switch and the input arbiter
  // also see input while the island (not the global shortcut) has focus.
  window.addEventListener("keydown", (e) => {
    if (e.repeat || confirmBox.open || tools.open) return;
    window.opendive.key?.(e.key);
  });
  stopBtn.addEventListener("click", () => {
    if (stopBtn.getAttribute("aria-disabled") === "true") return;
    stopBtn.setAttribute("aria-disabled", "true");
    window.opendive.stop();
  });
  micBtn.addEventListener("click", () => {
    window.opendive.voiceToggle();
  });
  settingsBtn.addEventListener("click", () => {
    hovered = false;
    focusInside = false;
    clearTimeout(collapseTimer);
    applyExpanded();
    window.opendive.openSettings();
  });
  quitBtn.addEventListener("click", () => window.opendive.quit());
  function respond(approved) {
    if (confirmId === null) return;
    const id = confirmId;
    confirmId = null;
    confirmBox.close();
    clearConfirmPreview();
    applyExpanded();
    window.opendive.confirmRespond(id, approved);
  }
  approveBtn.addEventListener("click", () => respond(true));
  denyBtn.addEventListener("click", () => respond(false));
  confirmBox.addEventListener("cancel", (event) => {
    event.preventDefault();
    respond(false);
  });
  confirmBox.addEventListener("keydown", (event) => {
    const body = confirmBox.querySelector(".confirm-body");
    if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End"].includes(event.key)) {
      event.preventDefault();
      const delta = event.key.startsWith("Page") ? body.clientHeight * .85 : 36;
      if (event.key === "Home") body.scrollTop = 0;
      else if (event.key === "End") body.scrollTop = body.scrollHeight;
      else body.scrollBy(0, event.key.endsWith("Up") ? -delta : delta);
      return;
    }
    if (event.key !== "Tab") return;
    event.preventDefault();
    (document.activeElement === denyBtn ? approveBtn : denyBtn).focus();
  });

  reportTask(tr ? "Henüz görev yok." : "No task yet.");
  window.addEventListener("beforeunload", () => stopRendererMic());
  window.opendive.onEvent((ev) => {
    if (!ev || !ev.type) return;
    switch (ev.type) {
      case "focus-task":
        focusTask();
        break;
      case "state":
        if (running && ev.state === "stopped") reportTask(tr ? "Görev durduruldu." : "Task stopped.");
        if (running && ev.state === "waiting_for_user") reportTask(tr ? "Onayınız bekleniyor." : "Waiting for your approval.");
        if (running && ev.state === "working") reportTask(tr ? "Görev sürüyor. Yanıt bekleniyor." : "Working. Waiting for a response.");
        setState(ev.state, ev.detail);
        if (ev.state === "waiting_for_user" && ev.detail) metaEl.textContent = ev.detail;
        scheduleLayout();
        break;
      case "session":
        if (ev.running) {
          taskFailed = false;
          lastSummary = "";
          reportTask(tr ? "Görev başladı. Yanıt bekleniyor." : "Task started. Waiting for a response.");
          running = true;
          prompt.disabled = true;
          startBtn.hidden = true;
          stopBtn.hidden = false;
          stopBtn.removeAttribute("aria-disabled");
          scheduleLayout();
        } else {
          running = false;
          setRunning(false);
          if (taskFailed) {
            taskFailed = false;
            window.opendive.barInteractive?.(true);
            focusTask();
          }
        }
        break;
      case "step": {
        reportTask((tr ? "Görev sürüyor. Adım " : "Task in progress. Step ") + ev.step);
        const ttft = typeof ev.ttftMs === "number" ? `TTFT ${ev.ttftMs}ms` : "";
        metaEl.textContent = `Step ${ev.step} · ${describe(ev.action)}${ttft ? " · " + ttft : ""}`;
        scheduleLayout();
        break;
      }
      case "exec": {
        const state = ev.ok ? (tr ? "tamamlandı" : "done") : (tr ? "başarısız" : "failed") + (ev.error ? ": " + ev.error : "");
        const bits = [`${tr ? "Adım " : "Step "}${ev.step}`, describe(ev.action), state];
        if (typeof ev.execMs === "number") bits.push(`${ev.execMs}ms`);
        if (typeof ev.ttftMs === "number") bits.push(`TTFT ${ev.ttftMs}ms`);
        metaEl.textContent = bits.join(" · ");
        if (island.classList.contains("expanded")) void refreshHistory();
        break;
      }
      case "local":
        metaEl.textContent = `${tr ? "Yerel komut" : "Instant local command"} · ${describe(ev.action)}`;
        break;
      case "voice": {
        const state = ev.state;
        if (state === "listening") {
          micBtn.classList.add("listening");
          micBtn.setAttribute("aria-pressed", "true");
          toast.hidden = true;
    dot.className = "dot listening";
          orb.className = "orb listening";
          statusEl.textContent = (tr ? "Dinleniyor" : "Listening");
          statusEl.title = statusEl.textContent;
          metaEl.textContent = (tr ? "Canlı ses ve ekran" : "Live voice + screen");
        } else if (state === "speech") {
          statusEl.textContent = (tr ? "Sesiniz alınıyor" : "Hearing you");
          statusEl.title = statusEl.textContent;
        } else if (state === "interrupting") {
          micBtn.classList.add("listening");
          statusEl.textContent = (tr ? "Görev durduruluyor" : "Interrupting task");
          statusEl.title = statusEl.textContent;
        } else if (state === "transcribing") {
          micBtn.classList.add("listening");
          toast.hidden = true;
    dot.className = "dot working";
          orb.className = "orb working";
          statusEl.textContent = (tr ? "Ses yazıya dönüştürülüyor" : "Transcribing");
          statusEl.title = statusEl.textContent;
        } else if (state === "transcript") {
          resetMic();
          toast.hidden = true;
    dot.className = "dot idle";
          orb.className = "orb idle";
          prompt.value = ev.text || "";
          statusEl.textContent = `${tr ? "Duyulan komut, " : "Heard: "}"${ev.text}"`;
          statusEl.title = statusEl.textContent;
          const asrName =
            ev.model === "deepseek-asr"
              ? "DeepSeek ASR"
              : ev.model === "gigaam-v4"
                ? (tr ? "Yerel GigaAM v4" : "GigaAM v4 local")
                : String(ev.model || "ASR").includes("-live")
                ? (tr ? "Canlı ses" : "Live audio")
                : String(ev.model || "ASR").startsWith("whisper-")
                  ? (tr ? "Yerel Whisper" : "Whisper local")
                  : ev.model
                    ? String(ev.model)
                    : "ASR";
          metaEl.textContent = `${asrName} ${typeof ev.latencyMs === "number" && ev.latencyMs > 0 ? ev.latencyMs + "ms" : ""}`;
          showToast(`${tr ? "Duyulan komut, " : "Heard: "}"${ev.text}"${typeof ev.latencyMs === "number" && ev.latencyMs > 0 ? " (" + ev.latencyMs + "ms)" : ""}`);
          if (island.classList.contains("expanded")) void refreshHistory();
        } else if (state === "empty") {
          resetMic();
          toast.hidden = true;
    dot.className = "dot idle";
          orb.className = "orb idle";
          statusEl.textContent = translateStatus(ev.message) || (tr ? "Komut anlaşılamadı." : "Did not catch a command.");
          statusEl.title = statusEl.textContent;
          showToast(statusEl.textContent);
        } else if (state === "error") {
          resetMic();
          setState("error", ev.message || (tr ? "Ses hatası" : "Voice error"));
          showToast(ev.message || (tr ? "Ses hatası" : "Voice error"));
        } else if (state === "idle") {
          resetMic();
          if (!running) setState("idle");
        }
        scheduleLayout();
        break;
      }
      case "done":
        if (ev.summary) {
          lastSummary = ev.summary;
          statusEl.textContent = ev.summary;
          statusEl.title = ev.summary;
          showToast(ev.summary);
        }
        if (confirmBox.open) confirmBox.close();
        confirmId = null;
        clearConfirmPreview();
        applyExpanded();
        if (island.classList.contains("expanded")) void refreshHistory();
        break;
      case "confirm":
        confirmId = ev.id;
        confirmQ.textContent = ev.question || (tr ? "Bu işlem onaylansın mı?" : "Approve this action?");
        applyConfirmPreview(ev.preview);
        applyExpanded();
        window.opendive.barInteractive?.(true);
        if (tools.open) tools.close();
        if (!confirmBox.open) confirmBox.showModal();
        denyBtn.focus();
        scheduleLayout();
        break;
      case "confirm-clear":
        if (confirmId === ev.id || ev.id === undefined) {
          if (confirmBox.open) confirmBox.close();
          confirmId = null;
          clearConfirmPreview();
          applyExpanded();
        }
        break;
      case "error":
        if (running) reportFailure(ev.message);
        setState("error", ev.message || (tr ? "Hata" : "Error"));
        showToast(ev.message || (tr ? "Bir hata oluştu." : "Something went wrong."));
        break;
      case "result":
        if (ev.decision === "error") reportFailure(ev.reason, ev.steps);
        else {
          const outcome = ev.ok ? (tr ? "Görev tamamlandı." : "Task completed.")
            : (tr ? "Görev durdu." : "Task stopped.");
          reportTask(outcome + (tr ? " Adım sayısı " : " Steps ") + ev.steps + "." + (ev.ok && lastSummary ? " " + lastSummary : ""), true);
        }
        if (!ev.ok && ev.reason && ev.decision !== "done") {
          metaEl.textContent = `${tr ? "Sonuç, " : "Result: "}${ev.decision} - ${ev.reason}`;
        }
        break;
      case "chrome-accessibility":
        chromeAccessibility = ev.chromeAccessibility || null;
        if (chromeAccessibility?.warning) statusEl.title = translateStatus(chromeAccessibility.warning);
        break;
      case "system-report":
        reportTask(String(ev.message), true);
        break;
      case "notice":
        if (!running) {
          statusEl.textContent = translateStatus(ev.message);
          statusEl.title = statusEl.textContent;
          setState("idle", statusEl.textContent);
        }
        break;
      case "shortcuts":
        if (!ev.focus || !ev.stop) {
          showToast((tr ? "Bazı genel kısayollar kullanılamıyor. Panel düğmelerini kullanın." : "Some global shortcuts are unavailable here - use the island buttons."), 5000);
        }
        break;
      case "live-mic":
        if (ev.active) void startRendererMic();
        else stopRendererMic();
        break;
      case "appearance":
        if (typeof ev.glassLevel === "number") applyGlassLevel(ev.glassLevel);
        break;
      case "control-mode":
        if (ev.label) showToast(`${tr ? "Denetim kipi, " : "Control mode: "}${translateStatus(ev.label)}`);
        if (!running) {
          const label = ev.label || ev.mode || "";
          statusEl.textContent = label ? `${tr ? "Kip, " : "Mode: "}${translateStatus(label)}` : statusEl.textContent;
          statusEl.title = statusEl.textContent;
        }
        break;
      case "stage":
        metaEl.textContent = String(ev.stage || "").replace("portal:", "");
        break;
      case "log":
      default:
        break;
    }
  });

  (async () => {
    try {
      info = await window.opendive.info();
      if (info) {
        applyGlassLevel(info.glassLevel ?? 35);
        chromeAccessibility = info.chromeAccessibility || null;
        if (chromeAccessibility?.warning) statusEl.title = translateStatus(chromeAccessibility.warning);
        updateMicTitle();
        if (!info.voiceConfigured && !info.liveConfigured) {
          micBtn.disabled = true;
        }
        if (info.liveConfigured) {
          setState("idle", `${tr ? "Canlı bağlantı hazır" : "Live ready"} - ${info.liveLabel}`);
          if (info.liveRendererMic && info.liveActive) void startRendererMic();
        } else if (!info.voiceConfigured) {
          micBtn.disabled = true;
          setState("idle", info.actorConfigured ? `${tr ? "Hazır - " : "Ready - "}${info.provider}:${info.model}` : (tr ? "Sağlayıcıyı Ayarlar bölümünden seçin" : "Choose a provider in Settings"));
        } else {
          setState("idle", info.actorConfigured ? `${tr ? "Hazır - " : "Ready - "}${info.provider}:${info.model}` : (tr ? "Sağlayıcıyı Ayarlar bölümünden seçin" : "Choose a provider in Settings"));
        }
        prompt.title = `${tr ? "Canlı bağlantı, " : "Live: "}${info.liveConfigured ? info.liveLabel : (tr ? "kapalı" : "off")} | ${tr ? "ekran" : "capture"} ${info.capture.width}x${info.capture.height}@${info.capture.fps} ${tr ? "kare/sn | Durdur" : "fps | Stop"} ${info.shortcuts.stop}`;
        startBtn.title = tr ? "Görevi çalıştır (Enter)" : "Run task (Enter)";
      }
    } catch {
      setState("idle", "Ready");
    }
    scheduleLayout();
  })();
})();

if (navigator.language.startsWith("tr")) {
  document.documentElement.lang="tr";
  const byId = id => document.getElementById(id);
  byId("copyResult").textContent = "Sonucu kopyala (Ctrl+Shift+C)";
  byId("taskLabel").textContent = "Görev";
  byId("taskHelp").textContent = "F6 görev · F7 sistem araçları · F8 durum · Enter ile çalıştır · Ctrl+Shift+F10 ile durdur";
  byId("historyPanel").setAttribute("aria-label","Bugünkü oturum");
  byId("historyEmpty").textContent = "Bugünkü oturum boş.";
  byId("confirmPreviewImg").alt = "İşlem hedefinin önizlemesi";
  for (const [id,label] of Object.entries({mic:"Sesli komutu başlat veya duraklat",start:"Görevi çalıştır",stop:"Durdur",prompt:"Görev",settings:"Ayarlar",quit:"OpenDive uygulamasından çık",deny:"Reddet",approve:"Onayla"})) {
    const el=document.getElementById(id);
    if (!el) continue;
    el.setAttribute("aria-label",label);
    if (id==="prompt") el.placeholder="OpenDive için bir görev yazın";
    else if (id==="deny" || id==="approve") el.textContent=label;
    else el.title=label;
  }
}

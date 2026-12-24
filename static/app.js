// App state
const S = {
  presets: {},
  voices: {},
  settings: {},
  projects: [],
  selectedProjectId: null,
  history: [],
  chatMessages: [],
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const PRESET_LIST = [
  { key: "1080x1920", label: "HP / TikTok / Reels / Shorts", w: 1080, h: 1920, icon: "📱" },
  { key: "1080x1080", label: "Instagram / Feed", w: 1080, h: 1080, icon: "📸" },
  { key: "1080x1350", label: "Facebook / Threads", w: 1080, h: 1350, icon: "💬" },
  { key: "1920x1080", label: "YouTube / Landscape", w: 1920, h: 1080, icon: "🎬" },
  { key: "1170x2532", label: "iPhone HP", w: 1170, h: 2532, icon: "📲" },
  { key: "1080x2340", label: "Android HP", w: 1080, h: 2340, icon: "🤖" },
];

const VOICE_LIST = [
  { key: "female", label: "Suara Wanita", icon: "👩" },
  { key: "male", label: "Suara Pria", icon: "👨" },
];

const TABS = ["generate", "chat", "presets", "projects", "history", "settings", "scheduler"];

const TAB_TITLES = {
  generate: "Buat Video",
  chat: "Chat AI Video",
  presets: "Preset Ukuran",
  projects: "Proyek",
  history: "Riwayat",
  settings: "Settings",
  scheduler: "Jadwal Otomatis",
};

const TAB_DESCRIPTIONS = {
  generate: "Buat video dari teks, suara, dan gambar. Pilih ukuran, suara, dan durasi di bawah.",
  chat: "Tanyakan ide atau minta bantu membuat prompt untuk video.",
  presets: "Pilih ukuran dan rasio yang cocok untuk platform Anda.",
  projects: "Kelola proyek, hasil, dan log pembuatan video.",
  history: "Lihat ringkasan log pembuatan dari semua proyek.",
  settings: "Kelola kunci API, endpoint, dan pengaturan fallback.",
  scheduler: "Buat jadwal otomatis untuk project tertentu.",
};

// ---------- Helpers ----------
function el(tag, attrs = {}, children = []) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "html") n.innerHTML = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2).toLowerCase(), v);
    else n.setAttribute(k, v);
  }
  (Array.isArray(children) ? children : [children]).forEach(c => {
    if (c === null || c === undefined || c === false) return;
    n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  });
  return n;
}

function toast(msg, type = "info") {
  const t = el("div", { class: `toast toast-${type}`, html: msg });
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), 4000);
}

function fmtDate(iso) {
  try { return new Date(iso).toLocaleString("id-ID"); }
  catch { return iso; }
}

const SESSION_STORE = "video_ai_session_token";

function sessionToken() {
  let t = null;
  try { t = localStorage.getItem(SESSION_STORE); } catch (e) {}
  if (!t) {
    t = (crypto.randomUUID ? crypto.randomUUID() : Date.now() + Math.random().toString(16).slice(2));
    try { localStorage.setItem(SESSION_STORE, t); } catch (e) {}
  }
  return t;
}

async function api(path, opts = {}) {
  const headers = Object.assign({ "X-Session-Token": sessionToken() }, opts.headers || {});
  const res = await fetch(path, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok && !data.ok) throw new Error(data.error || res.statusText);
  return data;
}

function downloadUrl(pid) {
  return `/api/download/${pid}`;
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1]);
    reader.onerror = () => reject(new Error("Gagal membaca file"));
    reader.readAsDataURL(file);
  });
}

function cacheBust(url) {
  if (!url) return url;
  return url + (url.includes("?") ? "&" : "?") + "t=" + Date.now();
}

// ---------- Tabs ----------
function showTab(tab) {
  $$(".tab-panel").forEach(p => p.classList.toggle("hidden", p.id !== `tab-${tab}`));
  $$(".nav-link").forEach(a => a.classList.toggle("active", a.dataset.tab === tab));
  const title = $("#pageTitle");
  if (title) title.textContent = TAB_TITLES[tab] || "Video AI Virtual";
  const desc = $("#pageDesc");
  if (desc) desc.textContent = TAB_DESCRIPTIONS[tab] || "";
  if (tab === "projects") renderProjects();
  if (tab === "history") renderHistory();
  if (tab === "scheduler") renderScheduler();
}

// ---------- Init ----------
async function init() {
  try {
    const [presets, voices, settings, projects] = await Promise.all([
      api("/api/presets"),
      api("/api/voices"),
      api("/api/settings"),
      api("/api/projects"),
    ]);
    S.presets = presets;
    S.voices = voices;
    S.settings = settings;
    S.projects = projects;

    renderPresetOptions();
    renderPresetGrid();
    renderVoiceOptions();
    renderSettingsForm();
    renderProjects();
    renderChatInitial();
    toggleCustomSize();
  } catch (e) {
    toast("Gagal memuat data: " + e.message, "error");
  }
}

// ---------- Generate ----------
function renderPresetOptions() {
  const sel = $("#preset");
  if (!sel) return;
  PRESET_LIST.forEach(p => {
    sel.appendChild(el("option", { value: p.key, text: `${p.icon} ${p.label} (${p.w}x${p.h})` }));
  });
  sel.appendChild(el("option", { value: "custom", text: "✨ Ukuran Custom" }));
}

function renderVoiceOptions() {
  const sel = $("#voice");
  if (!sel) return;
  VOICE_LIST.forEach(v => sel.appendChild(el("option", { value: v.key, text: `${v.icon} ${v.label}` })));
}

function toggleCustomSize() {
  const row = $("#customSize");
  if (!row) return;
  row.classList.toggle("hidden", $("#preset").value !== "custom");
}

function updatePresetActive() {
  const sel = $("#preset");
  if (!sel) return;
  const current = sel.value;
  $$("#presetGrid .preset-card").forEach(card => {
    const active = card.dataset.preset === current;
    card.classList.toggle("is-active", active);
    card.setAttribute("aria-pressed", active ? "true" : "false");
  });
}

function renderPresetGrid() {
  const box = $("#presetGrid");
  if (!box) return;
  box.innerHTML = "";

  PRESET_LIST.forEach(p => {
    const card = el("button", {
      type: "button",
      class: "preset-card",
      "data-preset": p.key,
      "aria-pressed": "false",
      onclick: () => {
        $("#preset").value = p.key;
        toggleCustomSize();
        updatePresetActive();
        toast(`Preset ${p.label} dipilih. Buka tab Buat Video.`, "success");
      },
    }, [
      el("div", { class: "preset-top" }, [
        el("span", { class: "preset-icon", text: p.icon }),
        el("span", { class: "preset-ratio", text: `${p.w}×${p.h}` }),
      ]),
      el("div", { class: "preset-preview", style: `aspect-ratio: ${p.w} / ${p.h};` }),
      el("div", { class: "preset-label" }, p.label),
      el("div", { class: "preset-meta" }, `${p.w} × ${p.h} px`),
    ]);
    box.appendChild(card);
  });

  const custom = el("button", {
    type: "button",
    class: "preset-card is-custom",
    "data-preset": "custom",
    "aria-pressed": "false",
    onclick: () => {
      $("#preset").value = "custom";
      toggleCustomSize();
      updatePresetActive();
      $("#customW").focus();
      toast("Isi ukuran custom di studio pembuatan.", "info");
    },
  }, [
    el("div", { class: "preset-top" }, [
      el("span", { class: "preset-icon", text: "✨" }),
      el("span", { class: "preset-ratio", text: "Custom" }),
    ]),
    el("div", { class: "preset-preview preset-preview-custom" }),
    el("div", { class: "preset-label" }, "Ukuran Custom"),
    el("div", { class: "preset-meta" }, "Tentukan lebar dan tinggi sendiri"),
  ]);
  box.appendChild(custom);
  updatePresetActive();
}

function handleFiles() {
  const img = $("#imageInput").files[0];
  const aud = $("#audioInput").files[0];
  const imgPrev = $("#imagePreview");
  const audPrev = $("#audioPreview");
  if (img) {
    imgPrev.src = URL.createObjectURL(img);
    imgPrev.classList.remove("hidden");
  }
  if (aud) {
    audPrev.src = URL.createObjectURL(aud);
    audPrev.classList.remove("hidden");
  }
  if (!img && !aud) {
    imgPrev.classList.add("hidden");
    audPrev.classList.add("hidden");
  }
}

async function handleGenerate() {
  const btn = $("#generateBtn");
  const loader = $("#generateLoader");
  const resultCard = $("#resultCard");
  const videoEl = $("#resultVideo");
  const errorBox = $("#errorBox");

  btn.disabled = true;
  loader.classList.remove("hidden");
  resultCard.classList.add("hidden");
  errorBox.classList.add("hidden");

  const text = $("#textInput").value.trim();
  const voice = $("#voice").value;
  const preset = $("#preset").value;
  const duration = parseInt($("#duration").value) || null;
  const imageFile = $("#imageInput").files[0];
  const audioFile = $("#audioInput").files[0];

  // Cari atau buat project
  let pid = S.selectedProjectId;
  if (!pid) {
    const created = await api("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "Proyek Baru" }),
    });
    pid = created.project.id;
    S.selectedProjectId = pid;
    const pn = $("#projectName");
    if (pn) pn.textContent = created.project.name;
    renderProjects();
  }

  const payload = {
    text,
    voice,
    preset,
    duration_sec: duration,
    quality: "720p",
  };

  if (preset === "custom") {
    payload.custom_w = parseInt($("#customW").value) || 1080;
    payload.custom_h = parseInt($("#customH").value) || 1920;
  }
  if (imageFile) payload.image_base64 = await fileToBase64(imageFile);
  if (audioFile) payload.audio_base64 = await fileToBase64(audioFile);

  try {
    const res = await api(`/api/projects/${pid}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    videoEl.src = cacheBust(res.video_url);
    resultCard.classList.remove("hidden");
    const dl = $("#downloadBtn");
    if (dl) {
      dl.href = downloadUrl(pid);
      dl.classList.remove("hidden");
    }
    toast("Video berhasil dibuat!", "success");
    renderProjects();
    renderHistory();
  } catch (e) {
    errorBox.textContent = "Gagal membuat video: " + e.message;
    errorBox.classList.remove("hidden");
    toast("Gagal membuat video: " + e.message, "error");
  } finally {
    btn.disabled = false;
    loader.classList.add("hidden");
  }
}

function resetForm() {
  $("#textInput").value = "";
  $("#imageInput").value = "";
  $("#audioInput").value = "";
  $("#imagePreview").classList.add("hidden");
  $("#audioPreview").classList.add("hidden");
  $("#resultCard").classList.add("hidden");
  $("#errorBox").classList.add("hidden");
  const dl = $("#downloadBtn");
  if (dl) dl.classList.add("hidden");
}

// ---------- Chat ----------
function renderChatInitial() {
  const box = $("#chatMessages");
  if (!box) return;
  box.innerHTML = "";
  box.appendChild(el("div", { class: "chat-bubble bot", html: "Halo! Saya AI Video. Kirim permintaan seperti 'buat video tiktok tentang produk hari ini' dan saya akan bantu siapkan generation." }));
}

function sendChat() {
  const input = $("#chatInput");
  const msg = input.value.trim();
  if (!msg) return;
  input.value = "";

  const box = $("#chatMessages");
  box.appendChild(el("div", { class: "chat-bubble user", html: msg }));

  api("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: msg }),
  }).then(r => {
    box.appendChild(el("div", { class: "chat-bubble bot", html: r.reply }));
    box.scrollTop = box.scrollHeight;
    if (r.preset) $("#preset").value = r.preset;
  }).catch(e => {
    box.appendChild(el("div", { class: "chat-bubble bot", html: "Error: " + e.message }));
  });
  box.scrollTop = box.scrollHeight;
}

// ---------- Projects ----------
async function renderProjects() {
  const box = $("#projectsList");
  if (!box) return;
  try {
    S.projects = await api("/api/projects");
  } catch (e) {
    box.innerHTML = `<div class="empty-state"><span class="error-text">${e.message}</span></div>`;
    return;
  }
  if (!S.projects.length) {
    box.innerHTML = `<div class="empty-state">Belum ada proyek. Klik "Buat Proyek".</div>`;
    return;
  }
  box.innerHTML = "";
  S.projects.forEach(p => {
    const card = el("div", { class: "card project-card" });
    const header = el("div", { class: "project-head" });
    const status = p.status || "idle";
    header.appendChild(el("div", { class: "project-title-wrap" }, [
      el("h3", { class: "project-name" }, p.name),
      el("span", { class: `badge ${status === 'done' ? 'badge-done' : status === 'error' ? 'badge-error' : 'badge-idle'}` }, status),
    ]));
    card.appendChild(header);

    if (p.output) {
      card.appendChild(el("video", { controls: true, src: `/video/${p.output}?t=${Date.now()}`, class: "project-video" }));
      card.appendChild(el("a", { href: `/api/download/${p.id}`, class: "btn", text: "⬇ Unduh Video" }));
    } else {
      card.appendChild(el("div", { class: "project-placeholder" }, "Belum ada hasil video."));
    }

    card.appendChild(el("div", { class: "project-meta" }, [
      el("span", { text: `Dibuat ${p.created ? fmtDate(p.created) : "tanggal belum tersedia"}` }),
      el("span", { text: `Log ${(p.log || []).length}` }),
      p.last_run ? el("span", { text: `Terakhir ${fmtDate(p.last_run)}` }) : null,
    ]));

    const actions = el("div", { class: "project-actions" });
    actions.appendChild(el("button", {
      class: "btn",
      text: "✨ Generate / Regenerasi",
      onclick: () => {
        S.selectedProjectId = p.id;
        const pn = $("#projectName");
        if (pn) pn.textContent = p.name;
        document.querySelector('.tab[data-tab="generate"]').click();
      }
    }));
    actions.appendChild(el("details", { class: "project-logs" }, [
      el("summary", { text: "📋 Lihat Log" }),
      el("pre", { class: "log-pre", html: JSON.stringify(p.log || [], null, 2) }),
    ]));
    card.appendChild(actions);
    box.appendChild(card);
  });
}

async function createProject() {
  try {
    const r = await api("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: `Proyek ${new Date().toLocaleDateString()}` }),
    });
    S.projects.push(r.project);
    S.selectedProjectId = r.project.id;
    const pn = $("#projectName");
    if (pn) pn.textContent = r.project.name;
    renderProjects();
    toast("Proyek dibuat. Lalu buka tab Generate.", "success");
  } catch (e) {
    toast("Gagal: " + e.message, "error");
  }
}

// ---------- History ----------
async function renderHistory() {
  const box = $("#historyList");
  if (!box) return;
  box.innerHTML = "";
  const entries = [];
  S.projects.forEach(p => {
    (p.log || []).forEach((l, i) => {
      entries.push({ project: p, msg: l, time: p.last_run || p.created, idx: i });
    });
  });
  if (!entries.length) {
    box.innerHTML = `<div class="empty-state">Belum ada riwayat.</div>`;
    return;
  }
  entries.slice(0, 50).forEach(e => {
    box.appendChild(el("div", { class: "history-item" }, [
      el("div", { class: "history-main" }, [
        el("div", { class: "history-name" }, e.project.name),
        el("div", { class: "history-msg" }, e.msg),
      ]),
      el("div", { class: "history-time" }, fmtDate(e.time)),
    ]));
  });
}

// ---------- Settings ----------
function updateKeyStatus(s) {
  const chatKeys = [
    ["api_key_mistral", "Mistral"],
    ["api_key_openai", "OpenAI"],
    ["api_key_custom", "Custom chat"],
  ].filter(([k]) => s["has_" + k]).map(([, label]) => label);
  const renderKeys = [
    ["api_key_huggingface", "Hugging Face"],
    ["api_key_wav2lip", "Wav2Lip/Space"],
    ["api_key_elevenlabs", "ElevenLabs"],
    ["api_key_video", "Video/Custom"],
    ["api_key_sync", "Sync.so"],
  ].filter(([k]) => s["has_" + k]).map(([, label]) => label);

  $("#chatKeyStatus").textContent = chatKeys.length
    ? "Key chat tersimpan: " + chatKeys.join(", ") + " (nilai tidak ditampilkan)."
    : "Belum ada key chat tersimpan.";
  $("#renderKeyStatus").textContent = renderKeys.length
    ? "Key render tersimpan: " + renderKeys.join(", ") + " (nilai tidak ditampilkan)."
    : "Belum ada key render tersimpan.";
}

function renderSettingsForm() {
  const s = S.settings;
  if (!s) return;
  $("#chatProvider").value = s.chat_provider || "offline";
  $("#chatEndpoint").value = s.chat_endpoint || "https://api.mistral.ai/v1";
  $("#chatModel").value = s.chat_model || "mistral-small-latest";
  $("#apiEndpoint").value = s.api_endpoint || "https://manavisrani07-gradio-lipsync-wav2lip.hf.space";
  $("#renderModel").value = s.render_model || "kuning233/wav2lip-hf";
  $("#elevenlabsVoiceId").value = s.elevenlabs_voice_id || "";
  const rp = $("#renderProvider");
  if (rp) rp.value = s.render_provider || "auto";
  $("#autoFallback").checked = !!s.auto_fallback;
  $("#retryAttempts").value = s.retry_attempts ?? 2;

  // Key tidak dikirim kembali oleh API untuk keamanan; biarkan kosong.
  ["apiKeyMistral", "apiKeyOpenAI", "apiKeyCustom", "apiKeyHuggingFace",
   "apiKeyWav2Lip", "apiKeyElevenLabs", "apiKeyVideo", "apiKeySync"].forEach(id => {
    const node = $(`#${id}`);
    if (node) node.value = "";
  });
  updateKeyStatus(s);
}

async function saveSettings() {
  const data = {
    chat_provider: $("#chatProvider").value,
    chat_endpoint: $("#chatEndpoint").value.trim(),
    chat_model: $("#chatModel").value.trim(),
    api_endpoint: $("#apiEndpoint").value.trim(),
    render_model: $("#renderModel").value.trim(),
    elevenlabs_voice_id: $("#elevenlabsVoiceId").value.trim(),
    auto_fallback: $("#autoFallback").checked,
    retry_attempts: parseInt($("#retryAttempts").value) || 0,
    render_provider: ($("#renderProvider").value || "auto"),
    api_key_mistral: $("#apiKeyMistral").value.trim(),
    api_key_openai: $("#apiKeyOpenAI").value.trim(),
    api_key_custom: $("#apiKeyCustom").value.trim(),
    api_key_huggingface: $("#apiKeyHuggingFace").value.trim(),
    api_key_wav2lip: $("#apiKeyWav2Lip").value.trim(),
    api_key_elevenlabs: $("#apiKeyElevenLabs").value.trim(),
    api_key_video: $("#apiKeyVideo").value.trim(),
    api_key_sync: $("#apiKeySync").value.trim(),
  };
  try {
    const r = await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    S.settings = r.settings;
    updateKeyStatus(r.settings);
    toast("Settings disimpan", "success");
  } catch (e) {
    toast("Gagal simpan: " + e.message, "error");
  }
}

async function testKey(provider) {
  const inputs = {
    mistral: ["#apiKeyMistral", "#chatEndpoint", "#chatModel"],
    openai: ["#apiKeyOpenAI", null, null],
    custom: ["#apiKeyCustom", "#chatEndpoint", "#chatModel"],
    huggingface: ["#apiKeyHuggingFace", null, null],
    elevenlabs: ["#apiKeyElevenLabs", null, null],
    wav2lip: ["#apiKeyWav2Lip", "#apiEndpoint", null],
    video: ["#apiKeyVideo", "#apiEndpoint", null],
    sync: ["#apiKeySync", null, null],
  };
  const pair = inputs[provider] || ["#apiKeyCustom", null, null];
  const keyInput = $(pair[0]);
  const key = keyInput ? keyInput.value.trim() : "";
  const payload = { provider, key };
  if (pair[1]) payload.endpoint = $(pair[1]).value.trim();
  if (pair[2]) payload.model = $(pair[2]).value.trim();

  const btn = event.target;
  btn.disabled = true;
  btn.textContent = "Testing...";
  try {
    const r = await api("/api/settings/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (r.ok) toast(r.message || "Valid!", "success");
    else toast(r.message || "Uji gagal", "error");
  } catch (e) {
    toast(`Gagal: ${e.message}`, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Test";
  }
}

// ---------- Scheduler ----------
function fillProjectSelect() {
  const sel = $("#schedProject");
  if (!sel) return;
  const cur = sel.value;
  sel.innerHTML = "";
  S.projects.forEach(p => sel.appendChild(el("option", { value: p.id, text: p.name })));
  if (cur && S.projects.some(p => p.id === cur)) sel.value = cur;
}

async function renderScheduler() {
  const box = $("#schedulerList");
  if (!box) return;
  fillProjectSelect();
  let jobs = [];
  try { jobs = await api("/api/scheduler"); } catch (e) {}
  box.innerHTML = "";
  if (!jobs.length) {
    box.innerHTML = `<div class="empty-state">Belum ada jadwal.</div>`;
    return;
  }
  jobs.forEach(j => {
    const project = S.projects.find(p => p.id === j.project_id);
    const projectName = project ? project.name : (j.project_id || "-");
    const row = el("div", { class: "sched-row" }, [
      el("div", { class: "sched-info" }, [
        el("div", { class: "sched-cron" }, j.schedule?.cron || j.schedule?.at || "Manual"),
        el("div", { class: "sched-meta" }, `Proyek: ${projectName} | Status: ${j.last_status || "belum dijalankan"} | Aktif: ${j.enabled ? "ya" : "tidak"}`),
      ]),
      el("div", { class: "sched-actions" }, [
        el("button", {
          class: "btn",
          text: "▶ Jalankan Sekarang",
          onclick: async () => {
            try {
              await api(`/api/scheduler/${j.id}/run`, { method: "POST" });
              toast("Job dijalankan. Cek proyek/log.", "success");
              renderScheduler();
            } catch (e) {
              toast("Gagal: " + e.message, "error");
            }
          },
        }),
        el("button", {
          class: "btn btn-outline",
          text: "Hapus",
          onclick: async () => {
            await api(`/api/scheduler/${j.id}/delete`, { method: "DELETE" });
            renderScheduler();
          },
        }),
      ]),
    ]);
    box.appendChild(row);
  });
}

async function addSchedule() {
  const projectId = $("#schedProject").value;
  const cron = $("#schedCron").value.trim();
  if (!projectId) { toast("Pilih proyek", "error"); return; }
  if (!cron) { toast("Isi cron (misal 0 9 * * *)", "error"); return; }
  try {
    await api("/api/scheduler", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: projectId,
        schedule: { cron },
        settings: {},
      }),
    });
    toast("Jadwal ditambahkan", "success");
    renderScheduler();
  } catch (e) {
    toast("Gagal: " + e.message, "error");
  }
}

// ---------- Bootstrap ----------
document.addEventListener("DOMContentLoaded", () => {
  init();

  $$(".nav-link").forEach(a => a.addEventListener("click", () => showTab(a.dataset.tab)));

  $("#generateBtn").addEventListener("click", handleGenerate);
  $("#resetFormBtn").addEventListener("click", resetForm);
  $("#imageInput").addEventListener("change", handleFiles);
  $("#audioInput").addEventListener("change", handleFiles);
  $("#regenerateBtn").addEventListener("click", handleGenerate);

  $("#chatSendBtn").addEventListener("click", sendChat);
  $("#chatInput").addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });

  $("#saveSettingsBtn").addEventListener("click", saveSettings);

  $("#createProjectBtn").addEventListener("click", createProject);
  $("#addScheduleBtn").addEventListener("click", addSchedule);

  const presetSel = $("#preset");
  if (presetSel) presetSel.addEventListener("change", () => {
    toggleCustomSize();
    updatePresetActive();
  });

  const resetPresetBtn = $("#resetPresetBtn");
  if (resetPresetBtn) resetPresetBtn.addEventListener("click", () => {
    $("#preset").value = PRESET_LIST[0].key;
    toggleCustomSize();
    updatePresetActive();
    toast("Preset direset ke ukuran utama.", "info");
  });

  $$(".quick-sizes .chip").forEach(btn => {
    btn.addEventListener("click", () => {
      $("#customW").value = btn.dataset.customW;
      $("#customH").value = btn.dataset.customH;
      toast(`Ukuran ${btn.dataset.customW} × ${btn.dataset.customH} dipasang.`, "success");
    });
  });

  // Tab generate: auto create project if none
  document.querySelector('.nav-link[data-tab="generate"]').addEventListener("click", () => {
    if (!S.selectedProjectId) {
      createProject().then(() => {
        if (S.selectedProjectId) {
          const pn = $("#projectName");
          const p = S.projects.find(p => p.id === S.selectedProjectId);
          if (pn) pn.textContent = p ? p.name : "Proyek";
        }
      });
    }
  });
});
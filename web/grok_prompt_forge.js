// Prompt Writer · Grok API:
// - selecting a preset fills system_prompt, negative_prompt, temperature, top_p
//   and max_tokens with the preset's values
// - "Save preset as..." stores the current values under a name of your own
//   (ComfyUI/user/grok_prompt_forge/presets.json), "Delete preset" removes it
// - "Refresh model list" loads the current model ids from the xAI API
// - "Persons & styles..." edits your library (ComfyUI/user/grok_prompt_forge/
//   library.json) with export / import and template persons; person_1..6 and
//   style_1..2 follow it
// - Prompt Writer · Persons chooses the persons outside the writer nodes; while
//   a writer's `persons` input is connected, its own person_1..6 are locked
// - Prompt Writer · System Prompt Library chooses the system prompt from the whole
//   library (filters, large editor, "Save as...", "Delete"); while it is connected
//   in mode "replace", the writer's own system_prompt is locked
// - "Load from archive..." puts an archived prompt into the text field
// - Prompt Writer · Show Prompt shows a text with its word / tag / sentence / character
//   count (display only, never re-runs anything)
// - selected persons / style blocks get a red / blue field background
// - two filter boxes above "preset" narrow its list by type and task (display only)
// - the language switch at the top shows the nodes in English or German
//   (display only, English after every page load; see grok_prompt_forge_i18n.js)

import { LANGUAGES, LOCAL_TEXT_DE, NODE_TEXT_DE, PERSONS_TEXT_DE, SHOW_TEXT_DE, STRINGS,
         SYSTEM_TEXT_DE } from "./grok_prompt_forge_i18n.js";

const { app } = window.comfyAPI.app;
const { api } = window.comfyAPI.api;

const NODE = "GrokPromptForge";
const LOCAL_NODE = "LocalPromptForgeGGUF"; // same presets, persons and archive, local model
const SHOW_NODE = "GrokShowPrompt";
const PERSONS_NODE = "PromptWriterPersons"; // chooses the persons for one or more writer nodes
const FORGE_NODES = [NODE, LOCAL_NODE];
const SYSTEM_NODE = "PromptWriterSystemPrompt"; // the system prompt library
const OUR_NODES = [...FORGE_NODES, SHOW_NODE, PERSONS_NODE, SYSTEM_NODE];
const TEXTS_DE = {
  [NODE]: NODE_TEXT_DE,
  [LOCAL_NODE]: { ...NODE_TEXT_DE, ...LOCAL_TEXT_DE },
  [SHOW_NODE]: SHOW_TEXT_DE,
  [PERSONS_NODE]: PERSONS_TEXT_DE,
  [SYSTEM_NODE]: SYSTEM_TEXT_DE,
};
const FIELDS = ["system_prompt", "negative_prompt", "temperature", "top_p", "max_tokens"];
const WORD_FIELDS = ["min_words", "max_words"];
const TITLE = "Prompt Writer";
const CUSTOM = "Custom system prompt"; // built-in preset name, see builtin_presets.py
const LANG_WIDGET = "grok_language";

// ----------------------------------------------------------------- language
// Every page load starts in English; German lasts until the page is reloaded.
let lang = "en";

function t(key, ...args) {
  const value = STRINGS[lang][key] ?? STRINGS.en[key];
  return typeof value === "function" ? value(...args) : value;
}

function specTooltip(node, name) {
  const spec = node.constructor.nodeData?.input;
  return (spec?.required?.[name] ?? spec?.optional?.[name])?.[1]?.tooltip;
}

// Tooltips of the input sockets are not read from the node but from ComfyUI's
// node definition store, so they are switched there. That store is internal
// and partly read-only: every write goes through Reflect.set, which returns
// false instead of throwing, so a later ComfyUI version can only leave these
// tooltips English - never break loading a workflow.
const enTooltips = new Map(); // "type/input" -> English tooltip

function applyDefinitionTexts(type, texts) {
  try {
    const vueApp = document.querySelector("#vue-app")?.__vue_app__;
    const def = vueApp?.config.globalProperties.$pinia?._s.get("nodeDef")?.nodeDefsByName?.[type];
    const de = lang === "de";
    for (const [name, spec] of Object.entries(def?.inputs || {})) {
      const text = texts[name];
      if (!text?.tooltip || !spec) continue;
      const key = `${type}/${name}`;
      if (!enTooltips.has(key)) enTooltips.set(key, spec.tooltip);
      Reflect.set(spec, "tooltip", de ? text.tooltip : enTooltips.get(key));
    }
  } catch (e) {
    console.debug(`[${TITLE}] socket tooltips not translated:`, e);
  }
}

// Labels and tooltips of one node in the current language. Only what is shown
// changes: widget names, values and the saved workflow stay the same. A
// translation problem must never stop a node or workflow from loading.
function applyLanguage(node) {
  try {
    translateNode(node);
  } catch (e) {
    console.warn(`[${TITLE}] language switch failed for this node:`, e);
  }
}

function translateNode(node) {
  const de = lang === "de";
  const type = OUR_NODES.find((t) => isType(node, t));
  const isShow = type === SHOW_NODE;
  const texts = TEXTS_DE[type];
  applyDefinitionTexts(type, texts);
  for (const w of node.widgets || []) {
    if (w._grokText) {
      w.label = t(w._grokText);
      if (w._grokTip) w.tooltip = t(w._grokTip);
      continue;
    }
    const text = texts[w.name];
    if (!text) continue;
    // remember the English texts once, to switch back to them
    w._grokEn ??= { label: w.label,
                    tooltip: w._grokDetails ? specTooltip(node, w.name) : w.tooltip ?? specTooltip(node, w.name),
                    placeholder: w.inputEl?.placeholder };
    w.label = de ? text.label : w._grokEn.label;
    if (!WORD_FIELDS.includes(w.name)) w.tooltip = de ? text.tooltip : w._grokEn.tooltip;
    if (w.inputEl) w.inputEl.placeholder = de ? text.label : w._grokEn.placeholder;
  }
  const slots = [...(node.inputs || []).filter((i) => !i.widget).map((i) => [i, i.name]),
                 ...(node.outputs || []).map((o) => [o, `output:${o.name}`])];
  for (const [slot, key] of slots) { // widget inputs follow their widget
    const text = texts[key];
    if (!text) continue;
    // slot labels are saved with the workflow: only undo our own German label
    if (de) slot.label = text.label;
    else if (slot.label === text.label) slot.label = undefined;
  }
  if (isShow) renderShown(node);
  else if (type === SYSTEM_NODE) {
    showSystemFilters(node);
    refreshSystemChoices(node);
  } else if (FORGE_NODES.includes(type)) {
    showFilters(node);
    showWordHint(node);
    lockPersons(node);
  }
  node.setDirtyCanvas?.(true, true);
}

function setLanguage(value) {
  lang = value === "de" ? "de" : "en";
  for (const node of allNodes()) {
    const w = widget(node, LANG_WIDGET);
    if (w) w.value = LANGUAGES[lang];
    applyLanguage(node);
  }
}

// The switch sits at the very top and is never saved with the workflow, so the
// positions of the saved widget values do not change.
function addLanguageSwitch(node) {
  const w = node.addWidget("combo", LANG_WIDGET, LANGUAGES[lang], (value) => {
    setLanguage(Object.keys(LANGUAGES).find((k) => LANGUAGES[k] === value) ?? "en");
  }, { values: Object.values(LANGUAGES), serialize: false });
  w.serialize = false;
  w.label = STRINGS.en.language;
  node.widgets.splice(node.widgets.indexOf(w), 1);
  node.widgets.unshift(w);
}

// ------------------------------------------------------------------ presets
let presetsPromise = null;
function loadPresets(force = false) {
  if (force || !presetsPromise) {
    presetsPromise = api
      .fetchApi("/grok_prompt_forge/presets")
      .then((r) => r.json())
      .then((d) => d.presets || [])
      .catch((e) => {
        console.warn(`[${TITLE}] presets not available:`, e);
        presetsPromise = null;
        return [];
      });
  }
  return presetsPromise;
}

function widget(node, name) {
  return node.widgets?.find((w) => w.name === name);
}

const isType = (n, type) => n.comfyClass === type || n.type === type;

function graphNodes() {
  const graph = app.graph;
  return graph?._nodes ?? graph?.nodes ?? [];
}

function forgeNodes() {
  return graphNodes().filter((n) => FORGE_NODES.some((t) => isType(n, t)));
}

function allNodes() {
  return graphNodes().filter((n) => OUR_NODES.some((t) => isType(n, t)));
}

// nodes with person_1..6 / style_1..2 selection boxes
function libraryNodes() {
  return graphNodes().filter((n) => [...FORGE_NODES, PERSONS_NODE].some((t) => isType(n, t)));
}

function toast(severity, summary, detail) {
  const toaster = app.extensionManager?.toast;
  if (toaster?.add) toaster.add({ severity, summary, detail, life: 4000 });
  else console.log(`[${TITLE}] ${summary}: ${detail ?? ""}`);
}

async function askName(defaultValue) {
  const dialog = app.extensionManager?.dialog;
  if (dialog?.prompt) {
    return dialog.prompt({ title: t("savePresetTitle"), message: t("presetName"), defaultValue });
  }
  return window.prompt(t("presetName"), defaultValue);
}

async function confirmBox(message) {
  const dialog = app.extensionManager?.dialog;
  if (dialog?.confirm) return dialog.confirm({ title: TITLE, message });
  return window.confirm(message);
}

function setValue(node, name, value) {
  const w = widget(node, name);
  if (!w || value === undefined || value === null) return;
  w.value = value;
  w.callback?.(value);
}

const presetText = (preset, key) => (lang === "de" && preset?.[`${key}_de`]) || preset?.[key] || "";

// min_words / max_words: the tooltip names the length the selected preset's
// target model recommends.
async function showWordHint(node) {
  const name = widget(node, "preset")?.value;
  const preset = (await loadPresets()).find((p) => p.name === name);
  const words = presetText(preset, "words");
  const hint = words ? t("recommended", name, words) : t("noLength");
  for (const f of WORD_FIELDS) {
    const w = widget(node, f);
    if (!w) continue;
    // the general explanation is in the node definition, not on the widget
    const base = lang === "de" ? NODE_TEXT_DE[f].tooltip : specTooltip(node, f) ?? "";
    w.tooltip = `${hint}\n\n${base}`;
  }
}

async function applyPreset(node, name, announce = false) {
  const preset = (await loadPresets()).find((p) => p.name === name);
  if (!preset) return;
  for (const f of FIELDS) setValue(node, f, preset[f]);
  await showWordHint(node);
  node.setDirtyCanvas?.(true, true);
  const description = presetText(preset, "description");
  if (announce && description) {
    const words = presetText(preset, "words");
    toast("info", name, description + (words ? `\n${t("length")}: ${words}.` : ""));
  }
}

// ------------------------------------------------------------ preset filter
// Three selection boxes above "preset" narrow its list by type, task and content
// (SFW / NSFW: presets whose system prompt has its own content section). Display
// only: the choice lives in node.properties (saved with the workflow, never sent
// with the prompt) and the selected preset always stays in the list.
const FILTERS = {
  group: { widget: "grok_filter_group", label: "filterType", tip: "filterTypeTip",
           keys: ["all", "image", "edit", "video", "tools", "own"] },
  task: { widget: "grok_filter_task", label: "filterTask", tip: "filterTaskTip",
          keys: ["all", "generation", "caption"] },
  content: { widget: "grok_filter_content", label: "filterContent", tip: "filterContentTip",
             keys: ["all", "sfw", "nsfw"] },
};
const optionKey = (key) => `opt_${key}`;
const presetGroup = (p) => (p.builtin ? p.group || "tools" : "own");
const presetTask = (p) => (p.name.startsWith("Generation ▸") ? "generation"
  : p.name.startsWith("Caption ▸") ? "caption" : "other");
// "sfw" / "nsfw" from the system prompt's own content section (as forge_node does)
const CONTENT_HEADING = /^## Content: (SFW|NSFW)\b/m;
const textContent = (text) => (CONTENT_HEADING.exec(String(text ?? ""))?.[1] ?? "").toLowerCase();
const presetContent = (p) => p.content || textContent(p.system_prompt);

// Up to 1.1.0 "Generation ▸ X" was called "Idea ▸ X", and presets split into
// "· SFW" / "· NSFW" in 1.7.0 had no suffix before (their old name now means the SFW
// one): a loaded workflow shows the new name. Only the label changes - the values
// in the node's fields stay.
const LEGACY = ["Idea ▸ ", "Generation ▸ "];
function renameLegacyPreset(node, list) {
  const w = widget(node, "preset");
  if (!w || typeof w.value !== "string" || list.some((p) => p.name === w.value)) return;
  const name = w.value.startsWith(LEGACY[0]) ? LEGACY[1] + w.value.slice(LEGACY[0].length) : w.value;
  const renamed = list.find((p) => p.name === name || (p.renamed_from || []).includes(name));
  if (renamed) w.value = renamed.name;
}

function filterValue(node, which) {
  const value = node.properties?.presetFilter?.[which];
  return FILTERS[which].keys.includes(value) ? value : "all";
}

function presetChoices(node, list) {
  const group = filterValue(node, "group");
  const task = filterValue(node, "task");
  const content = filterValue(node, "content");
  const names = list
    .filter((p) => (group === "all" || presetGroup(p) === group) && (task === "all" || presetTask(p) === task)
      && (content === "all" || presetContent(p) === content))
    .map((p) => p.name);
  const current = widget(node, "preset")?.value;
  return current === undefined || names.includes(current) ? names : [current, ...names];
}

// Shows the filter boxes in the current language with the node's current choice.
function showFilters(node) {
  for (const [which, spec] of Object.entries(FILTERS)) {
    const w = widget(node, spec.widget);
    if (!w) continue;
    w.options.values = spec.keys.map((k) => t(optionKey(k)));
    w.value = t(optionKey(filterValue(node, which)));
  }
}

function addFilters(node) {
  const presetWidget = widget(node, "preset");
  if (!presetWidget) return;
  for (const [which, spec] of Object.entries(FILTERS)) {
    const w = node.addWidget("combo", spec.widget, t(optionKey("all")), (value) => {
      // the shown value is translated: find its key in either language
      const key = spec.keys.find((k) => Object.values(STRINGS).some((s) => s[optionKey(k)] === value)) ?? "all";
      node.properties ??= {};
      node.properties.presetFilter = { ...node.properties.presetFilter, [which]: key };
      refreshPresetChoices(node);
    }, { values: [], serialize: false });
    w.serialize = false;
    w._grokText = spec.label;
    w._grokTip = spec.tip;
    node.widgets.splice(node.widgets.indexOf(w), 1);
    node.widgets.splice(node.widgets.indexOf(presetWidget), 0, w);
  }
  showFilters(node);
}

async function refreshPresetChoices(node) {
  const w = widget(node, "preset");
  const list = await loadPresets();
  if (!w || !list.length) return;
  renameLegacyPreset(node, list);
  w.options.values = presetChoices(node, list);
  node.setDirtyCanvas?.(true, true);
}

// Show the new preset list on every Prompt Writer node; each keeps its value and filter.
function updatePresetLists(list) {
  for (const node of forgeNodes()) {
    const w = widget(node, "preset");
    if (!w) continue;
    w.options.values = presetChoices(node, list);
    node.setDirtyCanvas?.(true, true);
  }
}

async function savePreset(node) {
  const current = widget(node, "preset")?.value ?? "";
  const list = await loadPresets();
  const name = (await askName(current))?.trim();
  if (!name) return;
  const existing = list.find((p) => p.name === name);
  if (existing) {
    const what = existing.builtin ? t("overwriteBuiltin", name) : t("overwriteOwn", name);
    if (!(await confirmBox(what))) return;
  }
  const values = { description: existing?.description ?? "" };
  for (const f of FIELDS) values[f] = widget(node, f)?.value;
  const resp = await api.fetchApi("/grok_prompt_forge/presets", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, values }),
  });
  const data = await resp.json();
  if (!resp.ok) return toast("error", t("presetNotSaved"), data.error);
  presetsPromise = Promise.resolve(data.presets);
  widget(node, "preset").value = name;
  updatePresetLists(data.presets); // after the value: it stays in the list whatever the filter
  toast("success", t("presetSaved"), name);
}

async function deletePreset(node) {
  const name = widget(node, "preset")?.value;
  const preset = (await loadPresets()).find((p) => p.name === name);
  if (!preset) return;
  if (preset.builtin && !preset.overridden) {
    return toast("info", t("builtinPreset"), t("builtinCannotDelete", name));
  }
  const question = preset.builtin ? t("discardOverride", name) : t("deleteOwnPreset", name);
  if (!(await confirmBox(question))) return;
  const resp = await api.fetchApi("/grok_prompt_forge/presets/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  const data = await resp.json();
  if (!resp.ok) return toast("error", t("presetNotDeleted"), data.error);
  presetsPromise = Promise.resolve(data.presets);
  if (preset.builtin) {
    await applyPreset(node, name);
  } else {
    // keep the values on the node; they are now simply custom values
    widget(node, "preset").value = CUSTOM;
  }
  updatePresetLists(data.presets);
  toast("success", preset.builtin ? t("builtinRestored") : t("presetDeleted"), name);
}

async function refreshModels(node) {
  const resp = await api.fetchApi("/grok_prompt_forge/models?refresh=1");
  const data = await resp.json();
  const models = data.models || [];
  for (const n of forgeNodes()) {
    const w = widget(n, "model");
    if (w && models.length) w.options.values = models.includes(w.value) ? models : [w.value, ...models];
  }
  node.setDirtyCanvas?.(true, true);
  if (!resp.ok) toast("warn", t("modelsNotRefreshed"), data.error);
  else toast("success", t("modelsRefreshed"), t("nModels", models.length));
}

// textKey: key in STRINGS for the button's label in the current language
function addButton(node, textKey, handler) {
  const w = node.addWidget("button", STRINGS.en[textKey], null, () => {
    handler(node).catch((e) => toast("error", t(textKey), String(e)));
  });
  w.serialize = false;
  w.options = { ...(w.options || {}), serialize: false };
  w._grokText = textKey;
  return w;
}

// ----------------------------------------------- selected persons / styles
// person_N and style_N get a coloured background while something is selected,
// the normal one at "(none)". Display only: the colour comes from a getter on
// the widget, so it follows every change at once and is never saved.
const SELECTED_COLORS = { person: "#7a2323", style: "#1f3b6e" };

function inheritedGetter(obj, prop) {
  for (let p = Object.getPrototypeOf(obj); p; p = Object.getPrototypeOf(p)) {
    const d = Object.getOwnPropertyDescriptor(p, prop);
    if (d?.get) return d.get;
  }
  return null;
}

let libraryLoading = null;

function markSelections(node) {
  // the person details on hover need the library once
  libraryLoading ??= fetchLibrary().catch((e) => {
    console.debug(`[${TITLE}] library not loaded:`, e);
    libraryLoading = null;
  });
  for (const [kind, spec] of Object.entries(LIBRARY)) {
    for (const slot of spec.slots) {
      const w = widget(node, slot);
      if (!w || w._grokMarked) continue;
      const normal = inheritedGetter(w, "background_color");
      try {
        Object.defineProperty(w, "background_color", {
          configurable: true,
          get() {
            if (this.value && this.value !== NONE && !this.disabled) return SELECTED_COLORS[kind];
            return normal ? normal.call(this) : window.LiteGraph?.WIDGET_BGCOLOR;
          },
        });
        w._grokMarked = true;
      } catch (e) {
        console.debug(`[${TITLE}] could not colour ${slot}:`, e); // colour is optional
      }
      if (kind === "person") showPersonDetails(node, w);
    }
  }
}

// The tooltip of person_N shows the selected person's name, gender, trigger and
// description above the field's own explanation. The explanation set by the
// language switch is kept as the base; the rest is read at hover time.
function showPersonDetails(node, w) {
  try {
    Object.defineProperty(w, "tooltip", {
      configurable: true,
      get() {
        const details = this.value && this.value !== NONE ? personDetails(this.value) : "";
        return [this._grokLocked ? t("personsLocked") : "", details,
                this._grokBaseTip ?? specTooltip(node, this.name)].filter(Boolean).join("\n\n");
      },
      set(value) { this._grokBaseTip = value; },
    });
    w._grokDetails = true;
  } catch (e) {
    console.debug(`[${TITLE}] no person details on ${w.name}:`, e); // details are optional
  }
}

// While the `persons` input of a writer node is connected, its own person_1..6
// are locked (greyed out, ignored): Prompt Writer · Persons chooses them.
function lockPersons(node) {
  const locked = !!node.inputs?.some((i) => i.name === "persons" && i.link != null);
  for (const slot of LIBRARY.person.slots) {
    const w = widget(node, slot);
    if (!w) continue;
    w.disabled = locked;
    w._grokLocked = locked; // shown at the top of the tooltip
  }
  node.setDirtyCanvas?.(true, true);
}

// ------------------------------------------------------------------ dialogs
// Plain DOM modal in ComfyUI's colours. It sits below ComfyUI's own dialogs
// (z-index 1000), so confirm boxes and toasts appear on top of it.
const NONE = "(none)";
const RECAST = "Recast ▸ Swap persons"; // built-in preset, with " · SFW" / " · NSFW" (builtin_presets.py)

function el(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  const { style, ...rest } = props;
  Object.assign(e, rest);
  if (style) Object.assign(e.style, style);
  for (const c of children) e.append(c);
  return e;
}

const INPUT_STYLE = {
  width: "100%", boxSizing: "border-box", padding: "6px 8px", borderRadius: "6px",
  border: "1px solid var(--border-color, #555)", background: "var(--comfy-input-bg, #222)",
  color: "var(--input-text, #ddd)", font: "inherit",
};
const BUTTON_STYLE = {
  padding: "6px 12px", borderRadius: "6px", border: "1px solid var(--border-color, #555)",
  background: "var(--comfy-input-bg, #333)", color: "var(--input-text, #ddd)", cursor: "pointer",
};
const HINT_STYLE = { fontSize: "12px", opacity: 0.7, margin: "2px 0 10px" };

function button(label, onclick, extra = {}) {
  return el("button", { textContent: label, onclick, style: { ...BUTTON_STYLE, ...extra } });
}

function modal(title, width = "820px") {
  const overlay = el("div", { style: {
    position: "fixed", inset: "0", background: "rgba(0,0,0,0.5)", zIndex: 1000,
    display: "flex", alignItems: "center", justifyContent: "center" } });
  const body = el("div", { style: { padding: "14px", overflow: "auto", flex: "1" } });
  const close = () => { overlay.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => {
    // Escape closes unless one of ComfyUI's own dialogs is open on top
    if (e.key === "Escape" && !document.querySelector(".p-dialog")) close();
  };
  const panel = el("div", { style: {
    width, maxWidth: "95vw", maxHeight: "90vh", display: "flex", flexDirection: "column",
    background: "var(--comfy-menu-bg, #2a2a2a)", color: "var(--fg-color, #ddd)",
    border: "1px solid var(--border-color, #555)", borderRadius: "10px",
    boxShadow: "0 10px 40px rgba(0,0,0,0.5)", fontSize: "14px" } },
    el("div", { style: { display: "flex", alignItems: "center", padding: "10px 14px",
      borderBottom: "1px solid var(--border-color, #555)" } },
      el("b", { textContent: title, style: { flex: "1" } }),
      button("✕", close, { padding: "2px 8px" })),
    body);
  overlay.append(panel);
  overlay.addEventListener("mousedown", (e) => { if (e.target === overlay) close(); });
  document.addEventListener("keydown", onKey);
  document.body.append(overlay);
  return { body, close };
}

// -------------------------------------------------- persons & style blocks
const LIBRARY = {
  person: {
    tab: "tabPersons", slots: ["person_1", "person_2", "person_3", "person_4", "person_5", "person_6"],
    fields: [
      { key: "name", label: "promptNameLabel", hint: "promptNameHint", rows: 1 },
      { key: "gender", label: "genderLabel", hint: "genderHint", choices: ["", "m", "f"] },
      { key: "trigger", label: "triggerLabel", hint: "triggerHint", rows: 1 },
      { key: "description", label: "descriptionLabel", hint: "descriptionHint", rows: 5 },
      { key: "voice", label: "voiceLabel", hint: "voiceHint", rows: 2 },
    ],
  },
  style: {
    tab: "tabStyles", slots: ["style_1", "style_2"],
    fields: [{ key: "text", label: "textLabel", hint: "textHint", rows: 6 }],
  },
};

// The library as last loaded, for the person details shown on hover.
let libraryCache = null;
let photoLabels = new Set(); // persons that have a photo
let photoVersion = 0; // changes with every upload, so the browser reloads the picture

async function fetchLibrary() {
  const data = await (await api.fetchApi("/grok_prompt_forge/library")).json();
  libraryCache = data.library;
  photoLabels = new Set(data.images ?? []);
  return data;
}

function photoUrl(label) {
  return api.apiURL(`/grok_prompt_forge/person_image?name=${encodeURIComponent(label)}&v=${photoVersion}`);
}

// A chosen picture, scaled to at most 384 px on its long side, as a JPEG data URL.
async function scalePhoto(file) {
  const bitmap = await createImageBitmap(file);
  const k = Math.min(1, 384 / Math.max(bitmap.width, bitmap.height));
  const canvas = el("canvas", { width: Math.max(1, Math.round(bitmap.width * k)),
                                height: Math.max(1, Math.round(bitmap.height * k)) });
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close?.();
  return canvas.toDataURL("image/jpeg", 0.85);
}

// Floating card with the photo (if any) above the person's details. Used by the list
// in the persons dialog and by the person_N boxes on the nodes.
let photoPopup = null;
function hidePhotoPopup() {
  photoPopup?.remove();
  photoPopup = null;
}
function showPhotoPopup(label, x, y) {
  hidePhotoPopup();
  const text = personDetails(label);
  const hasPhoto = photoLabels.has(label);
  if (!hasPhoto && !text) return;
  const card = el("div", { style: {
    position: "fixed", zIndex: 10001, maxWidth: "320px", padding: "8px", borderRadius: "8px",
    background: "var(--comfy-menu-bg, #222)", color: "var(--input-text, #ddd)",
    border: "1px solid var(--border-color, #555)", boxShadow: "0 4px 16px rgba(0,0,0,.5)",
    fontSize: "12px", whiteSpace: "pre-wrap", pointerEvents: "none", left: "0px", top: "0px" } });
  if (hasPhoto) {
    card.append(el("img", { src: photoUrl(label), style: {
      display: "block", maxWidth: "304px", maxHeight: "300px", borderRadius: "6px", margin: "0 auto 8px" } }));
  }
  if (text) card.append(text);
  document.body.append(card);
  photoPopup = card;
  const place = () => {
    const r = card.getBoundingClientRect();
    card.style.left = `${Math.max(4, Math.min(x + 16, window.innerWidth - r.width - 4))}px`;
    card.style.top = `${Math.max(4, Math.min(y + 12, window.innerHeight - r.height - 4))}px`;
  };
  place();
  card.querySelector("img")?.addEventListener("load", place);
}

// Hover over a person_N box on a node: the card appears after a short pause.
function installPhotoHover() {
  const canvas = app.canvas?.canvas;
  if (!canvas || canvas._pwPhotoHover) return;
  canvas._pwPhotoHover = true;
  let timer = null;
  const personSlots = LIBRARY.person.slots;
  const stop = () => { clearTimeout(timer); hidePhotoPopup(); };
  canvas.addEventListener("pointermove", (ev) => {
    stop();
    const { clientX: x, clientY: y } = ev;
    timer = setTimeout(() => {
      try {
        const node = app.canvas.node_over;
        const pos = app.canvas.graph_mouse;
        if (!node || !pos || !libraryNodes().includes(node)) return;
        const w = node.getWidgetOnPos?.(pos[0], pos[1], true);
        if (!w || !personSlots.includes(w.name) || !w.value || w.value === NONE) return;
        if (photoLabels.has(w.value)) showPhotoPopup(w.value, x, y);
      } catch (e) {
        console.debug(`[${TITLE}] no photo on hover:`, e); // the photo is optional
      }
    }, 450);
  });
  canvas.addEventListener("pointerleave", stop);
  canvas.addEventListener("pointerdown", stop);
  canvas.addEventListener("wheel", stop, { passive: true });
}

// Name, gender, trigger and description of a person entry, by its label.
function personDetails(label) {
  const entry = libraryCache?.persons?.[label];
  if (!entry) return "";
  const gender = entry.gender ? ` (${t(`gender_${entry.gender}`)})` : "";
  const group = (entry.description || "").toLowerCase().startsWith("a group of"); // see forge_node.is_group
  return [group ? `${t("groupHover")}${gender}` : `${t("promptNameLabel")}: ${entry.name || label}${gender}`,
          entry.trigger ? `${t("triggerLabel")}: ${entry.trigger}` : "",
          entry.description].filter(Boolean).join("\n");
}

// Show the new name lists on every node; renamed / deleted entries are followed.
function updateLibraryLists(data, kind, renamed = null) {
  libraryCache = data.library;
  if (data.images) photoLabels = new Set(data.images);
  const lists = { person: data.persons, style: data.styles };
  for (const node of libraryNodes()) {
    for (const k of Object.keys(LIBRARY)) {
      for (const slot of LIBRARY[k].slots) {
        const w = widget(node, slot);
        if (!w) continue;
        if (k === kind && renamed && w.value === renamed.from) w.value = renamed.to ?? NONE;
        w.options.values = lists[k].includes(w.value) ? lists[k] : [w.value, ...lists[k]];
      }
    }
    node.setDirtyCanvas?.(true, true);
  }
}

// "Peter" -> "P3ter": the first a, e, i or o becomes 4, 3, 1 or 0, so the name
// works as a trigger (same rule as the template persons).
const DIGITS = { a: "4", e: "3", i: "1", o: "0" };
const triggerName = (label) => label.replace(/[aeio]/i, (c) => DIGITS[c.toLowerCase()]);

// A new person is filled in from its label as you type it: name and trigger in
// trigger form, gender male, a description that opens with the name. A field
// you change yourself is left alone; renaming also renames the name in the
// description (and in the trigger, while it equals the name).
function fillPersonDefaults(labelInput, inputs, isNew) {
  const auto = { name: isNew, trigger: isNew, description: isNew };
  for (const key of Object.keys(auto)) {
    inputs[key].addEventListener("input", () => { auto[key] = false; });
  }
  if (isNew) inputs.gender.value = "m";
  let lastName = inputs.name.value;
  const opening = () => `${inputs.name.value} is a ${inputs.gender.value === "f" ? "woman" : "man"} `;
  const follow = () => {
    const name = inputs.name.value;
    if (auto.trigger || (lastName && inputs.trigger.value === lastName)) inputs.trigger.value = name;
    if (auto.description) inputs.description.value = name ? opening() : "";
    else if (lastName && name && lastName !== name) {
      inputs.description.value = inputs.description.value.split(lastName).join(name);
    }
    lastName = name;
  };
  labelInput.addEventListener("input", () => {
    if (auto.name) inputs.name.value = triggerName(labelInput.value.trim());
    follow();
  });
  inputs.name.addEventListener("input", follow);
  inputs.gender.addEventListener("change", () => { if (auto.description) follow(); });
}

async function postJson(url, body) {
  const resp = await api.fetchApi(url, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
  return data;
}

async function openLibrary(node, startKind = "person") {
  let data = await fetchLibrary();
  let kind = startKind;
  let selected = null; // name being edited, null = new entry
  const { body } = modal(t("libTitle"));

  const tabs = el("div", { style: { display: "flex", gap: "6px", marginBottom: "12px" } });
  const main = el("div", { style: { display: "flex", gap: "14px", minHeight: "360px" } });
  const list = el("div", { style: { width: "220px", flexShrink: 0, display: "flex",
    flexDirection: "column", gap: "4px", overflow: "auto", maxHeight: "60vh" } });
  const form = el("div", { style: { flex: "1" } });
  const footer = el("div", { style: { display: "flex", gap: "8px", marginTop: "12px",
    borderTop: "1px solid var(--border-color, #555)", paddingTop: "10px", alignItems: "center" } });
  main.append(list, form);
  body.append(tabs, main, footer);

  const entries = () => data.library[kind === "person" ? "persons" : "styles"];

  function renderTabs() {
    tabs.replaceChildren(...Object.entries(LIBRARY).map(([k, spec]) =>
      button(t(spec.tab), () => { kind = k; selected = null; render(); },
        k === kind ? { borderColor: "var(--p-primary-color, #4a90e2)", fontWeight: "bold" } : {})));
  }

  function renderList() {
    const names = Object.keys(entries()).sort((a, b) => a.localeCompare(b));
    hidePhotoPopup();
    list.replaceChildren(
      button(t("newEntry"), () => { selected = null; renderForm(); }, { textAlign: "left", flexShrink: "0" }),
      ...names.map((n) => {
        // flexShrink 0: in this column a long list would otherwise squeeze the buttons
        // below their text height instead of scrolling
        const b = button(n, () => { selected = n; renderForm(); }, {
          textAlign: "left", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
          flexShrink: "0",
          ...(n === selected ? { borderColor: "var(--p-primary-color, #4a90e2)" } : {}) });
        if (kind === "person") {
          // photo and details on hover; without a photo the plain tooltip is enough
          if (photoLabels.has(n)) {
            b.addEventListener("pointerenter", (ev) => showPhotoPopup(n, ev.clientX, ev.clientY));
            b.addEventListener("pointerleave", hidePhotoPopup);
          } else {
            b.title = personDetails(n);
          }
        }
        return b;
      }),
      names.length ? "" : el("div", { textContent: t("nothingSaved"), style: HINT_STYLE }));
  }

  // the photo of the person being edited: choose, replace, remove (saved at once)
  function photoRow() {
    const label = selected;
    const row = el("div", { style: { margin: "0 0 10px" } }, el("label", { textContent: t("photoLabel") }));
    if (!label) {
      row.append(el("div", { textContent: t("photoHintNew"), style: HINT_STYLE }));
      return row;
    }
    const has = photoLabels.has(label);
    const fileInput = el("input", { type: "file", accept: "image/*", style: { display: "none" } });
    fileInput.onchange = async () => {
      const file = fileInput.files?.[0];
      fileInput.value = "";
      if (!file) return;
      try {
        const res = await postJson("/grok_prompt_forge/person_image", { name: label, image: await scalePhoto(file) });
        photoVersion++;
        data = res;
        updateLibraryLists(data, null);
        renderForm();
      } catch (e) { toast("error", t("photoFailed"), String(e.message ?? e)); }
    };
    const remove = button(t("photoRemove"), async () => {
      try {
        data = await postJson("/grok_prompt_forge/person_image/delete", { name: label });
        updateLibraryLists(data, null);
        renderForm();
      } catch (e) { toast("error", t("photoFailed"), String(e.message ?? e)); }
    });
    remove.disabled = !has;
    remove.style.opacity = has ? 1 : 0.4;
    row.append(
      el("div", { style: { display: "flex", gap: "10px", alignItems: "center", margin: "4px 0" } },
        has ? el("img", { src: photoUrl(label), style: { height: "72px", maxWidth: "120px",
          objectFit: "cover", borderRadius: "6px" } }) : "",
        button(t("photoChoose"), () => fileInput.click()), remove, fileInput),
      el("div", { textContent: t("photoHint"), style: HINT_STYLE }));
    return row;
  }

  function renderForm() {
    renderList();
    const spec = LIBRARY[kind];
    const values = selected ? entries()[selected] : {};
    const isPerson = kind === "person";
    const nameInput = el("input", { value: selected ?? "",
      placeholder: t(isPerson ? "namePlaceholderPerson" : "namePlaceholderStyle"), style: INPUT_STYLE });
    const inputs = {};
    const rows = [el("label", { textContent: t("name") }), nameInput,
      el("div", { textContent: t(isPerson ? "nameHintPerson" : "nameHintStyle"), style: HINT_STYLE })];
    for (const f of spec.fields) {
      let input;
      if (f.choices) {
        input = el("select", { style: INPUT_STYLE },
          ...f.choices.map((c) => el("option", { value: c, textContent: t(`${f.key}_${c || "none"}`) })));
        input.value = values[f.key] ?? "";
      } else if (f.rows > 1) {
        input = el("textarea", { value: values[f.key] ?? "", rows: f.rows, style: { ...INPUT_STYLE, resize: "vertical" } });
      } else {
        input = el("input", { value: values[f.key] ?? "", style: INPUT_STYLE });
      }
      input.title = t(f.hint);
      inputs[f.key] = input;
      rows.push(el("label", { textContent: t(f.label) }), input, el("div", { textContent: t(f.hint), style: HINT_STYLE }));
    }
    if (isPerson) fillPersonDefaults(nameInput, inputs, !selected);
    if (isPerson) rows.push(photoRow());
    const save = button(t("save"), async () => {
      try {
        const vals = Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.value]));
        const res = await postJson("/grok_prompt_forge/library",
          { kind, name: nameInput.value, values: vals, old_name: selected });
        const renamed = selected && selected !== res.name ? { from: selected, to: res.name } : null;
        data = res;
        selected = res.name;
        updateLibraryLists(data, kind, renamed);
        toast("success", t("saved"), res.name);
        renderForm();
      } catch (e) { toast("error", t("notSaved"), String(e.message ?? e)); }
    }, { fontWeight: "bold" });
    const del = button(t("delete"), async () => {
      if (!selected || !(await confirmBox(t("confirmDeleteEntry", selected)))) return;
      try {
        data = await postJson("/grok_prompt_forge/library/delete", { kind, name: selected });
        updateLibraryLists(data, kind, { from: selected, to: null });
        toast("success", t("deleted"), selected);
        selected = null;
        renderForm();
      } catch (e) { toast("error", t("notDeleted"), String(e.message ?? e)); }
    });
    del.disabled = !selected;
    del.style.opacity = selected ? 1 : 0.4;
    form.replaceChildren(...rows, el("div", { style: { display: "flex", gap: "8px" } }, save, del));
  }

  function renderFooter() {
    const fileInput = el("input", { type: "file", accept: ".json,application/json", style: { display: "none" } });
    fileInput.onchange = async () => {
      const file = fileInput.files?.[0];
      fileInput.value = "";
      if (!file) return;
      try {
        const payload = JSON.parse(await file.text());
        const lib = data.library;
        const clashes = ["persons", "styles"].flatMap((k) =>
          Object.keys(payload[k] || {}).filter((n) => n in lib[k]));
        let overwrite = false;
        if (clashes.length) {
          const shown = clashes.slice(0, 5).join(", ") + (clashes.length > 5 ? ", ..." : "");
          overwrite = await confirmBox(t("importClash", clashes.length, shown));
        }
        const res = await postJson("/grok_prompt_forge/library/import", { data: payload, overwrite });
        data = res;
        updateLibraryLists(data, null);
        toast("success", t("imported"), t("importResult", res.added, res.replaced, res.skipped));
        render();
      } catch (e) { toast("error", t("importFailed"), String(e.message ?? e)); }
    };
    const exportBtn = button(t("exportLibrary"), () => {
      const blob = new Blob([JSON.stringify(data.library, null, 2)], { type: "application/json" });
      const a = el("a", { href: URL.createObjectURL(blob), download: "grok_prompt_forge_library.json" });
      document.body.append(a);
      a.click();
      setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    });
    exportBtn.title = t("exportTitle");
    const importBtn = button(t("importLibrary"), () => fileInput.click());
    importBtn.title = t("importTitle");
    const templatesBtn = button(t("addTemplates"), async () => {
      try {
        const res = await postJson("/grok_prompt_forge/library/templates", {});
        data = res;
        updateLibraryLists(data, null);
        toast("success", t("templatesAdded"), t("templatesResult", res.added, res.skipped, res.updated ?? 0));
        kind = "person";
        render();
      } catch (e) { toast("error", t("templatesFailed"), String(e.message ?? e)); }
    });
    templatesBtn.title = t("templatesTitle");
    footer.replaceChildren(exportBtn, importBtn, templatesBtn, fileInput,
      el("div", { style: { ...HINT_STYLE, margin: "0 0 0 auto" }, textContent: t("storedIn") }));
  }

  function render() { renderTabs(); renderForm(); renderFooter(); }
  render();
}

// ---------------------------------------- Prompt Writer · System Prompt Library
// One selection box holds the whole library: the system prompts of the built-in
// presets, of your own presets and your saved system prompts (★, kept in
// ComfyUI/user/grok_prompt_forge/system_prompts.json). Choosing one puts its label
// and text into the node. Three filter boxes narrow the list. All of this is display
// only: the choice and the filters live in node.properties, the node sends only
// label, text and mode. "Save as..." asks for a name of your own (built-in presets
// are never overwritten), "Delete" removes only your own saved prompts.
const MARK = "★ ";
const SYS_LIBRARY = "grok_system_library";
const SYS_FILTERS = {
  group: { widget: "grok_sys_filter_group", label: "filterType", tip: "sysFilterTypeTip",
           keys: ["all", "image", "edit", "video", "tools", "own", "saved"] },
  task: { widget: "grok_sys_filter_task", label: "filterTask", tip: "sysFilterTaskTip",
          keys: ["all", "generation", "caption"] },
  content: { widget: "grok_sys_filter_content", label: "filterContent", tip: "sysFilterContentTip",
             keys: ["all", "sfw", "nsfw"] },
};
const cleanLabel = (label) => String(label ?? "").trim().replace(/^(★\s*)+/, "").trim();

async function fetchSystemPrompts() {
  return (await (await api.fetchApi("/grok_prompt_forge/system_prompts")).json()).prompts || {};
}

let savedPromptsPromise = null;
function loadSavedPrompts(force = false) {
  if (force || !savedPromptsPromise) {
    savedPromptsPromise = fetchSystemPrompts().catch((e) => {
      console.warn(`[${TITLE}] saved system prompts not available:`, e);
      savedPromptsPromise = null;
      return {};
    });
  }
  return savedPromptsPromise;
}

// [{ choice, label, text, group, task, content }] - your saved prompts first, then all presets
async function systemEntries() {
  const [list, saved] = await Promise.all([loadPresets(), loadSavedPrompts()]);
  return [
    ...Object.entries(saved).map(([label, text]) => ({
      choice: MARK + label, label, text, group: "saved", task: "any", content: textContent(text) })),
    ...list.filter((p) => p.system_prompt).map((p) => ({
      choice: p.name, label: p.name, text: p.system_prompt, group: presetGroup(p), task: presetTask(p),
      content: presetContent(p) })),
  ];
}

function sysFilterValue(node, which) {
  const value = node.properties?.systemFilter?.[which];
  return SYS_FILTERS[which].keys.includes(value) ? value : "all";
}

async function refreshSystemChoices(node) {
  const w = widget(node, SYS_LIBRARY);
  if (!w) return;
  const entries = await systemEntries();
  const group = sysFilterValue(node, "group");
  const task = sysFilterValue(node, "task");
  const content = sysFilterValue(node, "content");
  const choices = entries
    .filter((e) => (group === "all" || e.group === group)
      && (task === "all" || e.task === task || e.task === "any")
      && (content === "all" || e.content === content))
    .map((e) => e.choice);
  node._grokSysEntries = entries;
  const current = node.properties?.systemChoice;
  w.value = current && entries.some((e) => e.choice === current) ? current : t("sysChoose");
  w.options.values = choices.includes(w.value) || w.value === t("sysChoose") ? choices : [w.value, ...choices];
  node.setDirtyCanvas?.(true, true);
}

function systemNodes() {
  return graphNodes().filter((n) => isType(n, SYSTEM_NODE));
}

async function updateSystemLists() {
  await loadSavedPrompts(true);
  for (const node of systemNodes()) await refreshSystemChoices(node);
}

function showSystemFilters(node) {
  for (const [which, spec] of Object.entries(SYS_FILTERS)) {
    const w = widget(node, spec.widget);
    if (!w) continue;
    w.options.values = spec.keys.map((k) => t(optionKey(k)));
    w.value = t(optionKey(sysFilterValue(node, which)));
  }
  const lib = widget(node, SYS_LIBRARY);
  if (lib && !node.properties?.systemChoice) lib.value = t("sysChoose");
}

function chooseSystemPrompt(node, choice) {
  const entry = (node._grokSysEntries || []).find((e) => e.choice === choice);
  if (!entry) return;
  node.properties ??= {};
  node.properties.systemChoice = choice;
  setValue(node, "label", entry.label);
  setValue(node, "text", entry.text);
  node.setDirtyCanvas?.(true, true);
}

function setupSystemNode(node) {
  node.properties ??= {};
  const labelWidget = widget(node, "label");
  const added = [];
  for (const [which, spec] of Object.entries(SYS_FILTERS)) {
    const w = node.addWidget("combo", spec.widget, t(optionKey("all")), (value) => {
      const key = spec.keys.find((k) => Object.values(STRINGS).some((s) => s[optionKey(k)] === value)) ?? "all";
      node.properties.systemFilter = { ...node.properties.systemFilter, [which]: key };
      refreshSystemChoices(node);
    }, { values: [], serialize: false });
    w.serialize = false;
    w._grokText = spec.label;
    w._grokTip = spec.tip;
    added.push(w);
  }
  const lib = node.addWidget("combo", SYS_LIBRARY, t("sysChoose"), (value) => {
    chooseSystemPrompt(node, value);
  }, { values: [], serialize: false });
  lib.serialize = false;
  lib._grokText = "sysLibrary";
  lib._grokTip = "sysLibraryTip";
  added.push(lib);
  // above label / text / mode / save, below the language switch
  for (const w of added) node.widgets.splice(node.widgets.indexOf(w), 1);
  node.widgets.splice(node.widgets.indexOf(labelWidget), 0, ...added);

  addButton(node, "btnSystemEditor", openSystemEditor);
  addButton(node, "btnSystemSave", saveSystemPromptAs);
  addButton(node, "btnSystemDelete", deleteSystemPrompt);
  const min = node.computeSize();
  node.setSize([Math.max(node.size[0], min[0], 420), Math.max(node.size[1], min[1], 420)]);
}

async function openSystemEditor(node) {
  const { body, close } = modal(t("sysEditorTitle"), "1100px");
  const labelInput = el("input", { value: String(widget(node, "label")?.value ?? ""), style: INPUT_STYLE });
  const area = el("textarea", { value: String(widget(node, "text")?.value ?? ""), spellcheck: false, style: {
    ...INPUT_STYLE, height: "62vh", resize: "vertical", fontFamily: "ui-monospace, Consolas, monospace",
    fontSize: "13px", lineHeight: "1.45", whiteSpace: "pre-wrap" } });
  const counter = el("div", { style: { ...HINT_STYLE, margin: "6px 0 0" } });
  const count = () => {
    const [words, , , chars] = countText(area.value);
    counter.textContent = t("sysCount", words, chars, area.value ? area.value.split("\n").length : 0);
  };
  area.addEventListener("input", count);
  count();
  const apply = () => {
    setValue(node, "label", labelInput.value);
    setValue(node, "text", area.value);
    node.setDirtyCanvas?.(true, true);
  };
  body.append(
    el("div", { style: HINT_STYLE, textContent: t("sysEditorHint") }),
    el("div", { style: { fontWeight: "bold", margin: "4px 0" }, textContent: t("name") }), labelInput,
    el("div", { style: { fontWeight: "bold", margin: "10px 0 4px" }, textContent: t("textLabel") }), area,
    counter,
    el("div", { style: { display: "flex", gap: "8px", marginTop: "12px", justifyContent: "flex-end" } },
      button(t("sysCancel"), close),
      button(t("btnSystemSave"), async () => {
        apply();
        if (await saveSystemPromptAs(node)) close();
      }),
      button(t("sysApply"), () => { apply(); close(); }, { fontWeight: "bold" })));
  area.focus();
  area.setSelectionRange(0, 0); // start reading at the top
  area.scrollTop = 0;
}

async function askSystemName(defaultValue) {
  const dialog = app.extensionManager?.dialog;
  if (dialog?.prompt) {
    return dialog.prompt({ title: t("sysSaveTitle"), message: t("sysSaveName"), defaultValue });
  }
  return window.prompt(t("sysSaveName"), defaultValue);
}

// true when saved
async function saveSystemPromptAs(node) {
  const text = String(widget(node, "text")?.value ?? "");
  if (!text.trim()) { toast("warn", t("systemNotSaved"), t("sysEmptyText")); return false; }
  const builtins = new Set((await loadPresets()).filter((p) => p.builtin).map((p) => p.name));
  const current = cleanLabel(widget(node, "label")?.value);
  const name = cleanLabel(await askSystemName(builtins.has(current) ? "" : current));
  if (!name) return false;
  if (builtins.has(name)) { toast("warn", t("systemNotSaved"), t("sysBuiltinName", name)); return false; }
  const existing = await fetchSystemPrompts();
  if (name in existing && existing[name] !== text.trim() && !(await confirmBox(t("systemOverwrite", name)))) return false;
  try {
    await postJson("/grok_prompt_forge/system_prompts", { label: name, text });
  } catch (e) {
    toast("error", t("systemNotSaved"), String(e.message ?? e));
    return false;
  }
  setValue(node, "label", name);
  node.properties ??= {};
  node.properties.systemChoice = MARK + name;
  await updateSystemLists();
  toast("success", t("systemSaved"), name);
  return true;
}

async function deleteSystemPrompt(node) {
  const label = cleanLabel(widget(node, "label")?.value);
  const saved = await fetchSystemPrompts();
  if (!label || !(label in saved)) {
    const isPreset = (await loadPresets()).some((p) => p.name === label);
    return toast("info", t("systemNotInLibrary"), isPreset ? t("sysBuiltinNoDelete", label) : label);
  }
  if (!(await confirmBox(t("systemConfirmDelete", label)))) return;
  try {
    await postJson("/grok_prompt_forge/system_prompts/delete", { label });
  } catch (e) {
    return toast("error", t("notDeleted"), String(e.message ?? e));
  }
  for (const n of systemNodes()) {
    if (n.properties?.systemChoice === MARK + label) n.properties.systemChoice = "";
  }
  await updateSystemLists();
  toast("success", t("deleted"), label);
}

// While the `system` input of a writer node gets its text from a library node in
// mode "replace", the writer's own system_prompt is not used: it is greyed out and
// read-only. Checked on every draw, so it follows the mode, the text and the link.
function systemLocked(node) {
  const input = node.inputs?.find((i) => i.name === "system");
  if (input?.link == null) return false;
  const graph = node.graph ?? app.graph;
  const links = graph?.links;
  const link = links?.get?.(input.link) ?? links?.[input.link];
  const source = link && graph.getNodeById?.(link.origin_id);
  if (!source || !isType(source, SYSTEM_NODE) || source.mode === 2 || source.mode === 4) return false;
  return widget(source, "mode")?.value === "replace" && !!String(widget(source, "text")?.value ?? "").trim();
}

function lockSystemPrompt(node) {
  const w = widget(node, "system_prompt");
  if (!w) return;
  const locked = systemLocked(node);
  if (w._grokSysLocked === locked) return;
  w._grokSysLocked = locked;
  // not w.disabled: ComfyUI hides a disabled text box completely; this one stays
  // readable, greyed out and read-only
  const input = w.inputEl ?? w.element;
  if (input) {
    input.readOnly = locked;
    input.style.opacity = locked ? "0.4" : "";
    input.style.cursor = locked ? "not-allowed" : "";
    input.title = locked ? t("sysLocked") : "";
  }
  node.setDirtyCanvas?.(true, true);
}

function showSystemLock(node) {
  const w = widget(node, "system_prompt");
  if (!w || w._grokSysTip) return;
  try {
    Object.defineProperty(w, "tooltip", {
      configurable: true,
      get() {
        return [this._grokSysLocked ? t("sysLocked") : "",
                this._grokBaseTip ?? specTooltip(node, this.name)].filter(Boolean).join("\n\n");
      },
      set(value) { this._grokBaseTip = value; },
    });
    w._grokDetails = true; // translateNode reads the English text from the definition
    w._grokSysTip = true;
  } catch (e) {
    console.debug(`[${TITLE}] no lock note on system_prompt:`, e); // the note is optional
  }
}

// ------------------------------------------------------------------ archive
async function openArchive(node) {
  const { body, close } = modal(t("archiveTitle"), "900px");
  const search = el("input", { placeholder: t("archiveSearch"), style: INPUT_STYLE });
  const results = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px", marginTop: "10px" } });
  body.append(search, el("div", { style: HINT_STYLE, textContent: t("archiveHint") }), results);

  const use = async (entry, recast) => {
    if (recast) {
      // the SFW recast while the node is on an SFW preset, otherwise the NSFW one,
      // which keeps every explicit detail of the archived prompt
      const current = (await loadPresets()).find((p) => p.name === widget(node, "preset")?.value);
      const name = `${RECAST} · ${current && presetContent(current) === "sfw" ? "SFW" : "NSFW"}`;
      widget(node, "preset").value = name;
      await applyPreset(node, name);
      if (entry.negative_prompt) setValue(node, "negative_prompt", entry.negative_prompt);
    }
    setValue(node, "text", entry.prompt);
    node.setDirtyCanvas?.(true, true);
    close();
    toast("success", recast ? t("readyToRecast") : t("loadedIntoText"),
      recast ? t("recastHint") : entry.preset);
  };

  let timer = null;
  const load = async () => {
    const q = encodeURIComponent(search.value.trim());
    const data = await (await api.fetchApi(`/grok_prompt_forge/archive?limit=200&q=${q}`)).json();
    const entries = data.entries || [];
    results.replaceChildren(...(entries.length ? entries.map((e) => {
      const meta = [e.time, e.preset, e.persons?.length ? `${t("persons")}: ${e.persons.join(", ")}` : ""]
        .filter(Boolean).join(" · ");
      return el("div", { style: { border: "1px solid var(--border-color, #555)", borderRadius: "8px", padding: "8px" } },
        el("div", { textContent: meta, style: { fontSize: "12px", opacity: 0.7, marginBottom: "4px" } }),
        el("div", { textContent: e.prompt, title: e.prompt, style: { whiteSpace: "pre-wrap",
          display: "-webkit-box", WebkitLineClamp: "3", WebkitBoxOrient: "vertical", overflow: "hidden" } }),
        el("div", { style: { display: "flex", gap: "8px", marginTop: "6px" } },
          button(t("useAsText"), () => use(e, false)), button(t("recast"), () => use(e, true))));
    }) : [el("div", { style: HINT_STYLE, textContent: search.value ? t("nothingFound") : t("archiveEmpty") })]));
  };
  search.oninput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  await load();
  search.focus();
}

// --------------------------------------------------------- Prompt Writer · Show Prompt
// Shows the last text with its counts. Everything here is display only: the
// switch and the shown text live in node.properties (saved with the workflow,
// never sent with the prompt), so nothing here ever re-runs a node.
function countText(text) {
  const s = String(text ?? "");
  const words = (s.match(/\S+/g) || []).length;
  const tags = s.split(",").filter((p) => p.trim()).length;
  const ends = (s.match(/[^.!?。！？]*[.!?。！？]+/g) || []).filter((x) => x.trim()).length;
  const tail = /[^.!?。！？\s]\s*$/.test(s) ? 1 : 0; // last sentence without full stop
  return [words, tags, ends + tail, s.length];
}

function renderShown(node) {
  const shown = widget(node, "shown_text");
  const status = node._grokStatus;
  if (!shown || !status) return;
  const text = node.properties?.lastText ?? "";
  shown.value = text;
  if (shown.inputEl) shown.inputEl.placeholder = t("notRunYet");
  const on = node.properties?.showCounts !== false;
  status.style.visibility = on && text ? "visible" : "hidden";
  status.textContent = text ? t("stats", ...countText(text)) : "";
  const toggle = widget(node, "show_counts");
  if (toggle) toggle.value = on;
  node.setDirtyCanvas?.(true, true);
}

function setupShowNode(node) {
  node.properties ??= {};
  node.properties.showCounts ??= true;
  addLanguageSwitch(node);

  const toggle = node.addWidget("toggle", "show_counts", node.properties.showCounts, (v) => {
    node.properties.showCounts = !!v;
    renderShown(node);
  }, { serialize: false });
  toggle.serialize = false;
  toggle._grokText = "showCounts";
  toggle._grokTip = "showCountsTip";

  const { ComfyWidgets } = window.comfyAPI.widgets;
  const shown = ComfyWidgets.STRING(node, "shown_text", ["STRING", { multiline: true }], app).widget;
  shown.serialize = false;
  shown.options = { ...(shown.options || {}), serialize: false };
  shown._grokText = "shownText";
  if (shown.inputEl) {
    shown.inputEl.readOnly = true;
    shown.inputEl.style.opacity = 0.9;
  }

  // Status line drawn on the canvas like a normal widget row (a DOM element
  // would be squeezed to nothing by the multiline text box above it).
  const status = { textContent: "", style: { visibility: "visible" } };
  node._grokStatus = status;
  node.addCustomWidget({
    name: "grok_stats", type: "grok_stats", value: "", serialize: false, options: { serialize: false },
    computeSize: (width) => [width, 22],
    draw(ctx, _node, width, y, height) {
      if (status.style.visibility === "hidden" || !status.textContent) return;
      ctx.save();
      ctx.fillStyle = LiteGraph.WIDGET_SECONDARY_TEXT_COLOR ?? "#aaa";
      ctx.font = "12px sans-serif";
      ctx.textBaseline = "middle";
      let text = status.textContent;
      while (text.length > 4 && ctx.measureText(text).width > width - 24) text = text.slice(0, -2);
      if (text !== status.textContent) text = text.slice(0, -1) + "…";
      ctx.fillText(text, 14, y + (height ?? 22) / 2);
      ctx.restore();
    },
  });

  const min = node.computeSize();
  node.setSize([Math.max(node.size[0], min[0], 420), Math.max(node.size[1], min[1], 260)]);
}

// ----------------------------------------------- widget order of older workflows
// A saved workflow holds the widget values by position. Up to 1.7.x person_5 and
// person_6 sat after "safe" near the end of the writer nodes; since 1.8.0 they
// follow person_4. A writer saved without properties.widgetOrder >= 2 used the old
// order: its values are read in that order and handed to the widgets by name;
// widgets the old workflow had no value for get their defaults back.
const WIDGET_ORDER = 2;
const MOVED_PERSONS = ["person_5", "person_6"];

function legacyOrder(names) {
  const rest = names.filter((n) => !MOVED_PERSONS.includes(n));
  const at = rest.indexOf("safe") + 1;
  return at ? [...rest.slice(0, at), ...MOVED_PERSONS, ...rest.slice(at)] : names;
}

function migrateWidgetOrder(node, info) {
  const saved = info?.properties?.widgetOrder ?? 1;
  node.properties.widgetOrder = WIDGET_ORDER;
  const values = info?.widgets_values;
  if (saved >= WIDGET_ORDER || !Array.isArray(values)) return;
  const widgets = (node.widgets || []).filter((w) => w.serialize !== false);
  const named = info.widgets_values_named;
  const byName = new Map(named && typeof named === "object" ? Object.entries(named)
    : legacyOrder(widgets.map((w) => w.name)).slice(0, values.length).map((n, i) => [n, values[i]]));
  for (const w of widgets) {
    const value = byName.has(w.name) ? byName.get(w.name) : node._pwDefaults?.[w.name];
    if (value !== undefined) w.value = value;
  }
}

app.registerExtension({
  name: "GrokPromptForge.Presets",

  async setup() {
    installPhotoHover();
    fetchLibrary().catch((e) => console.debug(`[${TITLE}] library not loaded:`, e)); // photos for the hover card
  },

  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData?.name === SHOW_NODE) {
      const onCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const r = onCreated?.apply(this, arguments);
        setupShowNode(this);
        applyLanguage(this);
        return r;
      };
      const onConfigureShow = nodeType.prototype.onConfigure;
      nodeType.prototype.onConfigure = function () {
        const r = onConfigureShow?.apply(this, arguments);
        applyLanguage(this); // shows the text saved with the workflow again
        return r;
      };
      const onExecuted = nodeType.prototype.onExecuted;
      nodeType.prototype.onExecuted = function (message) {
        const r = onExecuted?.apply(this, arguments);
        const text = message?.text;
        if (text !== undefined) {
          this.properties.lastText = Array.isArray(text) ? text.join("\n") : String(text);
          renderShown(this);
        }
        return r;
      };
      return;
    }
    if (nodeData?.name === SYSTEM_NODE) {
      const onCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const r = onCreated?.apply(this, arguments);
        addLanguageSwitch(this);
        setupSystemNode(this);
        applyLanguage(this);
        return r;
      };
      const onConfigureSystem = nodeType.prototype.onConfigure;
      nodeType.prototype.onConfigure = function () {
        const r = onConfigureSystem?.apply(this, arguments);
        applyLanguage(this);
        return r;
      };
      return;
    }
    if (nodeData?.name === PERSONS_NODE) {
      const onCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const r = onCreated?.apply(this, arguments);
        addLanguageSwitch(this);
        addButton(this, "btnLibrary", openLibrary);
        markSelections(this);
        applyLanguage(this);
        return r;
      };
      const onConfigurePersons = nodeType.prototype.onConfigure;
      nodeType.prototype.onConfigure = function () {
        const r = onConfigurePersons?.apply(this, arguments);
        applyLanguage(this);
        return r;
      };
      return;
    }
    if (!FORGE_NODES.includes(nodeData?.name)) return;
    const isGrok = nodeData.name === NODE;

    // a library node in mode "replace" on the `system` input locks system_prompt
    const onDrawForeground = nodeType.prototype.onDrawForeground;
    nodeType.prototype.onDrawForeground = function () {
      const r = onDrawForeground?.apply(this, arguments);
      lockSystemPrompt(this);
      return r;
    };

    // the `persons` input locks person_1..6 while it is connected
    const onConnectionsChange = nodeType.prototype.onConnectionsChange;
    nodeType.prototype.onConnectionsChange = function () {
      const r = onConnectionsChange?.apply(this, arguments);
      lockPersons(this);
      return r;
    };

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const r = onNodeCreated?.apply(this, arguments);
      const node = this;
      // the defaults, for widgets an older workflow has no value for (migrateWidgetOrder)
      node._pwDefaults = Object.fromEntries((node.widgets || []).map((w) => [w.name, w.value]));
      node.properties.widgetOrder = WIDGET_ORDER;
      const w = widget(node, "preset");
      if (w) {
        const cb = w.callback;
        w.callback = function (value) {
          const res = cb?.apply(this, arguments);
          applyPreset(node, value, true);
          return res;
        };
      }
      addLanguageSwitch(node);
      addFilters(node);
      addButton(node, "btnSavePreset", savePreset);
      addButton(node, "btnDeletePreset", deletePreset);
      if (isGrok) addButton(node, "btnRefreshModels", refreshModels); // the local list is fixed
      addButton(node, "btnLibrary", openLibrary);
      addButton(node, "btnArchive", openArchive);
      markSelections(node);
      showSystemLock(node);
      applyLanguage(node);
      refreshPresetChoices(node);
      return r;
    };

    const onConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function (info) {
      migrateWidgetOrder(this, info); // person_5 / person_6 moved in 1.8.0
      const r = onConfigure?.apply(this, arguments);
      applyLanguage(this); // also refreshes the word hint: a loaded workflow may use another preset
      refreshPresetChoices(this); // the filter saved with the workflow
      return r;
    };
  },
});
